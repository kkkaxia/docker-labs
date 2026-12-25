"""Weather form: choose a city, get the temperature from Open-Meteo. No API key, so there is no secret to leak."""

from __future__ import annotations

import json
import os
import urllib.request
from html import escape
from urllib.parse import urlencode

from fastapi import FastAPI
from fastapi.responses import HTMLResponse

WEATHER_URL = os.getenv("WEATHER_URL", "https://api.open-meteo.com/v1/forecast")
TIMEOUT = 5  # seconds

CITIES = {  # name: country, latitude, longitude
    "Warsaw": ("Poland", 52.23, 21.01),
    "Krakow": ("Poland", 50.06, 19.94),
    "Gdansk": ("Poland", 54.35, 18.65),
    "Berlin": ("Germany", 52.52, 13.41),
    "Munich": ("Germany", 48.14, 11.58),
    "Hamburg": ("Germany", 53.55, 9.99),
    "Paris": ("France", 48.86, 2.35),
    "Marseille": ("France", 43.30, 5.37),
    "Lyon": ("France", 45.76, 4.84),
    "New York": ("USA", 40.71, -74.01),
    "Los Angeles": ("USA", 34.05, -118.24),
    "Chicago": ("USA", 41.88, -87.63),
    "Tokyo": ("Japan", 35.68, 139.69),
    "Osaka": ("Japan", 34.69, 135.50),
    "Kyoto": ("Japan", 35.01, 135.77),
}

# WMO weather codes as named in the Open-Meteo documentation: the first code of every group
SKY = {
    0: "clear",
    1: "mainly clear",
    2: "partly cloudy",
    3: "overcast",
    45: "fog",
    51: "drizzle",
    56: "freezing drizzle",
    61: "rain",
    66: "freezing rain",
    71: "snow",
    77: "snow grains",
    80: "rain showers",
    85: "snow showers",
    95: "thunderstorm",
}

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)


def describe(code: int) -> str:
    return SKY[max(first for first in SKY if first <= code)]


def fetch(latitude: float, longitude: float) -> dict:
    query = urlencode({"latitude": latitude, "longitude": longitude, "current": "temperature_2m,weather_code"})
    with urllib.request.urlopen(f"{WEATHER_URL}?{query}", timeout=TIMEOUT) as reply:
        return json.load(reply)["current"]


def page(content: str, status: int = 200) -> HTMLResponse:
    head = "<!DOCTYPE html><html lang='en'><meta charset='utf-8'><title>Weather</title>"
    return HTMLResponse(f"{head}<body>{content}</body></html>", status)


@app.get("/")
def form() -> HTMLResponse:
    countries = dict.fromkeys(country for country, _, _ in CITIES.values())
    groups = "".join(
        f"<optgroup label='{country}'>"
        + "".join(f"<option>{name}</option>" for name, place in CITIES.items() if place[0] == country)
        + "</optgroup>"
        for country in countries
    )
    return page(
        f"<h1>Weather</h1><form action='/weather'><select name='city'>{groups}</select> <button>Show</button></form>"
    )


@app.get("/weather")
def weather(city: str) -> HTMLResponse:
    if city not in CITIES:
        return page(f"<h1>Unknown city: {escape(city)}</h1>", 404)
    country, latitude, longitude = CITIES[city]
    try:
        now = fetch(latitude, longitude)
    except (OSError, ValueError, KeyError):
        return page("<h1>The weather service does not answer</h1>", 502)
    return page(f"<h1>{city}, {country}</h1><p>{now['temperature_2m']} °C, {describe(now['weather_code'])}</p>")
