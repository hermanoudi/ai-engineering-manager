import asyncio
import json

import aio_pika

from app.config import get_settings
from app.db import connect_mongo
from app.logging_setup import configure_logging, get_logger
from app.models import ensure_indexes
from app.observability import WORKER_EVENTS_TOTAL, setup_tracing
from app.redis_client import get_redis
from app.workers.processor import process_gitlab_event

log = get_logger(__name__)


async def main() -> None:
    configure_logging()
    settings = get_settings()
    tracer = setup_tracing("ai-em-assistant-worker")
    db = await connect_mongo()
    await ensure_indexes(db)
    redis = get_redis()

    connection = await aio_pika.connect_robust(settings.rabbitmq_uri)
    channel = await connection.channel()
    await channel.set_qos(prefetch_count=10)
    queue = await channel.declare_queue(settings.gitlab_queue_name, durable=True)

    log.info("worker_started", queue=settings.gitlab_queue_name)

    async with queue.iterator() as messages:
        async for message in messages:
            async with message.process(requeue=False):
                # Um span por mensagem consumida (tracing ponta a ponta)
                with tracer.start_as_current_span("process_gitlab_event"):
                    try:
                        payload = json.loads(message.body)
                        event_uuid = str(message.headers.get("event_uuid", ""))
                        await process_gitlab_event(db, redis, payload, event_uuid)
                        WORKER_EVENTS_TOTAL.labels(result="success").inc()
                    except Exception as exc:
                        # Ack mesmo em erro para não criar poison message;
                        # o evento bruto fica rastreável pelo log estruturado.
                        WORKER_EVENTS_TOTAL.labels(result="error").inc()
                        log.error("worker_message_failed", error=str(exc))


if __name__ == "__main__":
    asyncio.run(main())
