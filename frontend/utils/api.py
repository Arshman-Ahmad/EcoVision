import requests

BASE_URL = "http://localhost:5000"
TIMEOUT  = 120  # seconds — inference can be slow on first load


def _get(path: str, params: dict = None):
    """GET request with friendly error handling."""
    try:
        r = requests.get(f"{BASE_URL}{path}", params=params, timeout=TIMEOUT)
        r.raise_for_status()
        return r.json(), None
    except requests.exceptions.ConnectionError:
        return None, "Cannot reach the Flask backend. Please start it with: `cd backend && python app.py`"
    except requests.exceptions.Timeout:
        return None, "Request timed out. The backend may be overloaded."
    except requests.exceptions.HTTPError as e:
        return None, f"Server error {e.response.status_code}: {e.response.text}"
    except Exception as e:
        return None, f"Unexpected error: {e}"


def _post_image(path: str, image_file):
    """POST an image file (file-like object) to the given endpoint."""
    try:
        files = {"image": (image_file.name, image_file, "image/jpeg")}
        r = requests.post(f"{BASE_URL}{path}", files=files, timeout=TIMEOUT)
        try:
            data = r.json()
        except ValueError:
            r.raise_for_status()
            return None, f"Unexpected response from server (status {r.status_code})"
        # Surface the backend's own error message for 4xx/5xx responses
        if not data.get("success", True):
            return None, data.get("error", "An unknown error occurred.")
        return data, None
    except requests.exceptions.ConnectionError:
        return None, "Cannot reach the Flask backend. Please start it with: `cd backend && python app.py`"
    except requests.exceptions.Timeout:
        return None, "Request timed out. The model may still be loading — please try again."
    except requests.exceptions.HTTPError as e:
        return None, f"Server error {e.response.status_code}: {e.response.text}"
    except Exception as e:
        return None, f"Unexpected error: {e}"


# ── Public API ────────────────────────────────────────────────────────────────

def health_check():
    """Returns (True, None) if backend is up, (False, error_msg) otherwise."""
    data, err = _get("/api/health")
    if err:
        return False, err
    return data.get("status") == "ok", None


def scan_single(image_file):
    """
    POST image to /api/scan/single.
    Returns (result_dict, None) or (None, error_msg).
    """
    return _post_image("/api/scan/single", image_file)


def scan_dustbin(image_file):
    """
    POST image to /api/scan/dustbin.
    Returns (result_dict, None) or (None, error_msg).
    """
    return _post_image("/api/scan/dustbin", image_file)


def get_history(page: int = 1, per_page: int = 20, mode: str = "all"):
    """
    GET /api/history — paginated scans.
    Returns ({"scans": [...], "pagination": {...}}, None) or (None, error_msg).
    """
    return _get("/api/history", params={"page": page, "per_page": per_page, "mode": mode})


def get_stats():
    """
    GET /api/stats — aggregate counts and waste distribution.
    Returns (dict, None) or (None, error_msg).
    """
    return _get("/api/stats")
