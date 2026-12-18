"""
tests/test_api.py — an automatic end-to-end test (smoke test) of the API.

The test runs the API without starting a server: TestClient makes simulated
HTTP requests and checks the responses. It proves that creating a customer,
a product and an order works from end to end.

To run it (from the project folder):
    python -m pytest tests/ -v
    # or, without pytest installed:
    python tests/test_api.py

Note: the test uses an in-memory SQLite database, so it never touches
shop.db and does not need PostgreSQL. StaticPool makes every operation use
the same connection — without it, each session would see a different empty
database, because SQLite :memory: is per connection.
"""

import sys
from pathlib import Path

# Make sure the project folder is on the import path, so
# `from app.main import app` works from anywhere.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app

# Test database: SQLite in memory, one shared connection.
test_engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestSession = sessionmaker(bind=test_engine)
Base.metadata.create_all(bind=test_engine)


def get_test_db():
    """Replaces the real get_db during the test: uses the in-memory database."""
    db = TestSession()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = get_test_db
client = TestClient(app)


def test_full_flow():
    # 1. Is the API alive?
    r = client.get("/")
    assert r.status_code == 200 and r.json()["status"] == "ok"

    # 2. Create a customer.
    r = client.post(
        "/customers",
        json={"name": "Test Customer", "email": "test@email.com", "phone": "07000 000000"},
    )
    assert r.status_code == 201, r.text
    customer_id = r.json()["id"]

    # 3. Create a product with 10 in stock.
    r = client.post(
        "/products",
        json={"name": "Cheese and ham toastie", "description": "On sourdough", "price": 8.50, "stock": 10},
    )
    assert r.status_code == 201, r.text
    product_id = r.json()["id"]

    # 4. Place an order: 2 x 8.50 = 17.00. The total is calculated by the server.
    r = client.post(
        "/orders",
        json={"customer_id": customer_id, "items": [{"product_id": product_id, "quantity": 2}]},
    )
    assert r.status_code == 201, r.text
    order = r.json()
    assert order["total"] == 17.00
    assert order["items"][0]["subtotal"] == 17.00
    order_id = order["id"]

    # 5. Stock fell from 10 to 8.
    r = client.get(f"/products/{product_id}")
    assert r.json()["stock"] == 8

    # 6. Read the order back.
    r = client.get(f"/orders/{order_id}")
    assert r.status_code == 200 and r.json()["customer_id"] == customer_id

    # 7. Unknown customer -> 404.
    r = client.get("/customers/9999")
    assert r.status_code == 404

    # 8. Order with not enough stock -> 400.
    r = client.post(
        "/orders",
        json={"customer_id": customer_id, "items": [{"product_id": product_id, "quantity": 99}]},
    )
    assert r.status_code == 400

    # 9. The reports work.
    r = client.get("/reports/total-by-customer")
    assert r.status_code == 200 and r.json()[0]["total_spent"] == 17.00
    r = client.get("/reports/best-sellers")
    assert r.status_code == 200 and r.json()[0]["quantity_sold"] == 2

    print("OK — full flow passed: customer, product, order, stock, errors and reports.")


if __name__ == "__main__":
    test_full_flow()
