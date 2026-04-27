# Async payments service

Тестовый микросервис для асинхронной обработки платежей.

## Что реализовано

- FastAPI API:
  - `POST /api/v1/payments`
  - `GET /api/v1/payments/{payment_id}`
- Аутентификация через `X-API-Key`
- Идемпотентность через `Idempotency-Key`
- Outbox pattern (`payments` + `outbox` в одной транзакции)
- RabbitMQ очередь `payments.new`
- Consumer:
  - эмуляция шлюза (2-5 сек, 90% успех / 10% ошибка)
  - обновление статуса платежа
  - webhook отправка
  - retry webhook 3 раза с экспоненциальной задержкой
  - отправка в `payments.dlq`, если webhook не доставлен


## Запуск

```bash
docker compose up --build
```

Сервис будет доступен на `http://localhost:8000`.

RabbitMQ UI: `http://localhost:15672` (`guest/guest`).

## Миграции

Применяются автоматически сервисом `migrator` при старте `docker compose`.

Локально:

```bash
alembic upgrade head
```

## Пример создания платежа

```bash
curl -X POST "http://localhost:8000/api/v1/payments" \
  -H "Content-Type: application/json" \
  -H "X-API-Key: dev-secret-key" \
  -H "Idempotency-Key: payment-123" \
  -d '{
    "amount": 199.99,
    "currency": "USD",
    "description": "Order #42",
    "metadata": {"order_id": 42},
    "webhook_url": "https://webhook.site/your-id"
  }'
```

Ответ:

```json
{
  "payment_id": "uuid",
  "status": "pending",
  "created_at": "2026-04-27T10:00:00Z"
}
```

## Пример получения платежа

```bash
curl -X GET "http://localhost:8000/api/v1/payments/{payment_id}" \
  -H "X-API-Key: dev-secret-key"
```

## Поток обработки

1. API создаёт платеж в статусе `pending`.
2. В той же транзакции пишет событие в `outbox`.
3. Фоновый publisher публикует `outbox` событие в `payments.new`.
4. Consumer обрабатывает платёж и меняет статус на `succeeded` или `failed`.
5. Consumer отправляет webhook и делает retry при ошибках.
6. После 3 неудачных попыток сообщение отправляется в `payments.dlq`.
