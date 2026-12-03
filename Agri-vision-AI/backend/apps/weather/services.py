import math
import random
from collections import defaultdict
from datetime import date, timedelta

import requests
from django.conf import settings
from django.utils import timezone

from apps.weather.models import WeatherSnapshot


def _sample_weather(farm):
    today = timezone.localdate()
    seed = f"{farm.id}-{today.isoformat()}-{farm.location_name}"
    rng = random.Random(seed)
    latitude = float(farm.latitude or 20.0)
    seasonal = math.sin(2 * math.pi * (today.timetuple().tm_yday - 100) / 365)
    temperature = 23 + 6 * seasonal - abs(latitude - 20) * 0.05 + rng.uniform(-2.5, 2.5)
    humidity = min(max(58 - 8 * seasonal + rng.uniform(-12, 12), 20), 98)
    rainfall = rng.choices([0, 0, 0, 1.5, 4, 9, 18], weights=[32, 20, 15, 13, 10, 7, 3])[0]
    wind = round(rng.uniform(0.8, 7.5), 2)
    if rainfall >= 9:
        condition = "Rain"
    elif rainfall > 0:
        condition = "Light rain"
    elif humidity > 80:
        condition = "Cloudy"
    else:
        condition = "Partly cloudy"
    forecast = []
    for offset in range(1, 8):
        day = today + timedelta(days=offset)
        day_rng = random.Random(f"{seed}-{day.isoformat()}")
        day_rain = day_rng.choices([0, 0, 0, 2, 6, 14], weights=[36, 22, 16, 12, 9, 5])[0]
        base = temperature + day_rng.uniform(-3, 3)
        forecast.append(
            {
                "date": day.isoformat(),
                "temperature_min_c": round(base - day_rng.uniform(3, 6), 1),
                "temperature_max_c": round(base + day_rng.uniform(2, 6), 1),
                "humidity_percent": round(min(max(humidity + day_rng.uniform(-10, 10), 20), 99), 1),
                "rainfall_mm": round(day_rain, 1),
                "condition": "Rain" if day_rain >= 6 else ("Light rain" if day_rain else "Partly cloudy"),
                "is_sample_data": True,
            }
        )
    return {
        "source": "deterministic sample data",
        "is_sample_data": True,
        "temperature_c": round(temperature, 1),
        "humidity_percent": round(humidity, 1),
        "rainfall_mm": round(rainfall, 1),
        "wind_speed_ms": wind,
        "condition": condition,
        "forecast": forecast,
    }


def _real_weather(farm):
    if not farm.latitude or not farm.longitude:
        raise ValueError("The farm must have latitude and longitude for live weather.")
    params = {
        "lat": float(farm.latitude),
        "lon": float(farm.longitude),
        "appid": settings.WEATHER_API_KEY,
        "units": "metric",
    }
    current_response = requests.get(f"{settings.WEATHER_API_BASE_URL}/weather", params=params, timeout=12)
    current_response.raise_for_status()
    current = current_response.json()
    forecast_response = requests.get(f"{settings.WEATHER_API_BASE_URL}/forecast", params=params, timeout=12)
    forecast_response.raise_for_status()
    forecast_data = forecast_response.json()
    daily = defaultdict(list)
    for item in forecast_data.get("list", []):
        daily[item["dt_txt"][:10]].append(item)
    forecast = []
    for day, items in sorted(daily.items())[:7]:
        temperatures = [entry["main"]["temp"] for entry in items]
        rainfall = sum(entry.get("rain", {}).get("3h", 0) for entry in items)
        noon = min(items, key=lambda entry: abs(int(entry["dt_txt"][11:13]) - 12))
        forecast.append(
            {
                "date": day,
                "temperature_min_c": round(min(temperatures), 1),
                "temperature_max_c": round(max(temperatures), 1),
                "humidity_percent": round(sum(entry["main"]["humidity"] for entry in items) / len(items), 1),
                "rainfall_mm": round(rainfall, 1),
                "condition": noon["weather"][0]["description"].title(),
                "is_sample_data": False,
            }
        )
    return {
        "source": "OpenWeatherMap",
        "is_sample_data": False,
        "temperature_c": round(current["main"]["temp"], 1),
        "humidity_percent": round(current["main"]["humidity"], 1),
        "rainfall_mm": round(current.get("rain", {}).get("1h", 0), 1),
        "wind_speed_ms": round(current.get("wind", {}).get("speed", 0), 2),
        "condition": current["weather"][0]["description"].title(),
        "forecast": forecast,
    }


def _alerts_and_insights(payload):
    alerts = []
    insights = []
    if payload["rainfall_mm"] >= 20:
        alerts.append({"type": "HEAVY_RAIN", "severity": "high", "message": "Heavy rainfall may cause runoff and waterlogging."})
    if payload["temperature_c"] >= 38:
        alerts.append({"type": "HEAT", "severity": "high", "message": "Heat stress risk. Irrigate early or late and avoid midday field work."})
    if payload["humidity_percent"] >= 85 and payload["rainfall_mm"] > 0:
        alerts.append({"type": "FUNGAL_RISK", "severity": "moderate", "message": "Warm, humid conditions may increase fungal disease pressure."})
    next_rain = sum(item["rainfall_mm"] for item in payload["forecast"][:3])
    if next_rain >= 15:
        insights.append("Rain is likely within three days; postpone fertilizer top-dressing and avoid unnecessary irrigation.")
    elif next_rain < 3 and payload["temperature_c"] > 30:
        insights.append("Short-term rainfall is low and temperatures are high; check soil moisture before irrigation.")
    if payload["humidity_percent"] > 80:
        insights.append("Scout lower leaves for early disease symptoms after humid nights.")
    if not insights:
        insights.append("Conditions are broadly normal. Continue routine scouting and soil-moisture checks.")
    if payload["is_sample_data"]:
        insights.append("Weather values are simulated sample data, not live observations.")
    return alerts, insights


def fetch_weather(user, farm):
    if settings.WEATHER_SAMPLE_MODE or not settings.WEATHER_API_KEY:
        payload = _sample_weather(farm)
    else:
        try:
            payload = _real_weather(farm)
        except Exception:
            payload = _sample_weather(farm)
            payload["source"] = "sample fallback after live weather request failed"
    alerts, insights = _alerts_and_insights(payload)
    snapshot = WeatherSnapshot.objects.create(
        user=user,
        farm=farm,
        source=payload["source"],
        is_sample_data=payload["is_sample_data"],
        temperature_c=payload["temperature_c"],
        humidity_percent=payload["humidity_percent"],
        rainfall_mm=payload["rainfall_mm"],
        wind_speed_ms=payload["wind_speed_ms"],
        condition=payload["condition"],
        forecast=payload["forecast"],
        alerts=alerts,
        insights=insights,
        fetched_at=timezone.now(),
    )
    return snapshot
