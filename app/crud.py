"""
crud.py — the database operations (CRUD = Create, Read, Update, Delete).

Why a file just for this?
The endpoints (main.py) deal with HTTP: receiving JSON, returning JSON,
returning 404/400 errors. crud.py deals only with the database: finding
data, saving data, calculating totals. Keeping the two apart makes the
code easier to test and to read.

Every function takes `db: Session` (the session opened by get_db) and
returns model objects (models.py), never JSON.
"""

from sqlalchemy import func
from sqlalchemy.orm import Session

from app import models, schemas


# ------------------------------------------------------------------ customers
def create_customer(db: Session, data: schemas.CustomerCreate) -> models.Customer:
    """Create a customer. `model_dump()` turns the Pydantic schema into a
    dictionary, and `**` passes it as arguments to the SQLAlchemy model."""
    customer = models.Customer(**data.model_dump())
    db.add(customer)      # mark it for insertion
    db.commit()           # really write it to the database
    db.refresh(customer)  # read it back, to get the id the database made
    return customer


def list_customers(db: Session, skip: int = 0, limit: int = 100) -> list[models.Customer]:
    """List customers with pagination: skip = how many to skip, limit = how
    many to return. This avoids returning 10,000 rows at once."""
    return db.query(models.Customer).offset(skip).limit(limit).all()


def get_customer(db: Session, customer_id: int) -> models.Customer | None:
    """Find a customer by id. Returns None if there is no such customer
    (the endpoint turns that into a 404 error)."""
    return db.query(models.Customer).filter(models.Customer.id == customer_id).first()


# ------------------------------------------------------------------- products
def create_product(db: Session, data: schemas.ProductCreate) -> models.Product:
    product = models.Product(**data.model_dump())
    db.add(product)
    db.commit()
    db.refresh(product)
    return product


def list_products(db: Session, skip: int = 0, limit: int = 100) -> list[models.Product]:
    return db.query(models.Product).offset(skip).limit(limit).all()


def get_product(db: Session, product_id: int) -> models.Product | None:
    return db.query(models.Product).filter(models.Product.id == product_id).first()


# --------------------------------------------------------------------- orders
def create_order(db: Session, data: schemas.OrderCreate) -> models.Order:
    """Create an order with its items — the most important function here.

    Steps:
      1. Check the customer exists (if not, ValueError -> 404).
      2. For each item: check the product exists and there is enough stock
         (if not, ValueError -> 400).
      3. Create the order and its items, copying the product's current
         price into `unit_price` (the price is "frozen" on the order).
      4. Calculate the total: the sum of quantity * price for each item.
      5. Reduce the stock of every product sold.
      6. Save everything at once (commit): either all of it is saved or
         none of it is — that is what a transaction guarantees.
    """
    customer = get_customer(db, data.customer_id)
    if customer is None:
        raise ValueError(f"Customer {data.customer_id} does not exist.")

    order = models.Order(customer_id=data.customer_id, total=0.0)
    db.add(order)
    db.flush()  # write the order now, so it gets an id (needed for the items)

    total = 0.0
    for item_data in data.items:
        product = get_product(db, item_data.product_id)
        if product is None:
            raise ValueError(f"Product {item_data.product_id} does not exist.")
        if product.stock < item_data.quantity:
            raise ValueError(
                f"Not enough stock for '{product.name}': "
                f"ordered {item_data.quantity}, available {product.stock}."
            )

        subtotal = item_data.quantity * product.price
        total += subtotal
        db.add(
            models.OrderItem(
                order_id=order.id,
                product_id=product.id,
                quantity=item_data.quantity,
                unit_price=product.price,
            )
        )
        product.stock -= item_data.quantity  # reduce the stock

    order.total = round(total, 2)
    db.commit()
    db.refresh(order)
    return order


def list_orders(db: Session, skip: int = 0, limit: int = 100) -> list[models.Order]:
    # Most recent orders first.
    return (
        db.query(models.Order)
        .order_by(models.Order.id.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )


def get_order(db: Session, order_id: int) -> models.Order | None:
    return db.query(models.Order).filter(models.Order.id == order_id).first()


# -------------------------------------------------------------------- reports
def total_by_customer(db: Session) -> list[dict]:
    """How much each customer has spent in total.
    Uses a join (orders + customers) and GROUP BY — see queries.sql, query 2."""
    rows = (
        db.query(
            models.Customer.id,
            models.Customer.name,
            func.count(models.Order.id).label("order_count"),
            func.coalesce(func.sum(models.Order.total), 0).label("total_spent"),
        )
        .outerjoin(models.Order, models.Order.customer_id == models.Customer.id)
        .group_by(models.Customer.id, models.Customer.name)
        .order_by(func.sum(models.Order.total).desc())
        .all()
    )
    return [
        {
            "customer_id": id_,
            "name": name,
            "order_count": count,
            "total_spent": round(total, 2),
        }
        for id_, name, count, total in rows
    ]


def best_selling_products(db: Session, limit: int = 5) -> list[dict]:
    """The best-selling products, by total quantity.
    Uses a join (order items + products) and GROUP BY — see queries.sql, query 3."""
    rows = (
        db.query(
            models.Product.id,
            models.Product.name,
            func.coalesce(func.sum(models.OrderItem.quantity), 0).label("sold"),
        )
        .outerjoin(models.OrderItem, models.OrderItem.product_id == models.Product.id)
        .group_by(models.Product.id, models.Product.name)
        .order_by(func.sum(models.OrderItem.quantity).desc())
        .limit(limit)
        .all()
    )
    return [
        {"product_id": id_, "name": name, "quantity_sold": int(sold)}
        for id_, name, sold in rows
    ]
