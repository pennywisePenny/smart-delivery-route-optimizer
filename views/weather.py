"""Weather for a location chosen from the current delivery network."""
from time import monotonic

import streamlit as st

from core.checks import ValidationError
from services.weather_service import fetch_forecast
from views.common import metrics, page, table


def _display(value, unit):
    return "Unavailable" if value is None else f"{value:g}{unit}"


def render(ws):
    """Load forecasts on demand and retain the last successful result per location."""
    page("Weather forecast", "Check conditions and the three-day outlook for a delivery location.")
    locations = ws.network.locations
    if not locations:
        st.info("Add a location or load the sample network to check the weather.")
        return
    selected = st.selectbox("Location", list(locations), format_func=lambda i: locations[i].name,
                            key=f"weather_location_{ws.revision}")
    loc = locations[selected]
    key = ("weather", loc.id, loc.latitude, loc.longitude)
    saved = ws.results.get(key)
    if st.button("Refresh forecast" if saved else "Show forecast", type="primary", key=f"fetch_{key}"):
        try:
            with st.spinner("Fetching the local forecast…"):
                forecast = fetch_forecast(loc)
            ws.results[key] = (monotonic(), forecast)
            st.rerun()
        except ValidationError as exc:
            st.warning(str(exc))
            if saved:
                st.caption("Showing the previously loaded forecast for this location.")
    if saved:
        fetched, forecast = saved
        if monotonic() - fetched >= 1800:
            st.info("This forecast was fetched over 30 minutes ago. Refresh it for an updated outlook.")
        st.subheader("Current conditions")
        st.caption(f"Model estimate for {forecast.valid_at:%d %b %Y, %H:%M} · {forecast.timezone}")
        metrics([("Conditions", forecast.condition), ("Temperature", _display(forecast.temperature_c, " °C")),
                 ("Wind speed", _display(forecast.wind_kmh, " km/h"))])
        st.subheader("Three-day forecast")
        table([{"Local day": d.day.strftime("%a, %d %b"), "Conditions": d.condition,
                "Low": _display(d.low_c, " °C"), "High": _display(d.high_c, " °C"),
                "Peak precipitation chance": _display(d.precipitation_chance, "%")} for d in forecast.days])
    st.caption("Weather data by [Open-Meteo](https://open-meteo.com/). "
               "Loading a forecast sends the selected location’s coordinates.")
