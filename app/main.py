"""
main.py — the API itself: the HTTP endpoints.

An endpoint is one address in the API (for example POST /orders) that does
one thing. FastAPI reads the decorators (@app.get, @app.post) and:
    - creates the route,
    - validates the JSON it receives against the schemas (schemas.py),
    - generates the interactive documentation at /docs (Swagger UI),
    - returns the JSON response in the shape of the response schema.

To run it:
    uvicorn app.main:app --reload
Then open http://127.0.0.1:8000/docs to try it in the browser.

Every endpoint follows the same shape:
    1. Receive data (an input schema + a database session via Depends).
    2. Call a function in crud.py, which does the database work.
    3. Return the result (FastAPI turns the model into JSON).
    4. If something fails, raise HTTPException with the right code:
       404 = not found, 400 = invalid order.
"""

from fastapi import Depends, FastAPI, HTTPException
from sqlalchemy.orm import Session

from app import crud, schemas
from app.database import Base, engine, get_db

# Create the tables if they do not exist yet.
# (In production you would use migrations — Alembic — but for a learning
#  project create_all is the right step.)
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Shop Orders API",
    description="FastAPI + SQLAlchemy + PostgreSQL. "
    "Customers, products, orders and reports.",
    version="1.0.0",
)


# --------------------------------------------------------------------- health
@app.get("/", tags=["health"])
def root():
    """Check the API is alive. Should return {"status": "ok"}."""
    return {"status": "ok", "message": "Shop Orders API is running"}


# ------------------------------------------------------------------ customers
@app.post("/customers", response_model=schemas.CustomerResponse, status_code=201, tags=["customers"])
def create_customer(data: schemas.CustomerCreate, db: Session = Depends(get_db)):
    """Create a customer. Example body (JSON):
    {"name": "Emily Carter", "email": "emily@email.com", "phone": "07123 456789"}"""
    return crud.create_customer(db, data)


@app.get("/customers", response_model=list[schemas.CustomerResponse], tags=["customers"])
def list_customers(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    """List customers, paginated (?skip=0&limit=10)."""
    return crud.list_customers(db, skip=skip, limit=limit)


@app.get("/customers/{customer_id}", response_model=schemas.CustomerResponse, tags=["customers"])
def get_customer(customer_id: int, db: Session = Depends(get_db)):
    """Get one customer by id. Returns 404 if there is no such customer."""
    customer = crud.get_customer(db, customer_id)
    if customer is None:
        raise HTTPException(status_code=404, detail="Customer not found")
    return customer


# ------------------------------------------------------------------- products
@app.post("/products", response_model=schemas.ProductResponse, status_code=201, tags=["products"])
def create_product(data: schemas.ProductCreate, db: Session = Depends(get_db)):
    """Create a product. Example:
    {"name": "Cheese and ham toastie", "description": "On sourdough", "price": 8.5, "stock": 50}"""
    return crud.create_product(db, data)


@app.get("/products", response_model=list[schemas.ProductResponse], tags=["products"])
def list_products(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    """List products, paginated."""
    return crud.list_products(db, skip=skip, limit=limit)


@app.get("/products/{product_id}", response_model=schemas.ProductResponse, tags=["products"])
def get_product(product_id: int, db: Session = Depends(get_db)):
    """Get one product by id. Returns 404 if there is no such product."""
    product = crud.get_product(db, product_id)
    if product is None:
        raise HTTPException(status_code=404, detail="Product not found")
    return product


# --------------------------------------------------------------------- orders
@app.post("/orders", response_model=schemas.OrderResponse, status_code=201, tags=["orders"])
def create_order(data: schemas.OrderCreate, db: Session = Depends(get_db)):
    """Place an order with items. The total is calculated by the server.
    Example:
    {"customer_id": 1,
     "items": [{"product_id": 1, "quantity": 2},
               {"product_id": 3, "quantity": 1}]}
    Possible errors: 404 if the customer or a product does not exist;
    400 if there is not enough stock."""
    try:
        return crud.create_order(db, data)
    except ValueError as e:
        # Separate "does not exist" (404) from "not enough stock" (400).
        if "does not exist" in str(e):
            raise HTTPException(status_code=404, detail=str(e))
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/orders", response_model=list[schemas.OrderResponse], tags=["orders"])
def list_orders(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    """List orders, most recent first."""
    return crud.list_orders(db, skip=skip, limit=limit)


@app.get("/orders/{order_id}", response_model=schemas.OrderResponse, tags=["orders"])
def get_order(order_id: int, db: Session = Depends(get_db)):
    """Get one order by id, with its items. Returns 404 if it does not exist."""
    order = crud.get_order(db, order_id)
    if order is None:
        raise HTTPException(status_code=404, detail="Order not found")
    return order


# -------------------------------------------------------------------- reports
@app.get("/reports/total-by-customer", tags=["reports"])
def report_total_by_customer(db: Session = Depends(get_db)):
    """How much each customer has spent, and how many orders they placed."""
    return crud.total_by_customer(db)


@app.get("/reports/best-sellers", tags=["reports"])
def report_best_sellers(limit: int = 5, db: Session = Depends(get_db)):
    """The best-selling products, by quantity (?limit=5)."""
    return crud.best_selling_products(db, limit=limit)
