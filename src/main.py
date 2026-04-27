import asyncio
from contextlib import asynccontextmanager, suppress

from fastapi import FastAPI

from src.api.payments import router as payments_router
from src.services.outbox_publisher import OutboxPublisher


@asynccontextmanager
async def lifespan(_: FastAPI):
    publisher = OutboxPublisher()
    task = asyncio.create_task(publisher.run_forever())
    try:
        yield
    finally:
        task.cancel()
        with suppress(asyncio.CancelledError):
            await task


app = FastAPI(title="Async Payments Service", version="1.0.0", lifespan=lifespan)
app.include_router(payments_router)
