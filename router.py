import asyncio
import logging
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from database import get_session
from models import Order, OrderItem, OrderStatus, ProductVariant
from schemas import OrderCreate, OrderResponse
from telegram import send_telegram_notification

router = APIRouter(prefix="/orders", tags=["orders"])
logger = logging.getLogger(__name__)


@router.post("/", response_model=OrderResponse, status_code=status.HTTP_201_CREATED)
async def create_order(
    payload: OrderCreate,
    session: AsyncSession = Depends(get_session),
) -> Order:
    variant_ids = [item.product_variant_id for item in payload.items]

    result = await session.execute(
        select(ProductVariant)
        .where(ProductVariant.id.in_(variant_ids))
        .options(selectinload(ProductVariant.product))
        .with_for_update()
    )
    variants: dict[int, ProductVariant] = {v.id: v for v in result.scalars().all()}

    missing = set(variant_ids) - variants.keys()
    if missing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"ProductVariant(s) not found: {sorted(missing)}",
        )

    insufficient = [
        f"variant_id={item.product_variant_id} (запитано {item.quantity}, "
        f"доступно {variants[item.product_variant_id].stock_quantity})"
        for item in payload.items
        if variants[item.product_variant_id].stock_quantity < item.quantity
    ]
    if insufficient:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Недостатньо товару: {'; '.join(insufficient)}",
        )

    order_items: list[OrderItem] = []
    total: Decimal = Decimal("0.00")

    for item in payload.items:
        variant = variants[item.product_variant_id]
        price = Decimal(str(variant.product.base_price))
        variant.stock_quantity -= item.quantity
        total += price * item.quantity
        order_items.append(OrderItem(
            product_variant_id=variant.id,
            quantity=item.quantity,
            price_at_purchase=price,
        ))

    order = Order(
        customer_name=payload.customer_name,
        customer_phone=payload.customer_phone,
        delivery_address=payload.delivery_address,
        total_amount=total,
        status=OrderStatus.pending,
        items=order_items,
    )

    session.add(order)
    await session.commit()

    # Загружаем order с items для уведомления
    await session.refresh(order)
    result = await session.execute(
        select(Order)
        .where(Order.id == order.id)
        .options(selectinload(Order.items))
    )
    order_with_items = result.scalar_one()

    # Fire-and-forget — не блокирует ответ
    asyncio.create_task(send_telegram_notification(order_with_items))

    return order