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
    61: "Slight rain",
    63: "Moderate rain",
    65: "Heavy rain",
    71: "Slight snowfall",
    73: "Moderate snowfall",
    75: "Heavy snowfall",
    80: "Slight rain showers",
    81: "Moderate rain showers",
    82: "Violent rain showers",
    95: "Thunderstorm",
}


def get_weather(city: str = "") -> str:
    """Get current weather for a specific city, or auto-detect current location if empty."""
    target_city = (city or "").strip(" ?.!,'\"")

    try:
        # 1. If no city was provided, detect approximate city from IP
        if not target_city:
            ip_res = requests.get("https://ipapi.co/json/", timeout=5)
            if ip_res.ok:
                target_city = ip_res.json().get("city", "Hyderabad")
            else:
                target_city = "Hyderabad"

        # 2. Convert city name -> latitude & longitude via Open-Meteo Geocoding
        geo_res = requests.get(
            "https://geocoding-api.open-meteo.com/v1/search",
            params={"name": target_city, "count": 1, "language": "en", "format": "json"},
            timeout=6,
        )
        geo_data = geo_res.json()
        results = geo_data.get("results")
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
        current = wx_res.json().get("current", {})
        temp = current.get("temperature_2m", "N/A")
        humidity = current.get("relative_humidity_2m", "N/A")
        wind = current.get("wind_speed_10m", "N/A")
        condition = WEATHER_CODES.get(current.get("weather_code"), "Clear")

        location_label = f"{resolved_name}, {country}".strip(", ")
        return (
            f"Weather in {location_label}: {condition}, {temp}°C "
            f"(Humidity: {humidity}%, Wind: {wind} km/h)."
        )
    except requests.RequestException:
        return "Unable to fetch weather right now. Please check your internet connection."