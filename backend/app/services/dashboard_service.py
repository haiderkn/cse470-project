"""Shop analytics dashboard (F18): sales, best sellers and low-stock items."""
from collections import Counter
from datetime import timedelta

from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.timeutils import as_utc, to_local, utc_now
from app.models.user import User
from app.repositories import order_repository, product_repository
from app.services import order_service, shop_service
from app.views.dashboard import BestSeller, DailySales, DashboardResponse, LowStockItem

CHART_DAYS = 14


def for_my_shop(db: Session, user: User) -> DashboardResponse:
    shop = shop_service.require_own(db, user)
    now = utc_now()
    sold = order_repository.sold_orders_for_shop(db, shop.id)
    all_orders = order_repository.find_by_shop(db, shop.id)

    revenue_total = sum(float(o.total) for o in sold)
    month_ago = now - timedelta(days=30)
    revenue_30 = sum(float(o.total) for o in sold if as_utc(o.created_at) >= month_ago)

    today = to_local(now).date()
    days = [today - timedelta(days=offset) for offset in range(CHART_DAYS - 1, -1, -1)]
    revenue_by_day = {d: 0.0 for d in days}
    orders_by_day = {d: 0 for d in days}
    for order in sold:
        day = to_local(order.created_at).date()
        if day in revenue_by_day:
            revenue_by_day[day] += float(order.total)
            orders_by_day[day] += 1

    status_counts = Counter(o.status.value for o in all_orders)
    best = order_repository.best_sellers(db, shop.id)
    low = product_repository.find_low_stock(db, shop.id, settings.low_stock_threshold)

    return DashboardResponse(
        shop_id=shop.id,
        shop_name=shop.name,
        revenue_total=round(revenue_total, 2),
        revenue_30_days=round(revenue_30, 2),
        orders_total=len(sold),
        orders_by_status=dict(status_counts),
        average_order_value=round(revenue_total / len(sold), 2) if sold else 0.0,
        sales_by_day=[
            DailySales(date=d.isoformat(), revenue=round(revenue_by_day[d], 2), orders=orders_by_day[d]) for d in days
        ],
        best_sellers=[
            BestSeller(product_id=pid, product_name=name, quantity=int(qty), revenue=round(float(rev), 2))
            for pid, name, qty, rev in best
        ],
        low_stock=[LowStockItem(product_id=p.id, product_name=p.name, stock_quantity=p.stock_quantity) for p in low],
        low_stock_threshold=settings.low_stock_threshold,
        recent_orders=[order_service.to_response(o) for o in all_orders[:5]],
    )
