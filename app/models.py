"""
models.py — the database tables, written as Python classes.

Each class is a table and each attribute is a column. This is an ORM
(Object-Relational Mapping): instead of writing SQL to create tables, we
write classes and SQLAlchemy creates the tables for us.

The four tables and how they relate:

    customers  1 ──── *  orders  1 ──── *  order_items  * ──── 1  products

    - customers: who buys.
    - products: what the shop sells (name, price, stock).
    - orders: one purchase by one customer on one date, with the total
      calculated from its items.
    - order_items: the joining table between orders and products. It is
      needed because an order has many products and a product appears in
      many orders (a many-to-many relationship). It carries its own data
      (quantity, unit_price), because the price may change later and the
      order must keep the price at the time of purchase.

A foreign key (ForeignKey) is a column that points at the primary key of
another table. For example, Order.customer_id points at Customer.id, so
the database will not allow an order for a customer who does not exist.
"""

from sqlalchemy import Column, DateTime, Float, ForeignKey, Integer, String, func
from sqlalchemy.orm import relationship

from app.database import Base


class Customer(Base):
    """Table `customers` — who buys from the shop."""

    __tablename__ = "customers"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    email = Column(String(120), unique=True, nullable=False, index=True)
    phone = Column(String(20), nullable=True)  # optional
    created_at = Column(DateTime, server_default=func.now())

    # One customer has many orders.
    orders = relationship("Order", back_populates="customer")


class Product(Base):
    """Table `products` — what the shop sells."""

    __tablename__ = "products"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    description = Column(String(300), nullable=True)
    price = Column(Float, nullable=False)  # current price
    stock = Column(Integer, nullable=False, default=0)
    created_at = Column(DateTime, server_default=func.now())

    # One product appears in many order items.
    items = relationship("OrderItem", back_populates="product")


class Order(Base):
    """Table `orders` — one purchase made by one customer."""

    __tablename__ = "orders"

    id = Column(Integer, primary_key=True, index=True)
    customer_id = Column(Integer, ForeignKey("customers.id"), nullable=False)
    order_date = Column(DateTime, server_default=func.now())
    # total is calculated on creation: the sum of quantity * price per item.
    total = Column(Float, nullable=False, default=0.0)
    status = Column(String(20), nullable=False, default="pending")

    customer = relationship("Customer", back_populates="orders")
    items = relationship(
        "OrderItem", back_populates="order", cascade="all, delete-orphan"
    )
    # cascade="all, delete-orphan": deleting an order also deletes its
    # items, because an item without an order makes no sense.


class OrderItem(Base):
    """Table `order_items` — one product inside one order.

    Stores the quantity and the unit price at the time of purchase. If the
    product price changes later, old orders still show the right price.
    """

    __tablename__ = "order_items"

    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(Integer, ForeignKey("orders.id"), nullable=False)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False)
    quantity = Column(Integer, nullable=False)
    unit_price = Column(Float, nullable=False)

    order = relationship("Order", back_populates="items")
    product = relationship("Product", back_populates="items")
