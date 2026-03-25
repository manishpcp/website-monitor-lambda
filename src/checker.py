import time
import random
import os
import requests
from decimal import Decimal
from datetime import datetime, timezone
from config import REQUEST_TIMEOUT, MAX_RETRIES


def check_website(website: dict) -> dict:
    url           = website["url"]
    name          = website["name"]
    expected_code = website.get("expected_status", 200)
    checked_at    = datetime.now(timezone.utc).isoformat()
    error         = None

    time.sleep(random.uniform(2.0, 8.0))

    for attempt in range(1, MAX_RETRIES + 1):
        try:
            start = time.time()

            # Try HEAD first (lightweight), fall back to GET if not supported
            response = requests.head(
                url,
                timeout=REQUEST_TIMEOUT,
                headers={
                    "User-Agent": "UptimeMonitor/1.0 (health-check; low-frequency)",
                    "Connection": "close",
                },
                allow_redirects=True,
            )

            # If HEAD not allowed, retry with GET but close immediately
            if response.status_code == 405:
                response = requests.get(
                    url,
                    timeout=REQUEST_TIMEOUT,
                    headers={
                        "User-Agent": "UptimeMonitor/1.0 (health-check; low-frequency)",
                        "Connection": "close",
                    },
                    allow_redirects=True,
                    stream=True,   # stream=True so we don't download the body
                )
                response.close()  # immediately close without reading body

            elapsed_ms = round((time.time() - start) * 1000, 2)
            is_up      = (response.status_code == expected_code)

            return {
                "website_url":   url,
                "name":          name,
                "status":        "UP" if is_up else "DOWN",
                "status_code":   response.status_code,
                "response_time": Decimal(str(elapsed_ms)),
                "checked_at":    checked_at,
                "error":         None,
            }

        except requests.exceptions.Timeout:
            error = "Timeout"
        except requests.exceptions.SSLError:
            error = "SSL Error"
        except requests.exceptions.ConnectionError:
            error = "Connection Error"
        except requests.exceptions.RequestException as e:
            error = str(e)[:200]

        if attempt < MAX_RETRIES:
            time.sleep(10)

    return {
        "website_url":   url,
        "name":          name,
        "status":        "DOWN",
        "status_code":   0,
        "response_time": Decimal("0"),
        "checked_at":    checked_at,
        "error":         error,
    }
