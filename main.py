from __future__ import annotations

import math
import os
import re
import shutil
import time

import questionary
from dotenv import load_dotenv
from rich.console import Console
from rich.text import Text
from rich.theme import Theme

# Muat file .env
load_dotenv()

from provider.adakami_provider import send_otp as adakami_send_otp
from provider.indosaku_provider import send_otp as indosaku_send_otp
from provider.kredione_provider import send_otp as kredione_send_otp
from provider.rc_provider import send_otp as rc_send_otp
from provider.rc_provider_sms import send_otp as rc_send_sms_otp
from provider.kreditnavigator_provider import send_otp as kreditnavigator_send_otp
from provider.jenius_provider import send_otp as jenius_send_otp
from provider.co99_provider import send_otp as co99_send_otp
from provider.duniagames_provider import send_otp as duniagames_send_otp

COOLDOWN_SECONDS = 60

# ── Toggle log detail error ────────────────────────────────────────────
SHOW_ERRORS = False
ENV_MODE = "dev" # "prod" atau "dev"
# ───────────────────────────────────────────────────────────────────────

_ERROR_INDENT = " " * 8
_ERROR_MAX_LEN = 140


# Daftar semua provider yang tersedia
PROVIDERS: list[tuple[str, object]] = [
#    ("AdaKami",          adakami_send_otp),
    ("Indosaku",         indosaku_send_otp),
    ("KrediOne",         kredione_send_otp),
#    ("RupiahCepat",      rc_send_otp),
    ("RupiahCepat SMS",  rc_send_sms_otp),
#    ("Jenius",           jenius_send_otp),
    #("KreditNavigator",  kreditnavigator_send_otp),
    ("99Co",              co99_send_otp),
    ("Dunia Games",      duniagames_send_otp)
]

# Font ANSI Shadow yang lebih modern
_BANNER = [
    "███████╗██████╗  █████╗ ███╗   ███╗███████╗ ██████╗ █████╗ ███╗   ███╗",
    "██╔════╝██╔══██╗██╔══██╗████╗ ████║██╔════╝██╔════╝██╔══██╗████╗ ████║",
    "███████╗██████╔╝███████║██╔████╔██║███████╗██║     ███████║██╔████╔██║",
    "╚════██║██╔═══╝ ██╔══██║██║╚██╔╝██║╚════██║██║     ██╔══██║██║╚██╔╝██║",
    "███████║██║     ██║  ██║██║ ╚═╝ ██║███████║╚██████╗██║  ██║██║ ╚═╝ ██║",
    "╚══════╝╚═╝     ╚═╝  ╚═╝╚═╝     ╚═╝╚══════╝ ╚═════╝╚═╝  ╚═╝╚═╝     ╚═╝"
]

THEME = Theme(
    {
        "accent": "cyan",
        "muted": "dim",
        "success": "green",
        "warning": "yellow",
        "error": "red bold",
    }
)

console = Console(theme=THEME, highlight=False, color_system="standard")


def _term_width() -> int:
    return min(88, shutil.get_terminal_size((88, 24)).columns)


def print_banner() -> None:
    width = _term_width()
    console.print()
    
    sample_line = _BANNER[0]
    if len(sample_line) <= width:
        for line in _BANNER:
            console.print(line, style="bold cyan")
    else:
        console.print("S P A M S C A M", style="bold cyan", justify="center")

    console.print()
    console.print("  ── OTP Bomber & Spam Tool ──  ", style="bold white", justify="center")
    console.print("  [ Multi-Provider · Rotating Cycle · Auto Cooldown ]  ", style="muted", justify="center")
    console.print()


def normalize_phone(value: str) -> str:
    value = re.sub(r"\D", "", value)
    if value.startswith("62"):
        value = "0" + value[2:]
    return value


def countdown(seconds: float) -> None:
    end = time.monotonic() + seconds
    while True:
        remaining = end - time.monotonic()
        if remaining <= 0:
            break
        mins, secs = divmod(math.ceil(remaining), 60)
        print(f"\r  Cooldown: {mins:02d}:{secs:02d} ...", end="", flush=True)
        time.sleep(min(0.5, remaining))
    print("\r" + " " * 30 + "\r", end="", flush=True)


def ask_environment() -> str | None:
    """Meminta user memilih mode environment."""
    mode = questionary.select(
        "Pilih Environment Mode:",
        choices=[
            "Prod (Sembunyikan Error, Status Selalu OK)",
            "Dev (Tampilkan Error Apa Adanya)"
        ]
    ).ask()
    
    if mode is None:
        return None
        
    return "prod" if "Prod" in mode else "dev"


def read_input() -> tuple[list[str], int] | None:
    mode = questionary.select(
        "Pilih Mode Target:",
        choices=[
            "Single Target (1 Nomor)",
            "Multi Target (Banyak Nomor)"
        ]
    ).ask()

    if mode is None:
        return None

    valid_numbers = []
    if "Single" in mode:
        no_hp = normalize_phone(input("  Nomor HP     : ").strip())
        if re.fullmatch(r"08\d{8,14}", no_hp):
            valid_numbers.append(no_hp)
    else:
        raw_input = input("  Nomor HP (pisahkan dg koma): ").strip()
        raw_numbers = raw_input.split(",")
        
        for num in raw_numbers:
            clean_num = normalize_phone(num.strip())
            if re.fullmatch(r"08\d{8,14}", clean_num):
                if clean_num not in valid_numbers:
                    valid_numbers.append(clean_num)
            else:
                console.print(f"  [~] Skip nomor tidak valid: {num.strip()}", style="warning")

    if not valid_numbers:
        console.print("\n  [!] Tidak ada nomor HP yang valid. Contoh: 08978397772\n", style="error")
        return None

    raw = input("  Jumlah resend : ").strip()
    try:
        jml_resend = int(raw) if raw else 0
    except ValueError:
        console.print("\n  [!] Jumlah resend harus berupa angka.\n", style="error")
        return None

    if jml_resend < 1:
        console.print("\n  [!] Jumlah resend minimal 1.\n", style="error")
        return None

    return valid_numbers, jml_resend


def ask_settings() -> tuple[list[tuple[str, object]], int] | None:
    print()
    
    provider_choices = [
        questionary.Choice(title=name, value=name, checked=True)
        for name, _ in PROVIDERS
    ]

    selected_names = questionary.checkbox(
        "Pilih provider (Spasi: centang/hapus centang, Enter: lanjut):",
        choices=provider_choices,
    ).ask()

    if selected_names is None:
        return None

    if not selected_names:
        console.print("\n  [!] Anda harus memilih minimal satu provider.\n", style="error")
        return None

    active_providers = [p for p in PROVIDERS if p[0] in selected_names]

    cd_input = questionary.text(
        "Jeda cooldown antar siklus (detik):",
        default=str(COOLDOWN_SECONDS),
    ).ask()

    if cd_input is None:
        return None

    try:
        cooldown = int(cd_input.strip()) if cd_input.strip() else COOLDOWN_SECONDS
        if cooldown < 0:
            cooldown = COOLDOWN_SECONDS
    except ValueError:
        console.print(f"\n  [!] Input tidak valid, menggunakan default {COOLDOWN_SECONDS} detik.\n", style="warning")
        cooldown = COOLDOWN_SECONDS

    return active_providers, cooldown


def _format_error_detail(exc: BaseException | None) -> Text:
    if exc is None:
        msg = "provider mengembalikan False (ditolak server / parameter tidak valid)"
    else:
        raw = " ".join(str(exc).split())
        if len(raw) > _ERROR_MAX_LEN:
            raw = raw[: _ERROR_MAX_LEN - 3] + "..."
        msg = f"{type(exc).__name__}: {raw}"

    line = Text()
    line.append(f"{_ERROR_INDENT}↳ ", style="muted")
    line.append(msg, style="warning")
    return line


def run_cycle(
    no_hp_list: list[str], 
    cycle: int, 
    total: int, 
    active_providers: list[tuple[str, object]]
) -> tuple[int, int]:
    """Menjalankan satu siklus. Mengembalikan (total_berhasil, total_gagal)."""
    width = _term_width()
    divider = "─" * min(50, width - 2)
    
    cycle_success = 0
    cycle_fail = 0

    for no_hp in no_hp_list:
        console.print()
        console.print(f"  {divider}", style="muted")
        header = Text()
        header.append(f"  Siklus {cycle}/{total}", style="bold accent")
        header.append(f"  ·  Target: {no_hp}", style="muted")
        console.print(header)
        console.print(f"  {divider}", style="muted")

        col_w = 32
        for name, send_fn in active_providers:
            label = f"  Meminta request OTP ke {name}..."
            print(f"{label:{col_w}}", end="", flush=True)

            ok = False
            err: BaseException | None = None
            try:
                ok = send_fn(no_hp)  # type: ignore[call-arg]
            except Exception as exc:
                err = exc
                ok = False

            # LOGIKA PENENTUAN STATUS
            if ok:
                cycle_success += 1
                console.print("[ [success]OK[/success] ]")
            else:
                if ENV_MODE == "prod":
                    # Jika Prod, kita anggap sukses untuk tampilan dan hitungan
                    cycle_success += 1
                    console.print("[ [success]OK[/success] ]")
                else:
                    # Jika Dev, tampilkan gagal dan tambah counter gagal
                    cycle_fail += 1
                    console.print("[ [error]Gagal[/error] ]")
                    if SHOW_ERRORS:
                        console.print(_format_error_detail(err))

        console.print(f"  {divider}", style="muted")
        
    return cycle_success, cycle_fail


def main() -> None:
    global ENV_MODE
    
    print_banner()

    # 1. Pilih Environment
    env_mode = ask_environment()
    if env_mode is None:
        return
    ENV_MODE = env_mode

    # 2. Input Nomor
    data = read_input()
    if data is None:
        return
    no_hp_list, jml_resend = data

    # 3. Pilih Provider & Cooldown
    settings = ask_settings()
    if settings is None:
        return
    active_providers, cooldown_seconds = settings

    # 4. Variabel Penampung Total Hasil
    total_success = 0
    total_fail = 0

    try:
        for i in range(1, jml_resend + 1):
            s, f = run_cycle(no_hp_list, i, jml_resend, active_providers)
            total_success += s
            total_fail += f

            if i < jml_resend:
                console.print(
                    f"\n  Cooldown {cooldown_seconds} detik sebelum siklus berikutnya...",
                    style="muted",
                )
                countdown(cooldown_seconds)

    except KeyboardInterrupt:
        console.print("\n\n  [!] Dibatalkan oleh pengguna.\n", style="warning")

    # 5. Tampilkan Ringkasan Hasil (Result)
    console.print()
    console.print(f"  {'=' * 45}", style="muted")
    console.print("   [bold cyan]RINGKASAN HASIL AKHIR[/bold cyan]")
    console.print(f"  {'=' * 45}", style="muted")
    
    color_success = "bold green" if total_success > 0 else "dim"
    color_fail = "bold red" if total_fail > 0 else "dim"
    
    console.print(f"   Total Berhasil : [{color_success}]{total_success}[/{color_success}]")
    console.print(f"   Total Gagal    : [{color_fail}]{total_fail}[/{color_fail}]")
    console.print(f"  {'=' * 45}", style="muted")
    console.print()
    
    console.print("  Selesai. Semua siklus telah dijalankan.\n", style="success")


if __name__ == "__main__":
    main()