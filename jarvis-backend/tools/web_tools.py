import webbrowser
import urllib.parse


def open_website(url: str) -> str:
    """Opens a website URL in the default browser.

    Args:
        url: Full URL to open, e.g. 'https://youtube.com'.
    """
    if not url.startswith(("http://", "https://")):
        url = "https://" + url
    webbrowser.open(url)
    return f"Opened {url}"

def search_google(query: str) -> str:
    """Searches Google in the default browser for the given query.

    Args:
        query: Search terms to look up.
    """
    webbrowser.open(f"https://www.google.com/search?q={query.replace(' ', '+')}")
    return f"Searched Google for {query}"

def play_on_youtube(query: str) -> str:
    """Searches YouTube and automatically plays the top matching song or video.

    Args:
        song_name: The name of the song, artist, or video to play.
    """
    try:
        import pywhatkit
        pywhatkit.playonyt(query)
        return f"Playing {query} on YouTube."
    except Exception:
        return "Unable to reach YouTube right now. Please check your internet connection."

def search_spotify(song_name: str) -> str:
    """Opens Spotify Web Player and searches for the given song or artist.

    Args:
        song_name: The name of the song or artist to search on Spotify.
    """
    query = urllib.parse.quote(song_name)
    webbrowser.open(f"https://open.spotify.com/search/{query}")
    return f"Opened Spotify search for {song_name}"
def play_on_spotify(song_name: str) -> str:
    """Searches YouTube and automatically plays the top matching song or video.

    Args:
        song_name: The name of the song, artist, or video to play.
    """
    pywhatkit.playonyt(song_name)
    return f"Playing {song_name} on YouTube"