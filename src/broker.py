from faststream.rabbit import ExchangeType, RabbitBroker, RabbitExchange, RabbitQueue

from src.config import settings


payments_exchange = RabbitExchange(
    name="payments.exchange",
    type=ExchangeType.DIRECT,
    durable=True,
)

payments_new_queue = RabbitQueue(
    name="payments.new",
    routing_key="payments.new",
    durable=True,
)

payments_dlq_queue = RabbitQueue(
    name="payments.dlq",
    routing_key="payments.dlq",
    durable=True,
)

broker = RabbitBroker(settings.rabbitmq_url)
