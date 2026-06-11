from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from prometheus_client import Counter, make_asgi_app

from app.config import get_settings
from app.logging_setup import get_logger

log = get_logger(__name__)

# Métricas Prometheus (consumidas pelo Grafana)
WEBHOOK_EVENTS_TOTAL = Counter(
    "webhook_events_total", "Eventos de webhook recebidos", ["object_kind"]
)
WEBHOOK_ERRORS_TOTAL = Counter(
    "webhook_errors_total", "Erros no endpoint de webhook", ["status_code"]
)
WORKER_EVENTS_TOTAL = Counter(
    "worker_events_total", "Eventos processados pelo worker", ["result"]
)
SYNC_RUNS_TOTAL = Counter(
    "sync_runs_total", "Execuções do job de sync do Kanban", ["status"]
)


def setup_tracing(service_name: str) -> trace.Tracer:
    """Configura OpenTelemetry com exportação OTLP (no-op se endpoint não definido)."""
    settings = get_settings()
    provider = TracerProvider(resource=Resource.create({"service.name": service_name}))
    if settings.otel_exporter_otlp_endpoint:
        exporter = OTLPSpanExporter(endpoint=settings.otel_exporter_otlp_endpoint)
        provider.add_span_processor(BatchSpanProcessor(exporter))
        log.info("otel_enabled", endpoint=settings.otel_exporter_otlp_endpoint)
    trace.set_tracer_provider(provider)
    return trace.get_tracer(service_name)


def instrument_fastapi(app) -> None:
    from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor

    FastAPIInstrumentor.instrument_app(app)


metrics_app = make_asgi_app()
