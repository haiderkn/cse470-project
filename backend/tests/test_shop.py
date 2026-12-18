"""Nazmus Sakib: checkout (F16), payments & tracking (F17), dashboard/tickets/policies (F18),
shop verification (F19), catalogue & inventory (F20)."""
from datetime import datetime, timedelta, timezone

from app.core import database
from app.models.order import Order
from app.services import order_service
from tests.conftest import admin_headers, register

SHOP = {"name": "Paw Mart", "tradeLicenseNo": "TL-1", "address": "Road 1", "area": "Dhanmondi", "phone": "01700000000"}


def open_shop(client, email, name, verify=True):
    owner = register(client, email, "SHOP_OWNER")
    shop = client.post("/api/shops", headers=owner, json={**SHOP, "name": name})
    assert shop.status_code == 201, shop.text
    if verify:
        client.put(f"/api/shops/{shop.json()['id']}/verification", headers=admin_headers(client), json={"status": "VERIFIED"})
    return owner, shop.json()["id"]


def add_product(client, owner, name, price, stock, category="FOOD"):
    r = client.post("/api/products", headers=owner, json={"name": name, "category": category, "price": price, "stockQuantity": stock})
    assert r.status_code == 201, r.text
    return r.json()["id"]


def stock_of(client, headers, product_id):
    return client.get(f"/api/products/{product_id}", headers=headers).json()["stockQuantity"]


def two_shop_cart(client):
    owner_a, shop_a = open_shop(client, "a@example.com", "Shop A")
    owner_b, shop_b = open_shop(client, "b@example.com", "Shop B")
    food = add_product(client, owner_a, "Cat food 2kg", 900, 10)
    toy = add_product(client, owner_a, "Rope toy", 150, 5, "TOY")
    litter = add_product(client, owner_b, "Litter 5L", 500, 3, "LITTER")
    buyer = register(client, "buyer@example.com")
    for product, qty in ((food, 2), (toy, 1), (litter, 1)):
        assert client.post("/api/cart/items", headers=buyer, json={"productId": product, "quantity": qty}).status_code == 200
    return buyer, (owner_a, shop_a, food, toy), (owner_b, shop_b, litter)


def test_shop_registration_and_verification(client):
    user = register(client, "plain@example.com")
    assert client.post("/api/shops", headers=user, json=SHOP).status_code == 403
    owner, shop_id = open_shop(client, "owner@example.com", "Paw Mart", verify=False)
    assert client.post("/api/shops", headers=owner, json=SHOP).status_code == 409
    assert client.post("/api/products", headers=owner, json={"name": "Bowl", "category": "ACCESSORY", "price": 100, "stockQuantity": 1}).status_code == 403
    assert client.get("/api/shops", headers=user).json() == []
    verified = client.put(f"/api/shops/{shop_id}/verification", headers=admin_headers(client), json={"status": "VERIFIED", "note": "Licence OK"})
    assert verified.json()["verificationStatus"] == "VERIFIED"
    assert client.get("/api/shops", headers=user).json()[0]["name"] == "Paw Mart"


def test_catalogue_search_and_inventory(client, png):
    owner, shop_id = open_shop(client, "owner@example.com", "Paw Mart")
    cheap = add_product(client, owner, "Chicken kibble", 400, 0)
    add_product(client, owner, "Salmon kibble", 800, 4)
    user = register(client, "u@example.com")
    results = client.get("/api/products", headers=user, params={"q": "kibble", "sort": "price_asc"}).json()
    assert [p["name"] for p in results] == ["Chicken kibble", "Salmon kibble"]
    assert [p["name"] for p in client.get("/api/products", headers=user, params={"inStock": True}).json()] == ["Salmon kibble"]
    assert client.get("/api/products", headers=user, params={"minPrice": 500}).json()[0]["price"] == 800

    image = client.post(f"/api/products/{cheap}/image", headers=owner, files={"file": ("k.png", png, "image/png")})
    assert image.json()["imageUrl"].startswith("/api/uploads/products/")
    other_owner, _ = open_shop(client, "other@example.com", "Other")
    assert client.put(f"/api/products/{cheap}", headers=other_owner, json={"name": "Hijack", "category": "FOOD", "price": 1, "stockQuantity": 1}).status_code == 403
    client.delete(f"/api/products/{cheap}", headers=owner)
    assert len(client.get("/api/products", headers=user).json()) == 1


def test_cart_stock_limit_and_own_shop(client):
    owner, _ = open_shop(client, "owner@example.com", "Paw Mart")
    product = add_product(client, owner, "Bowl", 100, 2, "ACCESSORY")
    buyer = register(client, "buyer@example.com")
    assert client.post("/api/cart/items", headers=buyer, json={"productId": product, "quantity": 3}).status_code == 400
    assert client.post("/api/cart/items", headers=owner, json={"productId": product, "quantity": 1}).status_code == 400


def test_checkout_splits_orders_per_shop_and_reserves_stock(client):
    buyer, (owner_a, _, food, toy), (owner_b, _, litter) = two_shop_cart(client)
    cart = client.get("/api/cart", headers=buyer).json()
    assert len(cart["shops"]) == 2 and cart["total"] == 900 * 2 + 150 + 500 + 60 * 2

    result = client.post("/api/cart/checkout", headers=buyer, json={"deliveryAddress": "House 1, Road 2", "phone": "01711111111", "paymentMethod": "COD"})
    assert result.status_code == 201, result.text
    body = result.json()
    assert len(body["orders"]) == 2 and {o["status"] for o in body["orders"]} == {"PLACED"}
    assert body["payment"]["status"] == "CASH_ON_DELIVERY"
    assert stock_of(client, buyer, food) == 8 and stock_of(client, buyer, litter) == 2
    assert client.get("/api/cart", headers=buyer).json()["itemCount"] == 0
    assert len(client.get("/api/orders/shop", headers=owner_b).json()) == 1


def test_bkash_and_card_sandbox_payments(client):
    buyer, (owner_a, _, food, _), _ = two_shop_cart(client)
    checkout = client.post("/api/cart/checkout", headers=buyer, json={"deliveryAddress": "House 1", "phone": "01711111111", "paymentMethod": "BKASH"}).json()
    ref = checkout["checkoutRef"]
    assert {o["status"] for o in checkout["orders"]} == {"PENDING_PAYMENT"} and checkout["payment"]["expiresAt"]
    assert client.get("/api/orders/shop", headers=owner_a).json() == []  # unpaid orders aren't shown to shops

    broke = client.post(f"/api/payments/{ref}/pay", headers=buyer, json={"walletNumber": "01711111111", "pin": "00000"})
    assert broke.status_code == 400 and "Insufficient" in broke.json()["message"]
    assert client.get(f"/api/payments/{ref}", headers=buyer).json()["failureReason"]
    paid = client.post(f"/api/payments/{ref}/pay", headers=buyer, json={"walletNumber": "01711111111", "pin": "12345"}).json()
    assert paid["status"] == "PAID" and paid["transactionId"].startswith("SBX") and paid["payerReference"] == "017*****111"
    assert {o["status"] for o in client.get("/api/orders/me", headers=buyer).json()} == {"PLACED"}
    assert client.post(f"/api/payments/{ref}/pay", headers=buyer, json={"walletNumber": "01711111111", "pin": "12345"}).status_code == 400

    client.post("/api/cart/items", headers=buyer, json={"productId": food, "quantity": 1})
    card = client.post("/api/cart/checkout", headers=buyer, json={"deliveryAddress": "House 1", "phone": "01711111111", "paymentMethod": "CARD"}).json()
    card_body = {"cardNumber": "4000 0000 0000 0002", "expiry": "12/30", "cvc": "123", "cardHolder": "Buyer"}
    assert "declined" in client.post(f"/api/payments/{card['checkoutRef']}/pay", headers=buyer, json=card_body).json()["message"]
    assert client.post(f"/api/payments/{card['checkoutRef']}/pay", headers=buyer, json={**card_body, "cardNumber": "1234 5678 9012 3456"}).status_code == 400
    ok = client.post(f"/api/payments/{card['checkoutRef']}/pay", headers=buyer, json={**card_body, "cardNumber": "4242 4242 4242 4242"})
    assert ok.json()["payerReference"] == "**** 4242"


def test_unpaid_reservation_expires_and_releases_stock(client):
    buyer, (_, _, food, _), _ = two_shop_cart(client)
    checkout = client.post("/api/cart/checkout", headers=buyer, json={"deliveryAddress": "House 1", "phone": "01711111111", "paymentMethod": "CARD"}).json()
    assert stock_of(client, buyer, food) == 8
    with database.SessionLocal() as db:
        for order in db.query(Order).all():
            order.reserved_until = datetime.now(timezone.utc) - timedelta(minutes=1)
        db.commit()
        assert order_service.expire_unpaid_orders(db) == 2
    assert stock_of(client, buyer, food) == 10
    statuses = {o["status"] for o in client.get("/api/orders/me", headers=buyer).json()}
    assert statuses == {"CANCELLED"}
    assert client.get(f"/api/payments/{checkout['checkoutRef']}", headers=buyer).json()["status"] == "EXPIRED"


def test_order_tracking_notifications_review_and_dashboard(client):
    buyer, (owner_a, shop_a, food, toy), _ = two_shop_cart(client)
    orders = client.post("/api/cart/checkout", headers=buyer, json={"deliveryAddress": "House 1", "phone": "01711111111", "paymentMethod": "COD"}).json()["orders"]
    order = next(o for o in orders if o["shopId"] == shop_a)

    review = {"targetType": "SHOP", "targetId": shop_a, "rating": 4}
    assert client.post("/api/reviews", headers=buyer, json=review).status_code == 403
    assert client.put(f"/api/orders/{order['id']}/status", headers=owner_a, json={"status": "SHIPPED"}).status_code == 400
    for step in ("CONFIRMED", "SHIPPED", "DELIVERED"):
        r = client.put(f"/api/orders/{order['id']}/status", headers=owner_a, json={"status": step})
        assert r.status_code == 200 and r.json()["status"] == step
    tracked = client.get(f"/api/orders/{order['id']}", headers=buyer).json()
    assert [h["status"] for h in tracked["history"]] == ["PLACED", "CONFIRMED", "SHIPPED", "DELIVERED"]
    assert tracked["isPaid"] is True and tracked["canCancel"] is False
    updates = [n["title"] for n in client.get("/api/notifications", headers=buyer).json()]
    assert updates.count(f"Order #{order['id']} update") == 3

    assert client.post("/api/reviews", headers=buyer, json=review).status_code == 201
    assert client.get(f"/api/shops/{shop_a}", headers=buyer).json()["rating"] == 4

    dashboard = client.get("/api/shop-dashboard", headers=owner_a).json()
    assert dashboard["revenueTotal"] == 900 * 2 + 150 + 60
    assert dashboard["bestSellers"][0] == {"productId": food, "productName": "Cat food 2kg", "quantity": 2, "revenue": 1800}
    assert {i["productName"] for i in dashboard["lowStock"]} == {"Rope toy"}  # 4 left <= threshold 5
    assert dashboard["ordersByStatus"] == {"DELIVERED": 1}


def test_customer_cancel_restores_stock(client):
    buyer, (_, shop_a, food, _), _ = two_shop_cart(client)
    orders = client.post("/api/cart/checkout", headers=buyer, json={"deliveryAddress": "House 1", "phone": "01711111111", "paymentMethod": "COD"}).json()["orders"]
    order = next(o for o in orders if o["shopId"] == shop_a)
    assert client.post(f"/api/orders/{order['id']}/cancel", headers=buyer).json()["status"] == "CANCELLED"
    assert stock_of(client, buyer, food) == 10


def test_support_tickets_and_policies(client):
    user = register(client, "u@example.com")
    admin = admin_headers(client)
    ticket = client.post("/api/support-tickets", headers=user, json={
        "category": "ORDER", "reference": "Order #3", "subject": "Late delivery", "description": "Ordered 5 days ago, not arrived.",
    }).json()
    assert ticket["status"] == "OPEN"
    assert client.get("/api/support-tickets/admin/all", headers=user).status_code == 403
    for status in ("IN_PROGRESS", "RESOLVED"):
        r = client.put(f"/api/support-tickets/{ticket['id']}/status", headers=admin, json={"status": status, "adminReply": "We're on it"})
        assert r.json()["status"] == status
    assert client.get("/api/support-tickets", headers=user).json()[0]["adminReply"] == "We're on it"

    assert client.put("/api/policies/refund-policy", headers=user, json={"title": "Refunds", "content": "Within 7 days of delivery."}).status_code == 403
    assert client.put("/api/policies/refund-policy", headers=admin, json={"title": "Refunds", "content": "Within 7 days of delivery."}).status_code == 200
    assert client.put("/api/policies/Bad Slug!", headers=admin, json={"title": "Bad page", "content": "0123456789"}).status_code == 400
    assert client.get("/api/policies/refund-policy").json()["title"] == "Refunds"  # public
    client.put("/api/policies/helpline", headers=admin, json={"phone": "16xxx", "email": "help@example.com", "hours": "9-9"})
    assert client.get("/api/policies/helpline").json()["phone"] == "16xxx"
