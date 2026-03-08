import os
import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from database import get_session
from models import Product, ProductImage

router = APIRouter(prefix="/products", tags=["products"])

UPLOAD_DIR = Path("static/images")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

ALLOWED_TYPES = {"image/jpeg", "image/png", "image/webp"}
MAX_SIZE_MB = 10


# ─── GET /products/ ───────────────────────────────────────────────────────────

@router.get("/")
async def list_products(session: AsyncSession = Depends(get_session)):
    result = await session.execute(
        select(Product)
        .where(Product.is_active == True)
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
            "category": p.category.name if p.category else None,
            "images": [img.url for img in p.images],
            "variants": [
                {
                    "id": v.id,
                    "size": v.size,
                    "color": v.color,
                    "stock_quantity": v.stock_quantity,
                }
                for v in p.variants
            ],
        }
        for p in products
    ]


# ─── POST /products/{id}/images ───────────────────────────────────────────────

@router.post("/{product_id}/images", status_code=status.HTTP_201_CREATED)
async def upload_image(
    product_id: int,
    file: UploadFile = File(...),
    session: AsyncSession = Depends(get_session),
):
    # Validate product exists
    product = await session.get(Product, product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    # Validate file type
    if file.content_type not in ALLOWED_TYPES:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid file type. Allowed: jpeg, png, webp",
        )

    # Validate file size
    contents = await file.read()
    if len(contents) > MAX_SIZE_MB * 1024 * 1024:
        raise HTTPException(
            status_code=400,
            detail=f"File too large. Max {MAX_SIZE_MB}MB",
        )

    # Save file with unique name
    ext = file.filename.rsplit(".", 1)[-1].lower()
    filename = f"{product_id}_{uuid.uuid4().hex}.{ext}"
    file_path = UPLOAD_DIR / filename
    file_path.write_bytes(contents)

    # Get current max sort_order for this product
    result = await session.execute(
        select(ProductImage)
        .where(ProductImage.product_id == product_id)
        .order_by(ProductImage.sort_order.desc())
    )
    existing = result.scalars().first()
    next_order = (existing.sort_order + 1) if existing else 0

    # Save to DB — url is the public path served by FastAPI StaticFiles
    image = ProductImage(
        product_id=product_id,
        url=f"/static/images/{filename}",
        sort_order=next_order,
    )
    session.add(image)
    await session.commit()
    await session.refresh(image)

    return {"id": image.id, "url": image.url, "sort_order": image.sort_order}


# ─── DELETE /products/images/{image_id} ───────────────────────────────────────

@router.delete("/images/{image_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_image(
    image_id: int,
    session: AsyncSession = Depends(get_session),
):
    image = await session.get(ProductImage, image_id)
    if not image:
        raise HTTPException(status_code=404, detail="Image not found")

    # Delete file from disk
    file_path = Path(image.url.lstrip("/"))
    if file_path.exists():
        file_path.unlink()

    await session.delete(image)
    await session.commit()