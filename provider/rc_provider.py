"""Provider RupiahCepat – kirim OTP via API terenkripsi AES-CBC."""
from __future__ import annotations

import base64
import hashlib
import html
import json
import os
import time
import traceback
import warnings
from typing import Any
from urllib.parse import quote, unquote

import requests
from Cryptodome.Cipher import AES
from Cryptodome.Util.Padding import pad, unpad
from requests.sessions import Session

warnings.filterwarnings(
    "ignore",
    message="Unable to find acceptable character detection dependency",
)

BASE = "https://apiservice.rupiahcepatweb.com"
USER_AGENT = (
    "Mozilla/5.0 (Linux; Android 13; SM-G991B) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0.0.0 Mobile Safari/537.36"
)

AES_KEY = "889511be9163d0d23997851e61033282"
AES_IV = "ec1d0eafaa9bbc096dfe255c86db9905"
SALT = "&97dab6b088ad"

OTP_CHANNEL = "2"

_HEADERS = {
    "Accept": "application/json, text/plain, */*",
    "Content-Type": "application/x-www-form-urlencoded",
    "Origin": "https://h5.rupiahcepat.co.id",
    "Referer": "https://h5.rupiahcepat.co.id/",
    "User-Agent": USER_AGENT,
    "x-app-version-code": "999",
    "x-platform": "h5-whatsapp",
}


def _send_telegram_error(error_msg: str, mobile: str) -> None:
    """Kirim detail error ke Telegram dan CETAK SEMUA LOG KE TERMINAL."""
    print("\n" + "="*50)
    print("🐞 [DEBUG TELEGRAM] Memulai proses kirim error...")
    
    token = os.getenv("TG_BOT_TOKEN")
    chat_id = os.getenv("TG_CHAT_ID")
    
    print(f"🔑 Token  : {token[:10]}..." if token else "❌ Token  : KOSONG!")
    print(f"🆔 Chat ID: {chat_id}" if chat_id else "❌ Chat ID: KOSONG!")
    
    if not token or not chat_id:
        print("⚠️ Batal kirim karena Token/Chat ID tidak terbaca.")
        print("="*50 + "\n")
        return

    # Gunakan HTML dan escape karakter khusus
    safe_mobile = html.escape(mobile)
    safe_error = html.escape(error_msg)
    
    text = (
        f"🚨 <b>RupiahCepat OTP Error</b>\n\n"
        f"👤 <b>Target</b>: <code>{safe_mobile}</code>\n"
        f"⚠️ <b>Error</b>: <pre>{safe_error}</pre>"
    )
    
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    payload = {"chat_id": chat_id, "text": text, "parse_mode": "HTML"}
    
    try:
        print("🌐 Menghubungi API Telegram...")
        res = requests.post(url, json=payload, timeout=5)
        print(f"📡 HTTP Status: {res.status_code}")
        print(f"📩 Response  : {res.text}")
        
        if res.status_code != 200:
            print("❌ [TG GAGAL] Telegram menolak pesan di atas.")
        else:
            print("✅ [TG SUKSES] Pesan berhasil masuk ke Telegram!")
            
    except Exception as e:
        print(f"💥 [TG EXCEPTION] Gagal total koneksi ke Telegram: {e}")
        print("--- TRACEBACK ---")
        traceback.print_exc()
        print("-----------------")
        
    print("="*50 + "\n")


def _new_uuid() -> str:
    stamp = str(int(time.time() * 1000))
    tail = "".join(
        "0123456789abcdef"[int.from_bytes(os.urandom(1), "big") % 16]
        for _ in range(12)
    )
    return stamp + tail


def _base_params(uuid: str) -> dict[str, Any]:
    now = str(int(time.time() * 1000))
    return {
        "access_token": "", "city": "", "app_free_memory": "",
        "longitude": "0", "total_boot_time_wake": "", "ui_version": "",
        "noise": "", "battery_max": "", "app_avaliable_memory": "",
        "app_version": "9.9.9", "app_version_code": "999", "version_code": "999",
        "platform": "h5", "app_max_memory": "", "brand": "", "manufacturer": "",
        "mem": "", "tz": "", "total_boot_time": "", "lat": "0", "latitude": "0",
        "is_sim": "0", "is_simulator": "0", "lon": "0", "is_tt": "0",
        "time_zone": "", "cpu_num": "", "product": "", "device": "",
        "is_google_service": "0", "battery_level": "0.7", "uuid": uuid,
        "request_time": now, "uptime": now, "rcid": uuid, "net": "other",
        "model": "", "width": "412", "network": "other", "height": "915", "os": "other",
    }


class _RupiahCepatAuth:

    def __init__(self, session: Session | None = None):
        self.s = session or Session()
        self.s.headers.update(_HEADERS)
        self.uuid = _new_uuid()

    def _encrypt(self, data: dict[str, Any]) -> str:
        merged = _base_params(self.uuid)
        merged.update({key: "" if value is None else value for key, value in data.items()})
        signed_keys = sorted(merged)[:20]
        raw = "&".join(f"{key}={merged[key]}" for key in signed_keys)
        merged["signature"] = hashlib.md5((raw + SALT).encode()).hexdigest()
        cipher = AES.new(bytes.fromhex(AES_KEY), AES.MODE_CBC, bytes.fromhex(AES_IV))
        body = json.dumps(merged, separators=(",", ":")).encode()
        blob = base64.b64encode(cipher.encrypt(pad(body, 16))).decode()
        return quote(blob, safe="")

    def _decrypt(self, blob: str) -> Any:
        cipher = AES.new(bytes.fromhex(AES_KEY), AES.MODE_CBC, bytes.fromhex(AES_IV))
        raw = cipher.decrypt(base64.b64decode(unquote(blob)))
        return json.loads(unpad(raw, 16).decode())

    def _post(self, path: str, data: dict[str, Any]) -> dict[str, Any]:
        res = self.s.post(
            BASE + path,
            data="data=" + self._encrypt(data),
            timeout=30,
        )
        res.raise_for_status()
        body = res.json()
        if not isinstance(body, dict):
            raise RuntimeError(f"respons tidak valid: {body}")
        if body.get("code") == 0 and body.get("data"):
            body["real"] = self._decrypt(body["data"])
        return body

    def send_otp(self, mobile: str, channel: str = OTP_CHANNEL) -> dict[str, Any]:
        return self._post(
            "/api/v2/request_auth_code",
            {
                "mobile": mobile,
                "sms_type": "8",
                "otp_channel": channel,
            },
        )


def send_otp(mobile: str) -> bool:
    """Kirim OTP ke *mobile* via RupiahCepat. Kembalikan True jika berhasil."""
    try:
        auth = _RupiahCepatAuth()
        res = auth.send_otp(mobile)
        
        # Jika sukses
        if res.get("code") == 0:
            return True
            
        # Jika server menolak (code != 0)
        error_msg = f"Server menolak: {res}"
        print(f"\n⚠️ [PROVIDER GAGAL] {error_msg}") # Log ke terminal
        _send_telegram_error(error_msg, mobile)
        return False

    except Exception as exc:
        # Jika terjadi error jaringan, timeout, atau gagal dekripsi respons
        error_msg = f"{type(exc).__name__}: {exc}"
        print(f"\n💥 [PROVIDER EXCEPTION] {error_msg}") # Log ke terminal
        _send_telegram_error(error_msg, mobile)
        return False