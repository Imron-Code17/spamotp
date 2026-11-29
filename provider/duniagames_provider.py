"""Provider DuniaGames – kirim OTP via API User."""
from __future__ import annotations

import json
import os
import re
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

# Header disamakan persis seperti cURL
_HEADERS = {
    "Content-Type": "application/json",
    "Origin": "https://duniagames.co.id",
    "Referer": "https://duniagames.co.id/",
    "Accept": "*/*",
}

def _send_telegram_error(error_msg: str, mobile: str) -> None:
    token = os.getenv("TG_BOT_TOKEN")
    chat_id = os.getenv("TG_CHAT_ID")
    
    if not token or not chat_id:
        print("\n  [TG ERROR] Token atau Chat ID kosong di .env!")
        return

    if len(error_msg) > 3000:
        error_msg = error_msg[:3000] + "\n... (Pesan dipotong)"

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
    """Bersihkan semua karakter non-angka, lalu format ke +62 dan 62."""
    clean_phone = re.sub(r"\D", "", mobile)
    if clean_phone.startswith("0"):
        clean_phone = clean_phone[1:]
    elif clean_phone.startswith("62"):
        clean_phone = clean_phone[2:]
        
    return f"+62{clean_phone}", f"62{clean_phone}"


class _DuniaGamesAuth:

    def __init__(self, session: Session | None = None) -> None:
        self.s = session or Session()
        self.s.headers.update(_HEADERS)
        # Hapus User-Agent default python-requests agar tidak diblokir WAF
        self.s.headers.pop("User-Agent", None)

    def send_otp(self, mobile: str) -> str:
        phone_plus, phone_62 = _format_phones(mobile)
        
        payload = {
            "phoneNumber": phone_plus,
            "userName": phone_62
        }
        
        headers = dict(_HEADERS)
        headers["x-device"] = str(uuid.uuid4())
        
        # Trik: Gunakan data=json.dumps() persis seperti cURL --data-raw
        res = self.s.post(
            BASE + SEND_PATH,
            headers=headers,
            data=json.dumps(payload), 
            timeout=15,
        )
        return res.text


def send_otp(mobile: str) -> bool:
    """Kirim OTP ke *mobile* via DuniaGames. Kembalikan True jika berhasil."""
    try:
        auth = _DuniaGamesAuth()
        res_text = auth.send_otp(mobile)

        # Coba parsing JSON
        try:
            res = json.loads(res_text)
            
            code = res.get("code")
            msg = str(res.get("message", "")).lower()
            
            # Cek sukses (code 0 / message success)
            if code == 0 or "success" in msg:
                print("\n  \033[1;92m[DEBUG] DuniaGames: OTP Berhasil Dikirim!\033[0m")
                return True
                
            error_msg = f"Server menolak: {res.get('message', res_text[:100])}"
            
        except ValueError:
            # Terkena blokir Cloudflare (Balasan berupa HTML)
            error_msg = "Diblokir Cloudflare (Mendeteksi Bot Python). Gunakan Proxy/IP lain."
            print(f"\n  \033[1;91m[DEBUG] Respon Bukan JSON: {res_text[:100]}...\033[0m")

        _send_telegram_error(error_msg, mobile)
        return False

    except Exception as exc:
        error_msg = f"{type(exc).__name__}: {exc}"
        _send_telegram_error(error_msg, mobile)
        return False