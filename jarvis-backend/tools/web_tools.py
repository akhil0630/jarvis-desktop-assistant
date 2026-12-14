import urllib.parse
import webbrowser


def open_website(url: str) -> str:
    """Opens a website URL in the default browser.

    Args:
        url: Full URL or domain to open, e.g. 'https://youtube.com'.
    """
    cleaned = url.strip()
    if not cleaned:
        return "Please provide a website URL to open."

    if not cleaned.startswith(("http://", "https://")):
        cleaned = "https://" + cleaned

    webbrowser.open(cleaned)
    return f"Opened {cleaned}."


def search_google(query: str) -> str:
    """Searches Google in the default browser for the given query.

    Args:
        query: Search terms to look up.
    """
    cleaned = query.strip()
    if not cleaned:
        return "Please provide a search query for Google."

    encoded = urllib.parse.quote_plus(cleaned)
    webbrowser.open(f"https://www.google.com/search?q={encoded}")
    return f"Searched Google for {cleaned}."


def play_on_youtube(query: str) -> str:
    """Searches YouTube and automatically plays the top matching song or video.

    Args:
        query: The name of the song, artist, or video to play.
    """
    cleaned = query.strip()
    if not cleaned:
        return "Please tell me what song or video to play on YouTube."

    try:
        import pywhatkit

        pywhatkit.playonyt(cleaned)
        return f"Playing {cleaned} on YouTube."
    except Exception:
        encoded = urllib.parse.quote_plus(cleaned)
        webbrowser.open(f"https://www.youtube.com/results?search_query={encoded}")
        return f"Opened YouTube search results for {cleaned}."


def search_spotify(song_name: str) -> str:
    """Opens Spotify Web Player and searches for the given song or artist.

    Args:
        song_name: The name of the song or artist to search on Spotify.
    """
    cleaned = song_name.strip()
    if not cleaned:
        return "Please tell me what song or artist to search on Spotify."

    encoded = urllib.parse.quote(cleaned)
    webbrowser.open(f"https://open.spotify.com/search/{encoded}")
    return f"Opened Spotify search for {cleaned}."


def play_on_spotify(song_name: str) -> str:
    """Opens Spotify Web Player search for the requested song or artist.

    Args:
        song_name: The name of the song or artist to play on Spotify.
    """
    return search_spotify(song_name)