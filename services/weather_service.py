"""Fetch local-time weather predictions for the coordinates of one network location."""
from dataclasses import dataclass
from datetime import date, datetime
from math import isfinite

import requests

from core.checks import ValidationError
from core.models import Location

FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
DAYS = 3
DAILY = ("weather_code", "temperature_2m_min", "temperature_2m_max", "precipitation_probability_max")
CONDITIONS = {
    0: "Clear sky", 1: "Mainly clear", 2: "Partly cloudy", 3: "Overcast",
    45: "Fog", 48: "Depositing rime fog", 51: "Light drizzle", 53: "Moderate drizzle", 55: "Dense drizzle",
    56: "Light freezing drizzle", 57: "Dense freezing drizzle", 61: "Slight rain", 63: "Moderate rain",
    65: "Heavy rain", 66: "Light freezing rain", 67: "Heavy freezing rain", 71: "Slight snowfall",
    73: "Moderate snowfall", 75: "Heavy snowfall", 77: "Snow grains", 80: "Slight rain showers",
    81: "Moderate rain showers", 82: "Violent rain showers", 85: "Slight snow showers", 86: "Heavy snow showers",
    95: "Thunderstorm", 96: "Thunderstorm with light hail", 97: "Heavy thunderstorm", 99: "Thunderstorm with heavy hail",
}


@dataclass(frozen=True)
class DailyForecast:
    day: date
    condition: str
    low_c: float | None
    high_c: float | None
    precipitation_chance: float | None


@dataclass(frozen=True)
class Forecast:
    valid_at: datetime
    timezone: str
    condition: str
    temperature_c: float | None
    wind_kmh: float | None
    days: tuple[DailyForecast, ...]


def _number(value):
    if value is None:
        return None
    if type(value) not in (float, int) or not isfinite(value):
        raise ValueError("Invalid forecast value")
    return value


def _condition(code):
    return CONDITIONS.get(_number(code), "Condition unavailable")


def request_weather(params: dict):
    """Read a bounded-time Open-Meteo response and translate service failures."""
    try:
        response = requests.get(
            FORECAST_URL,
            params=params,
            headers={"User-Agent": "SmartDeliveryRouteOptimizer/1.2"}, timeout=(4, 10),
        )
        if response.status_code == 429:
            raise ValidationError("The weather service has reached its request limit. Try again later.")
        response.raise_for_status()
        return response.json()
    except requests.exceptions.JSONDecodeError as exc:
        raise ValidationError("The weather service returned an unreadable response.") from exc
    except requests.RequestException as exc:
        raise ValidationError("Weather is unavailable. Check your connection and try again.") from exc


def fetch_forecast(location: Location) -> Forecast:
    """Request the current model estimate and three daily forecasts, starting today locally."""
    data = request_weather({"latitude": location.latitude, "longitude": location.longitude,
                            "timezone": "auto", "forecast_days": DAYS, "temperature_unit": "celsius",
                            "wind_speed_unit": "kmh", "current": "temperature_2m,weather_code,wind_speed_10m",
                            "daily": ",".join(DAILY)})
    try:
        current, daily, zone = data["current"], data["daily"], data["timezone"]
        if not isinstance(zone, str) or not zone.strip():
            raise ValueError("Missing forecast timezone")
        columns = [daily[key] for key in ("time", *DAILY)]
        if any(not isinstance(values, list) or len(values) != DAYS for values in columns):
            raise ValueError("Incomplete daily forecast")
        days = tuple(DailyForecast(date.fromisoformat(day), _condition(code), _number(low),
                                   _number(high), _number(chance))
                     for day, code, low, high, chance in zip(*columns))
        return Forecast(datetime.fromisoformat(current["time"]), zone, _condition(current["weather_code"]),
                        _number(current["temperature_2m"]), _number(current["wind_speed_10m"]), days)
    except (KeyError, ValueError, TypeError, OverflowError) as exc:
        raise ValidationError("The weather service returned an incomplete forecast. Try again later.") from exc
