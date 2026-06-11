import json

import aio_pika

from app.config import get_settings

_connection: aio_pika.RobustConnection | None = None
_channel: aio_pika.abc.AbstractChannel | None = None


async def _get_channel() -> aio_pika.abc.AbstractChannel:
    global _connection, _channel
    settings = get_settings()
    if _connection is None or _connection.is_closed:
        _connection = await aio_pika.connect_robust(settings.rabbitmq_uri)
        _channel = None
    if _channel is None or _channel.is_closed:
        _channel = await _connection.channel()
        await _channel.declare_queue(settings.gitlab_queue_name, durable=True)
    return _channel


async def publish_gitlab_event(payload: dict, event_uuid: str) -> None:
    settings = get_settings()
    channel = await _get_channel()
    message = aio_pika.Message(
        body=json.dumps(payload).encode(),
        headers={"event_uuid": event_uuid},
        delivery_mode=aio_pika.DeliveryMode.PERSISTENT,
    )
    await channel.default_exchange.publish(message, routing_key=settings.gitlab_queue_name)


async def close_rabbit() -> None:
    global _connection, _channel
    if _connection is not None and not _connection.is_closed:
        await _connection.close()
    _connection = None
    _channel = None
