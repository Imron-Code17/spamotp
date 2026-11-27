"""Provider 99.co – kirim OTP via API messaging 99.co."""
from __future__ import annotations

import warnings
from typing import Any

warnings.filterwarnings(
    "ignore",
    message="Unable to find acceptable character detection dependency",
)

from requests.sessions import Session

BASE = "https://www.99.co"
SEND_PATH = "/id/api/biz/messaging/otp-events"

_TOKEN_STATIC = (
    "eyJhbGciOiJFUzI1NiIsInR5cCIgOiAiSldUIiwia2lkIiA6ICJybzJ6ZThOYkFNUW1QTlVVZFcwTjItNnE5bWNleHJHcHdFNS0xd3hQQWJzIn0."
    "eyJleHAiOjE3ODEwOTA1MTQsImlhdCI6MTc4MTA4NjkxNCwianRpIjoiMWJmMjAxNDQtM2EyOS00MzJkLWIyYmItNGYxOTlmMTIzMGM4IiwiaXNzIjoiaHR0cHM6Ly9rZXljbG9hay1pZC45OS5jby9yZWFsbXMvOTlpZC1wcm9kIiwic3ViIjoiOTQ1MmE5MjgtNjkzZS00OWIxLWEzOTUtNGMwMThlNmQ3MTg0IiwidHlwIjoiQmVhcmVyIiwiYXpwIjoiZnJvbnRlbmQtYXBwIiwic2Vzc2lvbl9zdGF0ZSI6ImFlYTNhMDEzLTJmMDktNDU0Ni05M2Q5LWM1MmVkYWRiMGM0NSIsImFjciI6IjEiLCJyZWFsbV9hY2Nlc3MiOnsicm9sZXMiOlsic2VsbGVyIiwidW1hX2F1dGhvcml6YXRpb24iLCJkZWZhdWx0LXJvbGVzLTk5aWQtcHJvZCIsImJ1eWVyIl19LCJzY29wZSI6InByb2ZpbGUtbWluaW1pemUgY29yZS11dWlkIGVtYWlsIiwic2lkIjoiYWVhM2EwMTMtMmYwOS00NTQ2LTkzZDktYzUyZWRhZGIwYzQ1IiwiY29yZV91dWlkIjoiMmI4OTg0MzQtMjE3MC00MGRmLTgwNmYtN2I4ZWNjOGUwZjQ4IiwiZW1haWxfdmVyaWZpZWQiOmZhbHNlLCJjb3JlX2NvbnN1bWVyX3V1aWQiOiIxOGU5ODcyMy0wOWY5LTRlMzEtYjQzYS1jOGVlMjAwZWVmNWIiLCJwcmVmZXJyZWRfdXNlcm5hbWUiOiJoc2hoc2pzajEyMiIsImNvcmVfY3VzdG9tZXJfdXVpZCI6ImQ5MTI3NDBkLWNhYzYtNDYyYS04YmE1LTMzYWE1MDc2MDdjMiIsImVtYWlsIjoidHN0dHR0dHRndHR0QGdtYWlsLmNvbSJ9."
    "CcZpFr2eggmtVoWpUPuWTYg2LQ-qxH0GV4yx9q1_ZnB4pt13JIbTclvEytnqdLl9w9d8BKzCeGIiEnf0oQZpbw"
)

_USER_AGENT = (
    "Mozilla/5.0 (Linux; Android 10; SM-G965F) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/148.0.0.0 Mobile Safari/537.36"
)

_TYPE_ID = 2
_BRAND = "99id"

_HEADERS: dict[str, str] = {
    "Host": "www.99.co",
    "Accept": "application/json, text/plain, */*",
    "Origin": "https://www.99.co",
    "Referer": "https://www.99.co/id?utm_source=chatgpt.com",
    "User-Agent": _USER_AGENT,
    "sec-ch-ua": '"Chromium";v="148", "Google Chrome";v="148", "Not/A)Brand";v="99"',
    "sec-ch-ua-platform": '"Android"',
    "sec-ch-ua-mobile": "?1",
}


def _to_phone_plus(mobile: str) -> str:
    phone = mobile.strip()
    if phone.startswith("+"):
        return phone
    if phone.startswith("62"):
        return "+" + phone
    if phone.startswith("0"):
        return "+62" + phone[1:]
    return "+62" + phone


class _NinetyNineCoAuth:

    def __init__(self, session: Session | None = None) -> None:
        self.s = session or Session()
        self.s.headers.update(
            {
                "User-Agent": _USER_AGENT,
                "Accept-Language": "id,en-US;q=0.9",
                "Origin": "https://www.99.co",
                "Referer": "https://www.99.co/id?utm_source=chatgpt.com",
            }
        )

    def _resolve_token(self) -> str:
        try:
            self.s.get(f"{BASE}/id?utm_source=chatgpt.com", timeout=10)
        except Exception:
            return _TOKEN_STATIC
        return self.s.cookies.get("_99-acs-token") or _TOKEN_STATIC

    def send_otp(self, mobile: str) -> dict[str, Any]:
        token = self._resolve_token()
        payload = {
            "brand": _BRAND,
            "destination_address": _to_phone_plus(mobile),
            "type_id": _TYPE_ID,
        }
        headers = dict(_HEADERS)
        headers["Authorization"] = f"Bearer {token}"
        headers["Content-Type"] = "application/json"

        res = self.s.post(
            BASE + SEND_PATH,
            headers=headers,
            json=payload,
            timeout=15,
        )
        try:
            body: dict[str, Any] = res.json()
        except ValueError as exc:
            raise RuntimeError(f"respons tidak valid: {res.text}") from exc
        return body


def send_otp(mobile: str) -> bool:
    """Kirim OTP ke *mobile* via 99.co. Kembalikan True jika berhasil."""
    auth = _NinetyNineCoAuth()
    res = auth.send_otp(mobile)

    if res.get("errors"):
        return False

    data = res.get("data") or {}
    if isinstance(data, dict):
        return bool(data.get("id") or data.get("status") == "success")
    return res.get("success") is True or res.get("code") == 200