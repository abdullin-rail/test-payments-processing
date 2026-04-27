import uuid

from fastapi import APIRouter, Depends, Header, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.auth import check_api_key
from src.db import get_db
from src.schemas.payment import PaymentCreateIn, PaymentCreateOut, PaymentDetailsOut
from src.services.payment_service import PaymentService


router = APIRouter(
    prefix="/api/v1/payments",
    tags=["payments"],
    dependencies=[Depends(check_api_key)],
)
payment_service = PaymentService()


@router.post("", response_model=PaymentCreateOut, status_code=status.HTTP_202_ACCEPTED)
async def create_payment(
    body: PaymentCreateIn,
    session: AsyncSession = Depends(get_db),
    idempotency_key: str = Header(..., alias="Idempotency-Key"),
) -> PaymentCreateOut:
    if not idempotency_key.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Idempotency-Key header is required",
        )

    payment = await payment_service.create_payment(
        session=session,
        payload=body,
        idempotency_key=idempotency_key.strip(),
    )
    return PaymentCreateOut(
        payment_id=payment.id,
        status=payment.status,
        created_at=payment.created_at,
    )


@router.get("/{payment_id}", response_model=PaymentDetailsOut)
async def get_payment(
    payment_id: uuid.UUID,
    session: AsyncSession = Depends(get_db),
) -> PaymentDetailsOut:
    payment = await payment_service.get_payment(session=session, payment_id=payment_id)
    return PaymentDetailsOut.model_validate(payment)
