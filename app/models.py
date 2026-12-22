from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, ForeignKey, Text, Numeric
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship # Додано для зв'язків
from .database import Base

class Tool(Base):
    __tablename__ = "tools"

    id = Column(Integer, primary_key=True, index=True)
    brand = Column(String)
    name = Column(String)
    price_per_day = Column(Float)
    description = Column(String)
    # ДОДАЙ ЦЕЙ РЯДОК:
    specs = Column(Text, nullable=True)
    image_url = Column(String)
    is_available = Column(Boolean, nullable=False, default=True)

class Client(Base):
    __tablename__ = "clients"
    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String, nullable=False)
    phone = Column(String, unique=True, index=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(100), nullable=False, unique=True, index=True)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(20), nullable=False, default="staff", index=True)
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

class Order(Base):
    __tablename__ = "orders"
    id = Column(Integer, primary_key=True, index=True)
    client_id = Column(Integer, ForeignKey("clients.id"))
    tool_id = Column(Integer, ForeignKey("tools.id"))
    days = Column(Integer)
    rental_start = Column(DateTime, server_default=func.now())
    rental_end = Column(DateTime, nullable=False)
    total_cost = Column(Float)
    is_closed = Column(Boolean, nullable=False, default=False)

    # --- ЦІ РЯДКИ ВИПРАВЛЯЮТЬ ПОМИЛКУ В АДМІНЦІ ---
    tool = relationship("Tool")
    client = relationship("Client")
    payments = relationship("Payment", back_populates="order", cascade="all, delete-orphan")


class Payment(Base):
    __tablename__ = "payments"

    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(Integer, ForeignKey("orders.id", ondelete="RESTRICT"), nullable=False, index=True)
    amount = Column(Numeric(12, 2), nullable=False)
    status = Column(String(20), nullable=False, default="paid", index=True)
    method = Column(String(30), nullable=False, default="cash")
    reference = Column(String(120), nullable=True)
    paid_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    order = relationship("Order", back_populates="payments")

class Review(Base):
    __tablename__ = "reviews"
    id = Column(Integer, primary_key=True, index=True)
    user_name = Column(String, nullable=False)  # Перевірте, чи немає тут помилки в слові
    comment = Column(String, nullable=False)
    rating = Column(Integer, default=5)
    tool_id = Column(Integer, ForeignKey("tools.id"), nullable=True)
