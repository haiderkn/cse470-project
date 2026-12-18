from app.views.auth import CamelModel
from app.views.order import OrderResponse


class DailySales(CamelModel):
    date: str  # YYYY-MM-DD
    revenue: float
    orders: int


class BestSeller(CamelModel):
    product_id: int | None
    product_name: str
    quantity: int
    revenue: float


class LowStockItem(CamelModel):
    product_id: int
    product_name: str
    stock_quantity: int


class DashboardResponse(CamelModel):
    shop_id: int
    shop_name: str
    revenue_total: float
    revenue_30_days: float
    orders_total: int
    orders_by_status: dict[str, int]
    average_order_value: float
    sales_by_day: list[DailySales]
    best_sellers: list[BestSeller]
    low_stock: list[LowStockItem]
    low_stock_threshold: int
    recent_orders: list[OrderResponse]
