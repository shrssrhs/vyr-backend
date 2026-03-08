import logging
import httpx

from config import settings

logger = logging.getLogger(__name__)

TELEGRAM_API = "https://api.telegram.org/bot{token}/sendMessage"


async def send_telegram_notification(order) -> None:
    """
    Отправляет уведомление о новом заказе админу в Telegram.
    Fire-and-forget — не блокирует ответ клиенту.
    """
    if not settings.telegram_bot_token or not settings.telegram_chat_id:
        logger.warning("Telegram not configured, skipping notification")
        return

    # Формируем список товаров
    items_text = "\n".join([
        f"  • Variant #{item.product_variant_id} × {item.quantity} — ₴{float(item.price_at_purchase):,.0f}"
        for item in order.items
    ])

    message = (
        f"🛍 <b>НОВЕ ЗАМОВЛЕННЯ #{order.id}</b>\n"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"👤 <b>Ім'я:</b> {order.customer_name}\n"
        f"📞 <b>Телефон:</b> {order.customer_phone}\n"
        f"📍 <b>Адреса:</b> {order.delivery_address}\n"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"🧾 <b>Товари:</b>\n{items_text}\n"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"💰 <b>Сума:</b> ₴{float(order.total_amount):,.0f}"
    )

    url = TELEGRAM_API.format(token=settings.telegram_bot_token)

    try:
        async with httpx.AsyncClient(timeout=10) as client:
            response = await client.post(url, json={
                "chat_id": settings.telegram_chat_id,
                "text": message,
                "parse_mode": "HTML",
            })
            if response.status_code != 200:
                logger.error("Telegram API error: %s", response.text)
    except Exception as e:
        logger.error("Failed to send Telegram notification: %s", e)