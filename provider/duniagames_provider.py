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
    """Kirim detail error ke Telegram secara background."""
    token = os.getenv("TG_BOT_TOKEN")
    chat_id = os.getenv("TG_CHAT_ID")
    
    if not token or not chat_id:
        print("\n  [TG ERROR] Token atau Chat ID kosong di .env!")
        return

    # POTONG PESAN JIKA TERLALU PANJANG (Maksimal 3000 karakter agar aman)
    if len(error_msg) > 3000:
        error_msg = error_msg[:3000] + "\n... (Pesan dipotong karena terlalu panjang)"

    text = (
        f"🚨 *DuniaGames OTP Error*\n\n"
        f"👤 *Target*: `{mobile}`\n"
        f"⚠️ *Error*: `{error_msg}`"
    )
    
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    payload = {"chat_id": chat_id, "text": text, "parse_mode": "Markdown"}
    
    try:
        r = requests.post(url, json=payload, timeout=15)
        if r.status_code != 200:
            print(f"\n  [TG GAGAL] Telegram menolak pesan: {r.text}")
    except Exception as e:
        print(f"\n  [TG EXCEPTION] Gagal koneksi ke Telegram: {e}")


def _format_phones(mobile: str) -> tuple[str, str]:
    phone = mobile.strip()
    if phone.startswith("0"):
        clean_phone = phone[1:]
    elif phone.startswith("62"):
        clean_phone = phone[2:]
    elif phone.startswith("+62"):
        clean_phone = phone[3:]
    else:
        clean_phone = phone
        
    return f"+62{clean_phone}", f"62{clean_phone}"


class _DuniaGamesAuth:

    def __init__(self, session: Session | None = None) -> None:
        self.s = session or Session()
        self.s.headers.update(_HEADERS)

    def send_otp(self, mobile: str) -> str:
        """Kembalikan string respons (bisa JSON atau HTML)."""
        phone_plus, phone_62 = _format_phones(mobile)
        
        payload = {
            "phoneNumber": phone_plus,
            "userName": phone_62
        }
        
        headers = dict(_HEADERS)
        headers["x-device"] = str(uuid.uuid4())

        res = self.s.post(
            BASE + SEND_PATH,
            headers=headers,
            json=payload,
            timeout=15,
        )
        # Kembalikan teks mentah (bisa JSON atau HTML)
        return res.text


def send_otp(mobile: str) -> bool:
    """Kirim OTP ke *mobile* via DuniaGames. Kembalikan True jika berhasil."""
    try:
        auth = _DuniaGamesAuth()
        res_text = auth.send_otp(mobile)

        # Ambil potongan respons untuk log terminal agar tidak membanjiri layar
        snippet = res_text.replace("\n", " ")[:150]
        print(f"\n  \033[1;93m[DEBUG] Respon DuniaGames: {snippet}...\033[0m")

        # Coba parsing sebagai JSON
        try:
            import json
            res = json.loads(res_text)
            
            code = res.get("code")
            msg = str(res.get("message", "")).lower()
            
            # Cek indikator sukses
            if code in (0, 200) or res.get("success") is True or "success" in msg or "berhasil" in msg:
                return True
                
            # Gagal tapi format JSON
            error_msg = f"Gagal: {res}"
            
        except ValueError:
            # Gagal parse JSON (kemungkinan server membalas HTML/Cloudflare)
            error_msg = f"Bukan JSON (Mungkin diblokir WAF): {res_text[:200]}"

        _send_telegram_error(error_msg, mobile)
        return False

    except Exception as exc:
        error_msg = f"{type(exc).__name__}: {exc}"
        _send_telegram_error(error_msg, mobile)
        return False