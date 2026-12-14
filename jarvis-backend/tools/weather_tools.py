import time
import requests

WEATHER_CODES = {
    0: "Clear sky",
    1: "Mainly clear",
    2: "Partly cloudy",
    3: "Overcast",
    45: "Foggy",
    48: "Depositing rime fog",
    51: "Light drizzle",
    53: "Moderate drizzle",
    55: "Dense drizzle",
    56: "Light freezing drizzle",
    57: "Dense freezing drizzle",
    61: "Slight rain",
    63: "Moderate rain",
    65: "Heavy rain",
    66: "Light freezing rain",
    67: "Heavy freezing rain",
    71: "Slight snowfall",
    73: "Moderate snowfall",
    75: "Heavy snowfall",
    77: "Snow grains",
    80: "Slight rain showers",
    81: "Moderate rain showers",
    82: "Violent rain showers",
    85: "Slight snow showers",
    86: "Heavy snow showers",
    95: "Thunderstorm",
    96: "Thunderstorm with slight hail",
    99: "Thunderstorm with heavy hail",
}

_WEATHER_CACHE: dict[str, tuple[float, str]] = {}
_CACHE_TTL_SECONDS = 600  # 10 minutes


def get_weather(city: str = "") -> str:
    """Get current weather for a specific city, or auto-detect current location if empty."""
    target_city = (city or "").strip(" ?.!,'\"")
    cache_key = target_city.lower()

    cached = _WEATHER_CACHE.get(cache_key)
    if cached and (time.monotonic() - cached[0]) < _CACHE_TTL_SECONDS:
        return cached[1]

    try:
        # 1. If no city was provided, detect approximate city from IP
        if not target_city:
            try:
                ip_res = requests.get("https://ipapi.co/json/", timeout=5)
                if ip_res.ok:
                    target_city = ip_res.json().get("city") or "Hyderabad"
                else:
                    target_city = "Hyderabad"
            except (requests.RequestException, ValueError):
                target_city = "Hyderabad"

        # 2. Convert city name -> latitude & longitude via Open-Meteo Geocoding
        geo_res = requests.get(
            "https://geocoding-api.open-meteo.com/v1/search",
            params={"name": target_city, "count": 1, "language": "en", "format": "json"},
            timeout=6,
        )
        geo_res.raise_for_status()
        results = geo_res.json().get("results")
        if not results:
            return f"I couldn't find weather data for '{target_city}'. Try checking the city spelling."

        place = results[0]
        lat = place["latitude"]
        lon = place["longitude"]
        resolved_name = place.get("name", target_city)
        country = place.get("country", "")

        # 3. Fetch live weather conditions for those coordinates
        wx_res = requests.get(
            "https://api.open-meteo.com/v1/forecast",
            params={
                "latitude": lat,
                "longitude": lon,
                "current": "temperature_2m,relative_humidity_2m,weather_code,wind_speed_10m",
            },
            timeout=6,
        )
        wx_res.raise_for_status()
        current = wx_res.json().get("current", {})
        temp = current.get("temperature_2m", "N/A")
        humidity = current.get("relative_humidity_2m", "N/A")
        wind = current.get("wind_speed_10m", "N/A")
        condition = WEATHER_CODES.get(current.get("weather_code"), "Clear")

        location_label = f"{resolved_name}, {country}".strip(", ")
        reply = (
            f"Weather in {location_label}: {condition}, {temp}°C "
            f"(Humidity: {humidity}%, Wind: {wind} km/h)."
        )
        _WEATHER_CACHE[cache_key] = (time.monotonic(), reply)
        return reply

    except (requests.RequestException, ValueError):
        return "Unable to fetch weather right now. Please check your internet connection."