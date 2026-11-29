"""Provider DuniaGames – kirim OTP via cURL (Bypass Cloudflare TLS)."""
from __future__ import annotations

import json
import os
import re
import subprocess
import uuid
import warnings

import requests

warnings.filterwarnings(
    "ignore",
    message="Unable to find acceptable character detection dependency",
)

BASE = "https://api.duniagames.co.id"
SEND_PATH = "/api/user/api/v2/user/send-otp"


def _send_telegram_error(error_msg: str, mobile: str) -> None:
    token = os.getenv("TG_BOT_TOKEN")
    chat_id = os.getenv("TG_CHAT_ID")
    
    if not token or not chat_id:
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
        requests.post(url, json=payload, timeout=15)
    except Exception:
        pass


def _format_phones(mobile: str) -> tuple[str, str]:
    clean_phone = re.sub(r"\D", "", mobile)
    if clean_phone.startswith("0"):
        clean_phone = clean_phone[1:]
    elif clean_phone.startswith("62"):
        clean_phone = clean_phone[2:]
        
    return f"+62{clean_phone}", f"62{clean_phone}"


def send_otp(mobile: str) -> bool:
    """Kirim OTP ke *mobile* via DuniaGames menggunakan cURL native."""
    try:
        phone_plus, phone_62 = _format_phones(mobile)
        device_id = str(uuid.uuid4())
        
        # String JSON PADAT
        payload_str = f'{{"phoneNumber":"{phone_plus}","userName":"{phone_62}"}}'

        # TAMBAHKAN HEADER BROWSER LENGKAP AGAR LOLOS CLOUDFLARE
        curl_cmd = [
            "curl", "-sS", "-X", "POST", f"{BASE}{SEND_PATH}",
            "-H", "Content-Type: application/json",
            "-H", "Origin: https://duniagames.co.id",
            "-H", "Referer: https://duniagames.co.id/",
            "-H", "Accept: application/json, text/plain, */*",
            "-H", "User-Agent: Mozilla/5.0 (Linux; Android 10; SM-G965F) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/148.0.0.0 Mobile Safari/537.36",
            "-H", "sec-ch-ua: \"Chromium\";v=\"148\", \"Google Chrome\";v=\"148\", \"Not/A)Brand\";v=\"99\"",
            "-H", "sec-ch-ua-mobile: ?1",
            "-H", "sec-ch-ua-platform: \"Android\"",
            "-H", f"x-device: {device_id}",
            "--data-raw", payload_str
        ]

        result = subprocess.run(curl_cmd, capture_output=True, text=True, timeout=15)
        res_text = result.stdout.strip()

        # Tampilkan raw output jika bukan JSON (berarti masih diblokir)
        if res_text.startswith("<!DOCTYPE html>") or res_text.startswith("<html"):
          #  print(f"\n  \033[1;91m[DEBUG] Masih diblokir Cloudflare (IP Instabox).\033[0m")
            _send_telegram_error("IP VPS Diblokir Cloudflare. Gunakan Proxy atau jalankan di HP (Termux).", mobile)
            return False

        try:
            res = json.loads(res_text)
            code = res.get("code")
            msg = str(res.get("message", "")).lower()
            
            if code == 0 or "success" in msg:
                print("\n  \033[1;92m[DEBUG] DuniaGames: OTP Berhasil Dikirim!\033[0m")
                return True
                
            error_msg = f"Server menolak: {res.get('message', res_text[:100])}"
        except ValueError:
            error_msg = f"Respon tidak valid: {res_text[:100]}"

        _send_telegram_error(error_msg, mobile)
        return False

    except Exception as exc:
        _send_telegram_error(f"Exception: {exc}", mobile)
        return False