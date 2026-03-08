from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field, field_validator

from models import OrderStatus


# ─── Order creation ───────────────────────────────────────────────────────────

class OrderItemCreate(BaseModel):
    product_variant_id: int
    quantity: int = Field(ge=1)


class OrderCreate(BaseModel):
    customer_name: str = Field(min_length=2, max_length=256)
    customer_phone: str = Field(min_length=7, max_length=32)
    delivery_address: str = Field(min_length=5)
    items: list[OrderItemCreate] = Field(min_length=1)

    @field_validator("items")
    @classmethod
    def no_duplicate_variants(cls, items: list[OrderItemCreate]) -> list[OrderItemCreate]:
        ids = [i.product_variant_id for i in items]
        if len(ids) != len(set(ids)):
            raise ValueError("Duplicate product_variant_id in order items")
        return items


# ─── Response schemas ─────────────────────────────────────────────────────────

class OrderItemResponse(BaseModel):
    id: int
    product_variant_id: int
    quantity: int
    price_at_purchase: Decimal

    model_config = {"from_attributes": True}


class OrderResponse(BaseModel):
    id: int
    customer_name: str
    customer_phone: str
    delivery_address: str
    total_amount: Decimal
    status: OrderStatus
    created_at: datetime
    items: list[OrderItemResponse]

    model_config = {"from_attributes": True}