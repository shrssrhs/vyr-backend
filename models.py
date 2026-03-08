from datetime import datetime
from enum import Enum as PyEnum

from sqlalchemy import (
    BigInteger, Boolean, Column, DateTime, Enum, ForeignKey,
    Integer, Numeric, String, Text, func,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, relationship


class Base(DeclarativeBase):
    pass


class OrderStatus(str, PyEnum):
    pending = "pending"
    confirmed = "confirmed"
    shipped = "shipped"
    cancelled = "cancelled"


# ─── Catalogue ────────────────────────────────────────────────────────────────

class Category(Base):
    __tablename__ = "categories"

    id: Mapped[int] = Column(Integer, primary_key=True)
    name: Mapped[str] = Column(String(128), nullable=False)
    slug: Mapped[str] = Column(String(128), nullable=False, unique=True, index=True)

    products: Mapped[list["Product"]] = relationship(back_populates="category")


class Product(Base):
    __tablename__ = "products"

    id: Mapped[int] = Column(Integer, primary_key=True)
    category_id: Mapped[int] = Column(
        Integer, ForeignKey("categories.id", ondelete="SET NULL"), nullable=True, index=True
    )
    title: Mapped[str] = Column(String(256), nullable=False)
    base_price: Mapped[float] = Column(Numeric(10, 2), nullable=False)
    is_active: Mapped[bool] = Column(Boolean, nullable=False, default=True)

    category: Mapped["Category"] = relationship(back_populates="products")
    variants: Mapped[list["ProductVariant"]] = relationship(back_populates="product")
    images: Mapped[list["ProductImage"]] = relationship(
        back_populates="product",
        order_by="ProductImage.sort_order",
        cascade="all, delete-orphan",
    )


class ProductImage(Base):
    __tablename__ = "product_images"

    id: Mapped[int] = Column(Integer, primary_key=True)
    product_id: Mapped[int] = Column(
        Integer, ForeignKey("products.id", ondelete="CASCADE"), nullable=False, index=True
    )
    url: Mapped[str] = Column(String(512), nullable=False)
    sort_order: Mapped[int] = Column(Integer, default=0, nullable=False)

    product: Mapped["Product"] = relationship(back_populates="images")


class ProductVariant(Base):
    __tablename__ = "product_variants"

    id: Mapped[int] = Column(Integer, primary_key=True)
    product_id: Mapped[int] = Column(
        Integer, ForeignKey("products.id", ondelete="CASCADE"), nullable=False, index=True
    )
    size: Mapped[str] = Column(String(32), nullable=False)
    color: Mapped[str] = Column(String(64), nullable=False)
    stock_quantity: Mapped[int] = Column(Integer, nullable=False, default=0)

    product: Mapped["Product"] = relationship(back_populates="variants")
    order_items: Mapped[list["OrderItem"]] = relationship(back_populates="variant")


# ─── Orders ───────────────────────────────────────────────────────────────────

class Order(Base):
    __tablename__ = "orders"

    id: Mapped[int] = Column(BigInteger, primary_key=True)
    customer_name: Mapped[str] = Column(String(256), nullable=False)
    customer_phone: Mapped[str] = Column(String(32), nullable=False)
    delivery_address: Mapped[str] = Column(Text, nullable=False)
    total_amount: Mapped[float] = Column(Numeric(10, 2), nullable=False)
    status: Mapped[OrderStatus] = Column(
        Enum(OrderStatus), nullable=False, default=OrderStatus.pending, index=True
    )
    created_at: Mapped[datetime] = Column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    items: Mapped[list["OrderItem"]] = relationship(
        back_populates="order", cascade="all, delete-orphan"
    )


class OrderItem(Base):
    __tablename__ = "order_items"

    id: Mapped[int] = Column(BigInteger, primary_key=True)
    order_id: Mapped[int] = Column(
        BigInteger, ForeignKey("orders.id", ondelete="CASCADE"), nullable=False, index=True
    )
    product_variant_id: Mapped[int] = Column(
        Integer, ForeignKey("product_variants.id", ondelete="RESTRICT"), nullable=False
    )
    quantity: Mapped[int] = Column(Integer, nullable=False)
    price_at_purchase: Mapped[float] = Column(Numeric(10, 2), nullable=False)

    order: Mapped["Order"] = relationship(back_populates="items")
    variant: Mapped["ProductVariant"] = relationship(back_populates="order_items")