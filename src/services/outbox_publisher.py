import asyncio
from datetime import datetime, timezone

from sqlalchemy import select

from src.broker import broker, payments_exchange
from src.config import settings
from src.db import SessionLocal
from src.models import OutboxEvent, OutboxStatus


class OutboxPublisher:
    async def run_forever(self) -> None:
        await broker.connect()
        try:
            while True:
                await self.publish_pending()
                await asyncio.sleep(settings.outbox_poll_seconds)
        finally:
            await broker.close()

    async def publish_pending(self) -> None:
        async with SessionLocal() as session:
            rows = (
                await session.scalars(
                    select(OutboxEvent)
                    .where(OutboxEvent.status == OutboxStatus.pending)
                    .order_by(OutboxEvent.id.asc())
                    .limit(100)
                )
            ).all()

            if not rows:
                return

            for row in rows:
                try:
                    await broker.publish(
                        row.payload,
                        exchange=payments_exchange,
                        routing_key="payments.new",
                    )
                    row.status = OutboxStatus.published
                    row.published_at = datetime.now(timezone.utc)
                except Exception:
                    row.attempts += 1
                    row.status = OutboxStatus.failed if row.attempts >= 3 else OutboxStatus.pending

            await session.commit()
