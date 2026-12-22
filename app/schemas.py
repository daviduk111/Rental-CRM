from datetime import datetime, timezone
from decimal import Decimal
from typing import Optional, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class ToolBase(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    brand: str = Field(min_length=1, max_length=100)
    price_per_day: float = Field(gt=0)
    description: Optional[str] = None
    specs: Optional[str] = None
    image_url: Optional[str] = None
    is_available: bool = True


class ToolCreate(ToolBase):
    pass


class Tool(ToolBase, ORMModel):
    id: int


class ClientBase(BaseModel):
    full_name: str = Field(min_length=2, max_length=200)
    phone: str = Field(min_length=7, max_length=30)


class ClientCreate(ClientBase):
    pass


class Client(ClientBase, ORMModel):
    id: int


class OrderCreate(BaseModel):
    tool_id: int = Field(gt=0)
    client_id: int = Field(gt=0)
    rental_start: datetime
    rental_end: datetime

    @field_validator("rental_start", "rental_end")
    @classmethod
    def normalize_datetime(cls, value: datetime) -> datetime:
        if value.tzinfo is not None:
            return value.astimezone(timezone.utc).replace(tzinfo=None)
        return value


class Order(ORMModel):
    id: int
    tool_id: int
    client_id: int
    days: int
    rental_start: datetime
    rental_end: datetime
    total_cost: float
    is_closed: bool


class PublicOrderCreate(BaseModel):
    tool_id: int = Field(gt=0)
    full_name: str = Field(min_length=2, max_length=200)
    phone: str = Field(min_length=7, max_length=30)
    days: int = Field(ge=1, le=365)


class RepairRequest(BaseModel):
    full_name: str = Field(min_length=2, max_length=200)
    phone: str = Field(min_length=7, max_length=30)
    issue: str = Field(min_length=3, max_length=2000)


class UserRegister(BaseModel):
    username: str = Field(min_length=3, max_length=100, pattern=r"^[A-Za-z0-9_.-]+$")
    password: str = Field(min_length=12, max_length=128)
    bootstrap_token: Optional[str] = None


class UserPublic(ORMModel):
    id: int
    username: str
    role: str
    is_active: bool


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class LoginRequest(BaseModel):
    username: str
    password: str


class PaymentCreate(BaseModel):
    order_id: int = Field(gt=0)
    amount: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    status: Literal["pending", "paid", "failed", "refunded"] = "paid"
    method: str = Field(min_length=2, max_length=30)
    reference: Optional[str] = Field(default=None, max_length=120)
    paid_at: Optional[datetime] = None

    @field_validator("method")
    @classmethod
    def normalize_method(cls, value: str) -> str:
        value = value.strip().lower()
        if not value:
            raise ValueError("Метод платежу не може бути порожнім")
        return value

    @field_validator("reference")
    @classmethod
    def normalize_reference(cls, value: Optional[str]) -> Optional[str]:
        return value.strip() or None if value is not None else None

    @field_validator("paid_at")
    @classmethod
    def normalize_paid_at(cls, value: Optional[datetime]) -> Optional[datetime]:
        if value is not None and value.tzinfo is not None:
            return value.astimezone(timezone.utc).replace(tzinfo=None)
        return value


class PaymentPublic(ORMModel):
    id: int
    order_id: int
    amount: Decimal
    status: str
    method: str
    reference: Optional[str]
    paid_at: Optional[datetime]
    created_at: datetime
