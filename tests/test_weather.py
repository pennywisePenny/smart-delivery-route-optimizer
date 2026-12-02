"""Weather service, selection isolation and recovery through the Streamlit page."""
import json
from pathlib import Path

import pytest
import requests
from streamlit.testing.v1 import AppTest

from core.checks import ValidationError
from core.models import Network
from services import weather_service as service


@pytest.fixture
def provider(monkeypatch):
    payload = {"timezone": "Asia/Colombo",
               "current": {"time": "2026-11-29T08:15", "temperature_2m": 27.5,
                           "weather_code": 2, "wind_speed_10m": 0},
               "daily": {"time": ["2026-11-29", "2026-11-30", "2026-12-01"],
                         "weather_code": [3, 63, 999], "temperature_2m_min": [24, 23, 24],
                         "temperature_2m_max": [30, 31, 29], "precipitation_probability_max": [0, 82, None]}}
    response = requests.Response()
    response.status_code = 200
    calls = []

    def get(url, *, params, headers, timeout):
        assert url == service.FORECAST_URL and timeout == (4, 10)
        calls.append(params)
        response._content = json.dumps(payload).encode()
        return response

    monkeypatch.setattr(service.requests, "get", get)
    return payload, response, calls


def test_forecast_contract(provider, network):
    _, _, calls = provider
    loc = network.locations["A"]
    result = service.fetch_forecast(loc)
    assert (calls[0]["latitude"], calls[0]["longitude"]) == (loc.latitude, loc.longitude)
    assert calls[0]["forecast_days"] == 3 and calls[0]["timezone"] == "auto"
    assert result.temperature_c == 27.5 and result.condition == "Partly cloudy" and result.wind_kmh == 0
    assert result.days[1].condition == "Moderate rain" and result.days[1].precipitation_chance == 82
    assert result.days[2].condition == "Condition unavailable" and result.days[2].precipitation_chance is None


@pytest.mark.parametrize("bad", ["timezone", "dates", "number", "time", "missing"])
def test_malformed_forecast(provider, network, bad):
    payload, _, _ = provider
    if bad == "timezone":
        payload["timezone"] = ""
    elif bad == "dates":
        payload["daily"]["time"].pop()
    elif bad == "number":
        payload["current"]["temperature_2m"] = False
    elif bad == "time":
        payload["current"]["time"] = "invalid"
    else:
        del payload["daily"]
    with pytest.raises(ValidationError, match="incomplete forecast"):
        service.fetch_forecast(network.locations["A"])


@pytest.mark.parametrize("status,message", [(429, "request limit"), (503, "unavailable")])
def test_http_failure(provider, network, status, message):
    provider[1].status_code = status
    with pytest.raises(ValidationError, match=message):
        service.fetch_forecast(network.locations["A"])


def test_weather_page(provider):
    _, response, calls = provider
    at = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py"), default_timeout=25).run()
    at.radio(key="navigation").set_value("Weather Forecast").run()
    assert not calls
    at.button[0].click().run()
    assert at.metric[1].value == "27.5 °C" and len(at.dataframe[0].value) == 3
    response.status_code = 503
    at.button[0].click().run()
    assert at.warning and at.metric[1].value == "27.5 °C"
    at.selectbox[0].set_value("F").run()
    assert not at.metric and not at.dataframe
    at.button[0].click().run()
    assert at.warning and not at.metric and calls[-1]["latitude"] == 7.001
    at.selectbox[0].set_value("A").run()
    assert at.metric and len(calls) == 3
    ws = at.session_state["workspace"]
    ws.replace(Network())
    at.run()
    assert not at.selectbox and not at.metric and at.info and not at.exception
