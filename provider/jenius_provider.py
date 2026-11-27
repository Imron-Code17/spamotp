"""Provider Jenius - kirim OTP via GraphQL API BTPN."""
from __future__ import annotations

import json
import uuid
import warnings
from typing import Any

warnings.filterwarnings(
    "ignore",
    message="Unable to find acceptable character detection dependency",
)

from requests.sessions import Session

BASE = "https://api.btpn.com"
SEND_PATH = "/jenius"

_REGISTER_PHONE_QUERY = (
    "mutation registerPhone($phone: String!,$language: Language!) {\n"
    "  registerPhone(input: {phone: $phone,language: $language}) {\n"
    "    authId\n"
    "    tokenId\n"
    "    __typename\n"
    "  }\n"
    "}\n"
)

_HEADERS: dict[str, str] = {
    "accept": "*/*",
    "btpn-apikey": "f73eb34d-5bf3-42c5-b76e-271448c2e87d",
    "version": "2.36.1-7565",
    "accept-language": "id",
    "Content-Type": "application/json",
    "Host": "api.btpn.com",
    "Connection": "Keep-Alive",
    "Accept-Encoding": "gzip",
    "Cookie": "c6bc80518877dd97cd71fa6f90ea6a0a=24058b87eb5dac1ac1744de9babd1607",
    "User-Agent": "okhttp/3.12.1",
}


def _normalize_phone(mobile: str) -> str:
    phone = mobile.strip()
    if phone.startswith("+62"):
        return phone
    if phone.startswith("62"):
        return "+" + phone
    if phone.startswith("0"):
        return "+62" + phone[1:]
    return "+62" + phone


class _JeniusAuth:

    def __init__(self, session: Session | None = None) -> None:
        self.s = session or Session()
        self.s.headers.update(_HEADERS)

    def send_otp(self, mobile: str, language: str = "id") -> dict[str, Any]:
        payload = {
            "query": _REGISTER_PHONE_QUERY,
            "variables": {
                "phone": _normalize_phone(mobile),
                "language": language,
            },
            "operationName": "registerPhone",
        }
        res = self.s.post(
            BASE + SEND_PATH,
            data=json.dumps(payload),
            headers={"x-request-id": str(uuid.uuid4())},
            timeout=30,
        )
        try:
            body: dict[str, Any] = res.json()
        except ValueError as exc:
            raise RuntimeError(f"respons tidak valid: {res.text}") from exc
        return body


def send_otp(mobile: str) -> bool:
    """Kirim OTP ke *mobile* via Jenius. Kembalikan True jika berhasil."""
    auth = _JeniusAuth()
    res = auth.send_otp(mobile)

    if res.get("errors"):
        return False

    data = res.get("data") or {}
    register = data.get("registerPhone") or {}
    return bool(register.get("authId") and register.get("tokenId"))