import uuid
from pathlib import Path

from fastapi import (
    APIRouter, Depends, File, Form, HTTPException,
    UploadFile, status,
)
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from auth import create_access_token, hash_password, require_admin, verify_password
from config import settings
from database import get_session
from models import Category, Order, OrderStatus, Product, ProductImage, ProductVariant

router = APIRouter(prefix="/admin", tags=["admin"])

UPLOAD_DIR = Path("static/images")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
ALLOWED_TYPES = {"image/jpeg", "image/png", "image/webp"}


# ─── Auth ─────────────────────────────────────────────────────────────────────

@router.post("/login")
async def login(form: OAuth2PasswordRequestForm = Depends()):
    if form.username != settings.admin_username or form.password != settings.admin_password:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials",
        )
    token = create_access_token({"sub": form.username})
    return {"access_token": token, "token_type": "bearer"}


# ─── Categories ───────────────────────────────────────────────────────────────

@router.get("/categories")
async def list_categories(
    session: AsyncSession = Depends(get_session),
    _: str = Depends(require_admin),
):
    result = await session.execute(select(Category).order_by(Category.id))
    return result.scalars().all()


@router.post("/categories", status_code=status.HTTP_201_CREATED)
async def create_category(
    name: str = Form(...),
    slug: str = Form(...),
    session: AsyncSession = Depends(get_session),
    _: str = Depends(require_admin),
):
    existing = await session.execute(select(Category).where(Category.slug == slug))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Slug already exists")
    cat = Category(name=name, slug=slug)
    session.add(cat)
    await session.commit()
    await session.refresh(cat)
    return cat


# ─── Products ─────────────────────────────────────────────────────────────────

@router.get("/products")
async def list_products(
    session: AsyncSession = Depends(get_session),
    _: str = Depends(require_admin),
):
    result = await session.execute(
        select(Product)
        .options(
            selectinload(Product.images),
            selectinload(Product.variants),
            selectinload(Product.category),
        )
        .order_by(Product.id)
    )
    products = result.scalars().all()
    return [
        {
            "id": p.id,
            "title": p.title,
            "base_price": float(p.base_price),
            "is_active": p.is_active,
            "category": {"id": p.category.id, "name": p.category.name} if p.category else None,
            "images": [{"id": img.id, "url": img.url} for img in p.images],
            "variants": [
                {"id": v.id, "size": v.size, "color": v.color, "stock_quantity": v.stock_quantity}
                for v in p.variants
            ],
        }
        for p in products
    ]


@router.post("/products", status_code=status.HTTP_201_CREATED)
async def create_product(
    title: str = Form(...),
    base_price: float = Form(...),
    category_id: int = Form(...),
    is_active: bool = Form(True),
    session: AsyncSession = Depends(get_session),
    _: str = Depends(require_admin),
):
    product = Product(
        title=title,
        base_price=base_price,
        category_id=category_id,
        is_active=is_active,
    )
    session.add(product)
    await session.commit()
    await session.refresh(product)
    return {"id": product.id, "title": product.title}


@router.patch("/products/{product_id}")
async def update_product(
    product_id: int,
    title: str = Form(None),
    base_price: float = Form(None),
    category_id: int = Form(None),
    is_active: bool = Form(None),
    session: AsyncSession = Depends(get_session),
    _: str = Depends(require_admin),
):
    product = await session.get(Product, product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    if title is not None:
        product.title = title
    if base_price is not None:
        product.base_price = base_price
    if category_id is not None:
        product.category_id = category_id
    if is_active is not None:
        product.is_active = is_active
    await session.commit()
    return {"ok": True}


@router.delete("/products/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_product(
    product_id: int,
    session: AsyncSession = Depends(get_session),
    _: str = Depends(require_admin),
):
    product = await session.get(Product, product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    await session.delete(product)
    await session.commit()


# ─── Variants ─────────────────────────────────────────────────────────────────

@router.post("/products/{product_id}/variants", status_code=status.HTTP_201_CREATED)
async def add_variant(
    product_id: int,
    size: str = Form(...),
    color: str = Form(...),
    stock_quantity: int = Form(0),
    session: AsyncSession = Depends(get_session),
    _: str = Depends(require_admin),
):
    product = await session.get(Product, product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    variant = ProductVariant(
        product_id=product_id,
        size=size,
        color=color,
        stock_quantity=stock_quantity,
    )
    session.add(variant)
    await session.commit()
    await session.refresh(variant)
    return {"id": variant.id, "size": variant.size, "color": variant.color, "stock_quantity": variant.stock_quantity}


@router.patch("/variants/{variant_id}")
async def update_variant(
    variant_id: int,
    stock_quantity: int = Form(...),
    session: AsyncSession = Depends(get_session),
    _: str = Depends(require_admin),
):
    variant = await session.get(ProductVariant, variant_id)
    if not variant:
        raise HTTPException(status_code=404, detail="Variant not found")
    variant.stock_quantity = stock_quantity
    await session.commit()
    return {"ok": True}


@router.delete("/variants/{variant_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_variant(
    variant_id: int,
    session: AsyncSession = Depends(get_session),
    _: str = Depends(require_admin),
):
    variant = await session.get(ProductVariant, variant_id)
    if not variant:
        raise HTTPException(status_code=404, detail="Variant not found")
    await session.delete(variant)
    await session.commit()


# ─── Images ───────────────────────────────────────────────────────────────────

@router.post("/products/{product_id}/images", status_code=status.HTTP_201_CREATED)
async def upload_image(
    product_id: int,
    file: UploadFile = File(...),
    session: AsyncSession = Depends(get_session),
    _: str = Depends(require_admin),
):
    product = await session.get(Product, product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    if file.content_type not in ALLOWED_TYPES:
        raise HTTPException(status_code=400, detail="Only jpeg, png, webp allowed")
    contents = await file.read()
    if len(contents) > 10 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="Max 10MB")
    ext = file.filename.rsplit(".", 1)[-1].lower()
    filename = f"{product_id}_{uuid.uuid4().hex}.{ext}"
    (UPLOAD_DIR / filename).write_bytes(contents)
    result = await session.execute(
        select(ProductImage)
        .where(ProductImage.product_id == product_id)
        .order_by(ProductImage.sort_order.desc())
    )
    existing = result.scalars().first()
    next_order = (existing.sort_order + 1) if existing else 0
    image = ProductImage(
        product_id=product_id,
        url=f"/static/images/{filename}",
        sort_order=next_order,
    )
    session.add(image)
    await session.commit()
    await session.refresh(image)
    return {"id": image.id, "url": image.url}


@router.delete("/images/{image_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_image(
    image_id: int,
    session: AsyncSession = Depends(get_session),
    _: str = Depends(require_admin),
):
    image = await session.get(ProductImage, image_id)
    if not image:
        raise HTTPException(status_code=404, detail="Image not found")
    file_path = Path(image.url.lstrip("/"))
    if file_path.exists():
        file_path.unlink()
    await session.delete(image)
    await session.commit()


# ─── Orders ───────────────────────────────────────────────────────────────────

@router.get("/orders")
async def list_orders(
    session: AsyncSession = Depends(get_session),
    _: str = Depends(require_admin),
):
    result = await session.execute(
        select(Order)
        .options(selectinload(Order.items))
        .order_by(Order.created_at.desc())
    )
    orders = result.scalars().all()
    return [
        {
            "id": o.id,
            "customer_name": o.customer_name,
            "customer_phone": o.customer_phone,
            "delivery_address": o.delivery_address,
            "total_amount": float(o.total_amount),
            "status": o.status,
            "created_at": o.created_at.isoformat(),
            "items": [
                {
                    "id": i.id,
                    "product_variant_id": i.product_variant_id,
                    "quantity": i.quantity,
                    "price_at_purchase": float(i.price_at_purchase),
                }
                for i in o.items
            ],
        }
        for o in orders
    ]


@router.patch("/orders/{order_id}/status")
async def update_order_status(
    order_id: int,
    new_status: OrderStatus = Form(...),
    session: AsyncSession = Depends(get_session),
    _: str = Depends(require_admin),
):
    order = await session.get(Order, order_id)
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    order.status = new_status
    await session.commit()
    return {"ok": True, "status": new_status}