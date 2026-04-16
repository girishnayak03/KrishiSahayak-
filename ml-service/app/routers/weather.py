"""
KrishiSahayak - Weather Router
Fetches current weather data using Open-Meteo API (free, no key needed).
"""

import logging
import httpx
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional

router = APIRouter()
logger = logging.getLogger(__name__)

# Maharashtra district coordinates (lat, lon)
DISTRICT_COORDS = {
    "Ahmednagar": (19.09, 74.74), "Akola": (20.71, 77.00), "Amravati": (20.93, 77.78),
    "Aurangabad": (19.88, 75.34), "Beed": (18.99, 75.76), "Bhandara": (21.17, 79.65),
    "Buldhana": (20.53, 76.18), "Chandrapur": (19.97, 79.30), "Dhule": (20.90, 74.78),
    "Gadchiroli": (20.11, 80.00), "Gondia": (21.46, 80.20), "Hingoli": (19.72, 77.15),
    "Jalgaon": (21.01, 75.57), "Jalna": (19.84, 75.88), "Kolhapur": (16.70, 74.24),
    "Latur": (18.40, 76.57), "Mumbai": (19.08, 72.88), "Nagpur": (21.15, 79.09),
    "Nanded": (19.16, 77.30), "Nandurbar": (21.37, 74.24), "Nashik": (20.00, 73.78),
    "Osmanabad": (18.19, 76.04), "Palghar": (19.69, 72.77), "Parbhani": (19.27, 76.78),
    "Pune": (18.52, 73.86), "Raigad": (18.52, 73.18), "Ratnagiri": (16.99, 73.30),
    "Sangli": (16.85, 74.56), "Satara": (17.68, 74.00), "Sindhudurg": (16.35, 73.66),
    "Solapur": (17.66, 75.91), "Thane": (19.22, 72.98), "Wardha": (20.74, 78.60),
    "Washim": (20.10, 77.13), "Yavatmal": (20.39, 78.12),
}


class WeatherResponse(BaseModel):
    success: bool
    district: str
    temperature: float
    humidity: float
    rainfall: float
    wind_speed: Optional[float] = None
    weather_description: str
    feels_like: Optional[float] = None


class CoordsWeatherRequest(BaseModel):
    latitude: float
    longitude: float


@router.get("/weather/{district}", response_model=WeatherResponse)
async def get_weather_by_district(district: str):
    """Get current weather for a Maharashtra district using Open-Meteo API."""
    district_title = district.strip().title()
    coords = DISTRICT_COORDS.get(district_title)
    if not coords:
        raise HTTPException(status_code=404, detail=f"District '{district}' not found.")

    lat, lon = coords
    return await _fetch_weather(lat, lon, district_title)


@router.post("/weather/coords", response_model=WeatherResponse)
async def get_weather_by_coords(request: CoordsWeatherRequest):
    """Get current weather by GPS coordinates using Open-Meteo API."""
    # Find nearest district
    nearest = _find_nearest_district(request.latitude, request.longitude)
    return await _fetch_weather(request.latitude, request.longitude, nearest)


def _find_nearest_district(lat: float, lon: float) -> str:
    """Find the nearest Maharashtra district to given coordinates."""
    min_dist = float("inf")
    nearest = "Pune"
    for name, (dlat, dlon) in DISTRICT_COORDS.items():
        d = (lat - dlat) ** 2 + (lon - dlon) ** 2
        if d < min_dist:
            min_dist = d
            nearest = name
    return nearest


async def _fetch_weather(lat: float, lon: float, district: str) -> WeatherResponse:
    """Fetch weather from Open-Meteo free API."""
    url = (
        f"https://api.open-meteo.com/v1/forecast"
        f"?latitude={lat}&longitude={lon}"
        f"&current=temperature_2m,relative_humidity_2m,apparent_temperature,rain,wind_speed_10m,weather_code"
        f"&daily=rain_sum&timezone=Asia/Kolkata&forecast_days=1"
    )

    try:
        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.get(url)
            resp.raise_for_status()
            data = resp.json()

        current = data.get("current", {})
        daily = data.get("daily", {})

        temperature = current.get("temperature_2m", 25.0)
        humidity = current.get("relative_humidity_2m", 60.0)
        rain_today = daily.get("rain_sum", [0])[0] if daily.get("rain_sum") else 0
        # Estimate annual rainfall from current: multiply daily by ~120 rain days
        annual_rainfall_est = max(rain_today * 120, 500)
        wind_speed = current.get("wind_speed_10m", 0)
        feels_like = current.get("apparent_temperature", temperature)
        weather_code = current.get("weather_code", 0)
        description = _weather_code_to_text(weather_code)

        return WeatherResponse(
            success=True,
            district=district,
            temperature=round(temperature, 1),
            humidity=round(humidity, 1),
            rainfall=round(annual_rainfall_est, 1),
            wind_speed=round(wind_speed, 1),
            weather_description=description,
            feels_like=round(feels_like, 1),
        )

    except httpx.HTTPError as e:
        logger.error(f"Weather API error: {e}")
        raise HTTPException(status_code=502, detail="Weather service unavailable.")
    except Exception as e:
        logger.error(f"Weather processing error: {e}")
        raise HTTPException(status_code=500, detail="Failed to process weather data.")


def _weather_code_to_text(code: int) -> str:
    """Convert WMO weather code to human-readable text."""
    codes = {
        0: "Clear sky", 1: "Mainly clear", 2: "Partly cloudy", 3: "Overcast",
        45: "Foggy", 48: "Depositing rime fog",
        51: "Light drizzle", 53: "Moderate drizzle", 55: "Dense drizzle",
        61: "Slight rain", 63: "Moderate rain", 65: "Heavy rain",
        71: "Slight snowfall", 73: "Moderate snowfall", 75: "Heavy snowfall",
        80: "Slight rain showers", 81: "Moderate rain showers", 82: "Violent rain showers",
        95: "Thunderstorm", 96: "Thunderstorm with slight hail", 99: "Thunderstorm with heavy hail",
    }
    return codes.get(code, "Unknown")
