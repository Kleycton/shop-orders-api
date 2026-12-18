"""
schemas.py — the shapes of the data going in and out of the API.

Why two kinds of classes (models.py and schemas.py)?
    - models.py (SQLAlchemy) = how the data lives in the database.
    - schemas.py (Pydantic) = how the data travels through the API (JSON).

Keeping them apart is good practice:
    - The API never shows everything in the database (for example, it would
      never return a password, if there was one).
    - The API validates what the user sends: if a required field is missing
      or an email is invalid, FastAPI returns a 422 error automatically,
      before our code runs.

Convention: each table has two or three schemas:
    - XxxCreate: what the user sends to create something (no id, no dates).
    - XxxResponse: what the API returns (with id and dates).
    - XxxBase: the shared fields, so code is not repeated.
"""

from datetime import datetime

from pydantic import BaseModel, EmailStr, Field, computed_field


# ------------------------------------------------------------------ customers
class CustomerBase(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    email: EmailStr  # checks that it really is a valid email address
    phone: str | None = None


class CustomerCreate(CustomerBase):
    """What you send to create a customer (POST /customers)."""


class CustomerResponse(CustomerBase):
    """What the API returns: the base fields plus id and creation date."""

    id: int
    created_at: datetime

    model_config = {"from_attributes": True}  # read from the SQLAlchemy model


# ------------------------------------------------------------------- products
class ProductBase(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    description: str | None = None
    price: float = Field(..., gt=0)  # must be above zero
    stock: int = Field(default=0, ge=0)  # cannot be negative


class ProductCreate(ProductBase):
    """What you send to create a product (POST /products)."""


class ProductResponse(ProductBase):
    id: int
    created_at: datetime

    model_config = {"from_attributes": True}


# --------------------------------------------------------------------- orders
class OrderItemCreate(BaseModel):
    """One item in the order you send: which product, and how many."""

    product_id: int
    quantity: int = Field(..., gt=0)  # at least one unit


class OrderCreate(BaseModel):
    """What you send to place an order (POST /orders): which customer, and
    which items. The total is calculated by the server."""

    customer_id: int
    items: list[OrderItemCreate] = Field(..., min_length=1)  # at least one item


class OrderItemResponse(BaseModel):
    id: int
    product_id: int
    quantity: int
    unit_price: float

    # subtotal is calculated, not stored: quantity * price.
    @computed_field
    @property
    def subtotal(self) -> float:
        return round(self.quantity * self.unit_price, 2)

    model_config = {"from_attributes": True}


class OrderResponse(BaseModel):
    """What the API returns for an order: customer, items and total."""

    id: int
    customer_id: int
    order_date: datetime
    total: float
    status: str
    items: list[OrderItemResponse] = []

    model_config = {"from_attributes": True}
