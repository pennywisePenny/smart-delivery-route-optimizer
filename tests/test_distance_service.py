"""Exercise OSRM request construction and error responses over a loopback HTTP connection."""
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from urllib.parse import parse_qs, urlsplit

import pytest
import requests

from core.checks import ValidationError
from services import distance_service as service


@pytest.fixture(scope="module")
def upstream():
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            self.server.last_request = (urlsplit(self.path), self.headers["User-Agent"])
            status, body = self.server.reply
            self.send_response(status)
            self.end_headers()
            self.wfile.write(body if isinstance(body, bytes) else json.dumps(body).encode())

        def log_message(self, *args):
            pass

    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield server
        finally:
            server.shutdown()
            thread.join()


@pytest.fixture
def lookup(upstream, network, monkeypatch):
    monkeypatch.setattr(service, "OSRM_BASE_URL", f"http://127.0.0.1:{upstream.server_port}/routed-car")
    monkeypatch.setattr(service, "_next_request", 0)
    return lambda: service.fetch_driving_distance(network.locations["A"], network.locations["B"])


@pytest.mark.parametrize("metres", [0, 1234.5])
def test_distance_and_request(upstream, lookup, metres):
    upstream.reply = 200, {"code": "Ok", "routes": [{"distance": metres}]}
    assert lookup() == metres / 1000
    url, agent = upstream.last_request
    assert url.path == "/routed-car/route/v1/driving/79.8612000,6.9271000;79.8900000,6.9600000"
    assert parse_qs(url.query) == {"overview": ["false"], "steps": ["false"], "radiuses": ["1000;1000"]}
    assert agent.startswith("SmartDeliveryRouteOptimizer/")


@pytest.mark.parametrize("status,body,message", [
    (400, {"code": "NoSegment"}, "No driving route"),
    (200, {"code": "NoRoute"}, "No driving route"),
    (400, {"code": "InvalidQuery"}, "could not calculate"),
    (429, b"", "busy"),
    (503, b"Unavailable", "unavailable"),
    (200, b"<html>", "unreadable"),
    (200, {"code": "Ok", "routes": []}, "incomplete"),
    (200, {"code": "Ok", "routes": [{"distance": -1}]}, "negative"),
    (200, {"code": "Ok", "routes": [{"distance": True}]}, "finite"),
    (200, {"code": "Ok", "routes": [{"distance": float("nan")}]}, "finite"),
])
def test_provider_failures(upstream, lookup, status, body, message):
    upstream.reply = status, body
    with pytest.raises(ValidationError, match=message):
        lookup()


def test_timeout(lookup, monkeypatch):
    def timeout(*args, **kwargs):
        assert kwargs["timeout"] == (4, 10)
        raise requests.Timeout()

    monkeypatch.setattr(service.requests, "get", timeout)
    with pytest.raises(ValidationError, match="unavailable"):
        lookup()


def test_rate_limit(upstream, lookup, monkeypatch):
    monkeypatch.setattr(service, "monotonic", lambda: 10)
    upstream.reply = 200, {"code": "Ok", "routes": [{"distance": 350}]}
    assert lookup() == 0.35
    with pytest.raises(ValidationError, match="wait a second"):
        lookup()


def test_same_location(network):
    with pytest.raises(ValidationError, match="two different"):
        service.fetch_driving_distance(network.locations["A"], network.locations["A"])


def test_http_outage_preserves_saved_road(upstream, lookup):
    from pathlib import Path
    from streamlit.testing.v1 import AppTest

    upstream.reply = 503, b"Unavailable"
    at = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py"), default_timeout=25).run()
    at.radio(key="navigation").set_value("Manage Roads").run()
    at.radio(key="road_mode").set_value("Edit road").run()
    next(b for b in at.button if b.label == "Fetch driving distance").click().run()
    assert "unavailable" in at.warning[0].value and not at.exception
    ws = at.session_state["workspace"]
    assert at.number_input[0].value == 4 and ws.network.roads["R1"].distance_km == 4 and ws.revision == 0
