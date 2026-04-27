import asyncio
import random
import uuid

import httpx
from faststream import FastStream

from src.broker import (
    broker,
    payments_dlq_queue,
    payments_exchange,
    payments_new_queue,
)
from src.config import settings
from src.db import SessionLocal
from src.services.payment_service import PaymentService


app = FastStream(broker)
payment_service = PaymentService()


async def send_webhook_with_retry(webhook_url: str, payload: dict) -> bool:
    async with httpx.AsyncClient(timeout=5.0) as client:
        for attempt in range(1, settings.webhook_retries + 1):
            try:
                response = await client.post(webhook_url, json=payload)
                if 200 <= response.status_code < 300:
                    return True
            except Exception: # В рамках тестового задания не буду обрабатывать ошибки точнее. Вообще в логи инфу нужно отправить 
                pass

            if attempt < settings.webhook_retries:
                delay = settings.webhook_retry_base_delay_seconds * (2 ** (attempt - 1))
                await asyncio.sleep(delay)

    return False


@broker.subscriber(payments_new_queue)
async def process_payment(message: dict) -> None:
    payment_id = uuid.UUID(message["payment_id"])
    is_success = random.random() < 0.9
    await asyncio.sleep(random.uniform(2, 5))

    async with SessionLocal() as session:
        payment = await payment_service.mark_payment_result(
            session=session,
            payment_id=payment_id,
            is_success=is_success,
        )
        if payment is None:
            return

        webhook_payload = {
            "payment_id": str(payment.id),
            "status": payment.status.value,
            "processed_at": payment.processed_at.isoformat() if payment.processed_at else None,
        }
        webhook_ok = await send_webhook_with_retry(payment.webhook_url, webhook_payload)

        if not webhook_ok:
            await broker.publish(
                {
                    "payment_id": str(payment.id),
                    "reason": "webhook_delivery_failed",
                    "webhook_url": payment.webhook_url,
                },
                exchange=payments_exchange,
                routing_key=payments_dlq_queue.routing_key,
            )


if __name__ == "__main__":
    asyncio.run(app.run())
