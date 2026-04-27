import uuid
from datetime import datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models import OutboxEvent, OutboxStatus, Payment, PaymentStatus
from src.schemas.payment import PaymentCreateIn


class PaymentService:
    async def create_payment(
        self,
        session: AsyncSession,
        payload: PaymentCreateIn,
        idempotency_key: str,
    ) -> Payment:
        existing = await session.scalar(
            select(Payment).where(Payment.idempotency_key == idempotency_key)
        )
        if existing:
            return existing

        payment = Payment(
            id=uuid.uuid4(),
            amount=payload.amount,
            currency=payload.currency,
            description=payload.description,
            metadata_json=payload.metadata,
            status=PaymentStatus.pending,
            idempotency_key=idempotency_key,
            webhook_url=str(payload.webhook_url),
        )

        event = OutboxEvent(
            event_type="payment.created",
            payload={
                "payment_id": str(payment.id),
                "webhook_url": payment.webhook_url,
            },
            status=OutboxStatus.pending,
            attempts=0,
        )

        session.add(payment)
        session.add(event)
        await session.commit()
        await session.refresh(payment)
        return payment

    async def get_payment(self, session: AsyncSession, payment_id: uuid.UUID) -> Payment:
        payment = await session.get(Payment, payment_id)
        if not payment:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Payment not found",
            )
        return payment

    async def mark_payment_result(
        self,
        session: AsyncSession,
        payment_id: uuid.UUID,
        is_success: bool,
    ) -> Payment | None:
        payment = await session.get(Payment, payment_id)
        if payment is None:
            return None

        payment.status = PaymentStatus.succeeded if is_success else PaymentStatus.failed
        payment.processed_at = datetime.now(timezone.utc)
        await session.commit()
        await session.refresh(payment)
        return payment
