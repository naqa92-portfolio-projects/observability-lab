"""demo-api : une API minimale instrumentée comme un service de production.

Métriques Prometheus sur /metrics (scrapées via un ServiceMonitor), traces OpenTelemetry
poussées en OTLP, logs JSON avec trace_id. POST /chaos injecte latence et erreurs à chaud.
"""

import json
import logging
import os
import random
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.trace import Status, StatusCode
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Gauge, Histogram, generate_latest

SERVICE = os.environ.get("OTEL_SERVICE_NAME", "demo-api")

provider = TracerProvider(resource=Resource.create({"service.name": SERVICE}))
if os.environ.get("OTEL_EXPORTER_OTLP_TRACES_ENDPOINT"):
    provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter()))
trace.set_tracer_provider(provider)
tracer = trace.get_tracer(SERVICE)

REQUESTS = Counter("http_requests_total", "Requêtes HTTP servies", ["method", "route", "status"])
LATENCY = Histogram(
    "http_request_duration_seconds",
    "Durée des requêtes HTTP",
    ["method", "route"],
    buckets=(0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5, 5),
)
IN_FLIGHT = Gauge("http_requests_in_flight", "Requêtes en cours de traitement")
CHAOS_LATENCY = Gauge("demo_chaos_latency_seconds", "Latence injectée en plus du traitement normal")
CHAOS_ERRORS = Gauge("demo_chaos_error_ratio", "Part des requêtes forcées en erreur 500")


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        span = trace.get_current_span().get_span_context()
        entry = {
            "ts": self.formatTime(record),
            "level": record.levelname,
            "msg": record.getMessage(),
            "service": SERVICE,
        }
        if span.is_valid:
            entry["trace_id"] = format(span.trace_id, "032x")
            entry["span_id"] = format(span.span_id, "016x")
        entry.update(getattr(record, "fields", {}))
        return json.dumps(entry, ensure_ascii=False)


handler = logging.StreamHandler(sys.stdout)
handler.setFormatter(JsonFormatter())
log = logging.getLogger(SERVICE)
log.addHandler(handler)
log.setLevel(logging.INFO)

chaos = {"latency": 0.0, "error_ratio": 0.0}
chaos_lock = threading.Lock()


def load_order(order_id: int, latency: float, error_ratio: float) -> dict:
    # La latence injectée tombe dans le span base de données, l'erreur dans le span paiement :
    # la trace montre où se trouve le problème.
    with tracer.start_as_current_span(
        "db.select order", attributes={"db.system": "postgresql", "db.operation": "SELECT"}
    ):
        time.sleep(random.uniform(0.005, 0.03) + latency)
    with tracer.start_as_current_span("payment.authorize") as span:
        time.sleep(random.uniform(0.002, 0.01))
        if random.random() < error_ratio:
            error = RuntimeError("payment backend unavailable")
            span.record_exception(error)
            span.set_status(Status(StatusCode.ERROR, str(error)))
            raise error
    return {"id": order_id, "status": "shipped"}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args) -> None:
        return

    def reply(self, status: int, body: bytes, content_type: str = "application/json") -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        path = urlparse(self.path).path
        if path == "/metrics":
            return self.reply(200, generate_latest(), CONTENT_TYPE_LATEST)
        if path == "/healthz":
            return self.reply(200, b'{"status":"ok"}')
        if path.startswith("/api/orders/"):
            return self.order(path)
        self.reply(404, b'{"error":"not found"}')

    def do_POST(self) -> None:
        url = urlparse(self.path)
        if url.path != "/chaos":
            return self.reply(404, b'{"error":"not found"}')
        query = parse_qs(url.query)
        try:
            latency = float(query.get("latency_ms", ["0"])[0]) / 1000
            error_ratio = float(query.get("error_ratio", ["0"])[0])
        except ValueError:
            return self.reply(400, b'{"error":"latency_ms and error_ratio must be numbers"}')
        if not (0 <= latency <= 10 and 0 <= error_ratio <= 1):
            return self.reply(400, b'{"error":"latency_ms in [0, 10000], error_ratio in [0, 1]"}')
        with chaos_lock:
            chaos.update(latency=latency, error_ratio=error_ratio)
        CHAOS_LATENCY.set(latency)
        CHAOS_ERRORS.set(error_ratio)
        log.warning("chaos updated", extra={"fields": {"latency_ms": latency * 1000, "error_ratio": error_ratio}})
        self.reply(200, json.dumps(chaos).encode())

    def order(self, path: str) -> None:
        route = "/api/orders/{id}"
        start = time.perf_counter()
        IN_FLIGHT.inc()
        status = 200
        with tracer.start_as_current_span("GET " + route, kind=trace.SpanKind.SERVER) as span:
            span.set_attribute("http.request.method", "GET")
            span.set_attribute("http.route", route)
            try:
                order_id = int(path.rsplit("/", 1)[-1])
                with chaos_lock:
                    latency, error_ratio = chaos["latency"], chaos["error_ratio"]
                body = json.dumps(load_order(order_id, latency, error_ratio)).encode()
            except ValueError:
                status, body = 400, b'{"error":"invalid order id"}'
            except RuntimeError as error:
                status, body = 500, b'{"error":"internal error"}'
                span.record_exception(error)
                span.set_status(Status(StatusCode.ERROR, str(error)))
                log.error("order failed", extra={"fields": {"route": route, "error": str(error)}})
            span.set_attribute("http.response.status_code", status)
            duration = time.perf_counter() - start
            REQUESTS.labels("GET", route, str(status)).inc()
            LATENCY.labels("GET", route).observe(duration)
            IN_FLIGHT.dec()
            if status == 200:
                log.info("order served", extra={"fields": {"route": route, "duration_ms": round(duration * 1000, 1)}})
            self.reply(status, body)


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8080"))
    log.info("listening", extra={"fields": {"port": port}})
    ThreadingHTTPServer(("0.0.0.0", port), Handler).serve_forever()
