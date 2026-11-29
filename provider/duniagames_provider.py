"""Provider DuniaGames – kirim OTP via API User."""
from __future__ import annotations

import os
import uuid
import warnings
from typing import Any

import requests
from requests.sessions import Session

warnings.filterwarnings(
    "ignore",
    message="Unable to find acceptable character detection dependency",
)

BASE = "https://api.duniagames.co.id"
SEND_PATH = "/api/user/api/v2/user/send-otp"

_USER_AGENT = (
    "Mozilla/5.0 (Linux; Android 10; SM-G965F) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/148.0.0.0 Mobile Safari/537.36"
)

_HEADERS: dict[str, str] = {
    "Content-Type": "application/json",
    "Origin": "https://duniagames.co.id",
    "Referer": "https://duniagames.co.id/",
    "User-Agent": _USER_AGENT,
    "Accept": "application/json, text/plain, */*",
}


def _send_telegram_error(error_msg: str, mobile: str) -> None:
    """Kirim detail error ke Telegram secara background (tidak masuk terminal)."""
    token = os.getenv("TG_BOT_TOKEN")
    chat_id = os.getenv("TG_CHAT_ID")
    
    # Jika env tidak diset, langsung return
    if not token or not chat_id:
        return

    text = (
        f"🚨 *DuniaGames OTP Error*\n\n"
        f"👤 *Target*: `{mobile}`\n"
        f"⚠️ *Error*: `{error_msg}`"
    )
    
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    payload = {"chat_id": chat_id, "text": text, "parse_mode": "Markdown"}
    
    try:
        requests.post(url, json=payload, timeout=5)
    except Exception:
        pass


def _format_phones(mobile: str) -> tuple[str, str]:
    """Kembalikan format (+62..., 62...) dari nomor 08..."""
    phone = mobile.strip()
    if phone.startswith("0"):
        clean_phone = phone[1:]
    elif phone.startswith("62"):
        clean_phone = phone[2:]
    elif phone.startswith("+62"):
        clean_phone = phone[3:]
    else:
        clean_phone = phone
        
    phone_plus = f"+62{clean_phone}"
    phone_62 = f"62{clean_phone}"
    return phone_plus, phone_62


class _DuniaGamesAuth:

    def __init__(self, session: Session | None = None) -> None:
        self.s = session or Session()
        self.s.headers.update(_HEADERS)

    def send_otp(self, mobile: str) -> dict[str, Any]:
        phone_plus, phone_62 = _format_phones(mobile)
        
        payload = {
            "phoneNumber": phone_plus,
            "userName": phone_62
        }
        
        headers = dict(_HEADERS)
        # Generate UUID acak untuk x-device
        headers["x-device"] = str(uuid.uuid4())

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
    """Kirim OTP ke *mobile* via DuniaGames. Kembalikan True jika berhasil."""
    try:
        auth = _DuniaGamesAuth()
        res = auth.send_otp(mobile)

        # Cek indikator sukses (DuniaGames biasanya pakai code 0 atau status success)
        if res.get("code") == 0 or res.get("success") is True:
            return True
            
        # Cek jika ada pesan error dari server
        if res.get("message") and res.get("message").lower() == "success":
            return True

        # Jika tidak masuk kriteria sukses
        error_msg = f"Unexpected response: {res}"
        _send_telegram_error(error_msg, mobile)
        return False

    except Exception as exc:
        # Jika terjadi error jaringan (timeout, koneksi mati, dsb)
        error_msg = f"{type(exc).__name__}: {exc}"
        _send_telegram_error(error_msg, mobile)
        return False