import html
import json
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime

HEADERS = {"User-Agent": "JARVIS-Assistant/1.0"}

TOPIC_MAP = {
    "tech": "TECHNOLOGY",
    "technology": "TECHNOLOGY",
    "sports": "SPORTS",
    "cricket": "SPORTS",
    "business": "BUSINESS",
    "science": "SCIENCE",
    "world": "WORLD",
    "entertainment": "ENTERTAINMENT",
    "health": "HEALTH",
    "india": "NATION",
    "nation": "NATION",
}

_WEATHER_CACHE: dict[str, tuple[float, str]] = {}
_WEATHER_CACHE_TTL = 600  # 10 minutes


def get_weather(city: str = "") -> str:
    """Fetches current weather for a city (or auto-detects by IP if blank) via wttr.in."""
    cache_key = city.strip().lower()
    cached = _WEATHER_CACHE.get(cache_key)
    if cached and (time.monotonic() - cached[0]) < _WEATHER_CACHE_TTL:
        return cached[1]

    location = urllib.parse.quote(city.strip()) if city.strip() else ""
    url = f"https://wttr.in/{location}?format=j1"

    try:
        req = urllib.request.Request(url, headers=HEADERS)
        with urllib.request.urlopen(req, timeout=8) as resp:
            data = json.loads(resp.read().decode("utf-8"))

        current = data["current_condition"][0]
        area = data.get("nearest_area", [{}])[0]
        area_name = (
            city.strip().title()
            if city.strip()
            else area.get("areaName", [{}])[0].get("value", "your location")
        )

        temp_c = current["temp_C"]
        feels_c = current["FeelsLikeC"]
        humidity = current["humidity"]
        desc = current["weatherDesc"][0]["value"]

        result = (
            f"Weather in {area_name}: {temp_c}°C (feels like {feels_c}°C), "
            f"{desc}, with {humidity}% humidity."
        )
        _WEATHER_CACHE[cache_key] = (time.monotonic(), result)
        return result
    except Exception:
        return "I couldn't fetch the weather right now. Please try again in a moment."


def get_news(topic: str = "", count: int = 5) -> str:
    """Fetches top news headlines from Google News RSS (India English feed)."""
    cleaned_topic = topic.strip().lower()
    count = max(1, min(count, 8))

    if cleaned_topic in TOPIC_MAP:
        section = TOPIC_MAP[cleaned_topic]
        url = (
            f"https://news.google.com/rss/headlines/section/topic/{section}"
            "?hl=en-IN&gl=IN&ceid=IN:en"
        )
        label = f"top {cleaned_topic} news"
    elif cleaned_topic:
        query = urllib.parse.quote(cleaned_topic)
        url = f"https://news.google.com/rss/search?q={query}&hl=en-IN&gl=IN&ceid=IN:en"
        label = f"latest news on {cleaned_topic}"
    else:
        url = "https://news.google.com/rss?hl=en-IN&gl=IN&ceid=IN:en"
        label = "top headlines"

    try:
        req = urllib.request.Request(url, headers=HEADERS)
        with urllib.request.urlopen(req, timeout=8) as resp:
            xml_data = resp.read()

        root = ET.fromstring(xml_data)
        items = root.findall(".//item")[:count]
        if not items:
            return f"No headlines found for {label}."

        headlines = []
        for idx, item in enumerate(items, start=1):
            title = html.unescape((item.findtext("title") or "").strip())
            # Remove trailing " - Publisher Name" for cleaner voice output
            if " - " in title:
                title = title.rsplit(" - ", 1)[0].strip()
            headlines.append(f"{idx}. {title}")

        return f"Here are the {label}: " + " | ".join(headlines)
    except Exception:
        return "I couldn't fetch the news right now. Please check your internet connection."


def get_daily_briefing(city: str = "") -> str:
    """Combines current time, weather, and top 3 headlines into one voice briefing."""
    now = datetime.now().strftime("%I:%M %p, %A, %B %d").lstrip("0")
    weather = get_weather(city)
    news = get_news(count=3)
    return f"Good day. It is {now}. {weather} {news}"