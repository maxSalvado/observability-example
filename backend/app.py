
from flask import Flask, jsonify, request, Response
from prometheus_client import generate_latest, CONTENT_TYPE_LATEST
from flask_cors import CORS
import random, time, os, logging

# OpenTelemetry (manual SDK setup)
from opentelemetry import trace, metrics
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter

from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import PeriodicExportingMetricReader
from opentelemetry.exporter.otlp.proto.http.metric_exporter import OTLPMetricExporter

from opentelemetry.instrumentation.flask import FlaskInstrumentor
from opentelemetry.instrumentation.logging import LoggingInstrumentor
from opentelemetry.instrumentation.requests import RequestsInstrumentor
import random

app = Flask(__name__)
CORS(app, resources={r"/*": {"origins": ["http://localhost:4200", "http://127.0.0.1:4200"]}})

OTEL_ENDPOINT = os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT", "http://localhost:4318")
SERVICE_NAME = os.getenv("OTEL_SERVICE_NAME", "flask-api")

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s trace_id=%(otelTraceID)s span_id=%(otelSpanID)s %(message)s"
)
LoggingInstrumentor().instrument(set_logging_format=True)

logger = logging.getLogger("flask-api")

resource = Resource.create({"service.name": "flask-backend"})
provider = TracerProvider(resource=resource)
span_exporter = OTLPSpanExporter(endpoint="http://localhost:8080/v1/traces")
provider.add_span_processor(BatchSpanProcessor(span_exporter))
trace.set_tracer_provider(provider)
tracer = trace.get_tracer(__name__)

FlaskInstrumentor().instrument_app(app)
RequestsInstrumentor().instrument()

metric_reader = PeriodicExportingMetricReader(OTLPMetricExporter(endpoint="http://localhost:8080/v1/metrics"))
meter_provider = MeterProvider(resource=resource, metric_readers=[metric_reader])
metrics.set_meter_provider(meter_provider)
meter = metrics.get_meter(SERVICE_NAME)

request_counter = meter.create_counter(
    name="demo_requests_total",
    unit="1",
    description="Total number of /api/quote requests"
)

latency_hist = meter.create_histogram(
    name="demo_request_latency_ms",
    unit="ms",
    description="Latency distribution for /api/quote"
)

error_counter = meter.create_counter(
    name="demo_request_errors_total",
    unit="1",
    description="Total number of simulated errors"
)

SIDEREAL_POOL = [
    "Planet Mercury",
    "Planet Venus",
    "Planet Earth",
    "Planet Mars",
    "Planet Jupiter",
    "Planet Saturn",
    "Planet Uranus",
    "Planet Neptune",
    "Dwarf Planet Pluto",
    "Dwarf Planet Ceres",
    "Dwarf Planet Eris",
    "Dwarf Planet Haumea",
    "Dwarf Planet Makemake",
    "Star Sun",
    "Star Sirius",
    "Star Betelgeuse",
    "Star Vega",
    "Star Rigel",
    "Star Deneb",
    "Star Proxima Centauri",
    "Star Alpha Centauri A",
    "Star Polaris",
    "Star Antares",
    "Star Arcturus",
    "Star Aldebaran",
    "Galaxy Milky Way",
    "Galaxy Andromeda",
    "Galaxy Triangulum",
    "Galaxy Sombrero",
    "Galaxy Whirlpool",
    "Galaxy Pinwheel",
    "Galaxy Centaurus A",
    "Galaxy Large Magellanic Cloud",
    "Galaxy Small Magellanic Cloud",
    "Nebula Orion",
    "Nebula Crab",
    "Nebula Ring",
    "Nebula Eagle",
    "Nebula Carina",
    "Nebula Lagoon",
    "Nebula Trifid",
    "Nebula Helix",
    "Nebula Cat's Eye",
    "Nebula Horsehead",
    "Nebula Rosette",
    "Cluster Pleiades",
    "Cluster Hyades",
    "Cluster Omega Centauri",
    "Cluster 47 Tucanae",
    "Black Hole Sagittarius A*",
    "Black Hole M87*",
    "Black Hole Cygnus X-1",
    "Quasar 3C 273",
    "Quasar 3C 48",
    "Pulsar Vela",
    "Pulsar Crab",
    "Pulsar PSR B1919+21",
    "Comet Halley",
    "Comet Hale-Bopp",
    "Comet NEOWISE",
    "Exoplanet Kepler-452b",
    "Exoplanet 51 Pegasi b",
    "Exoplanet Proxima b",
    "Exoplanet TRAPPIST-1e",
]

@app.get("/api/sideral-pool")
def sideral_pool():
    start = time.time()
    delay_ms = float(request.args.get("delay_ms", 0))
    error_rate = float(request.args.get("error_rate", 0.0))

    time.sleep((delay_ms / 1000.0) + random.uniform(0, 0.2))

    request_counter.add(1, {"endpoint": "/api/sideral-pool"})
    latency_ms = (time.time() - start) * 1000.0
    latency_hist.record(latency_ms, {"endpoint": "/api/sideral-pool"})

    if random.random() < error_rate:
        error_counter.add(1, {"endpoint": "/api/sideral-pool"})
        logger.warning("Simulated error for /api/sideral-pool")
        return jsonify({"error": "simulated failure"}), 500

    logger.info("Successful /api/sideral-pool response sent")
    return jsonify({"label": random.choice(SIDEREAL_POOL), "latency_ms": round(latency_ms, 1), "ts": time.time()})

@app.route("/metrics")
def metrics():
    return Response(generate_latest(), mimetype=CONTENT_TYPE_LATEST)

if __name__ == "__main__":
    port = int(os.getenv("PORT", "5000"))
    app.run(host="0.0.0.0", port=port)
