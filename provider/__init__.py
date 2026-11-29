# Provider package – ekspor fungsi send_otp dari setiap provider.
from provider.adakami_provider import send_otp as adakami_send_otp
from provider.indosaku_provider import send_otp as indosaku_send_otp
from provider.kredione_provider import send_otp as kredione_send_otp
from provider.rc_provider import send_otp as rc_send_otp
from provider.rc_provider_sms import send_otp as rc_send_sms_otp
from provider.kreditnavigator_provider import send_otp as kreditnavigator_send_otp
from provider.jenius_provider import send_otp as jenius_send_otp
from provider.co99_provider import send_otp as co99_send_otp
from provider.duniagames_provider import send_otp as duniagames_send_otp

__all__ = [
    "adakami_send_otp",
    "indosaku_send_otp",
    "kredione_send_otp",
    "rc_send_otp",
    "rc_send_sms_otp",
    "kreditnavigator_send_otp",
    "jenius_send_otp",
    "co99_send_otp",
    "duniagames_send_otp"
]
