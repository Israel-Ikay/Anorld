# auto_pay.py - Anorld PayFast v3.0 - DISABLED until Neon users + PayFast verified
import os
import hashlib
import urllib.parse
import calendar
import datetime

PAYFAST_PASSPHRASE = os.getenv("PAYFAST_PASSPHRASE", "")
PAYFAST_MERCHANT_ID = os.getenv("PAYFAST_MERCHANT_ID", "")
PAYFAST_MERCHANT_KEY = os.getenv("PAYFAST_MERCHANT_KEY", "")
PAYMENTS_ENABLED = os.getenv("PAYMENTS_ENABLED", "false").lower() == "true"

def add_one_calendar_month(start_date):
    year = start_date.year
    month = start_date.month + 1
    if month > 12:
        month = 1
        year += 1
    last_day = calendar.monthrange(year, month)[1]
    day = min(start_date.day, last_day)
    return datetime.datetime(year, month, day, start_date.hour, start_date.minute, start_date.second)

def verify_payfast(data):
    # PayFast ITN: preserve order received, exclude signature, append passphrase
    signature = data.get("signature")
    if not signature:
        print("PayFast: No signature", flush=True)
        return False
    parts = []
    for key, value in data.items():
        if key == "signature":
            continue
        parts.append(key + "=" + urllib.parse.quote_plus(str(value)))
    param_string = "&".join(parts)
    if PAYFAST_PASSPHRASE:
        param_string += "&passphrase=" + urllib.parse.quote_plus(PAYFAST_PASSPHRASE.strip())
    calc_sig = hashlib.md5(param_string.encode()).hexdigest()
    if calc_sig != signature:
        print("PayFast: Signature FAILED", flush=True)
        return False
    return True

def get_payfast_link(phone, plan):
    if not PAYMENTS_ENABLED:
        return ""
    if not PAYFAST_MERCHANT_ID or not PAYFAST_MERCHANT_KEY:
        print("PayFast ERROR: Merchant ID/Key not set", flush=True)
        return ""
    # TODO before enabling: signed link, return_url, cancel_url, notify_url,
    # custom_str1 = hashed user id (never raw phone), amount 25.00 / 50.00
    return ""

def handle_payfast_payment(data):
    if not PAYMENTS_ENABLED:
        print("PayFast: payments disabled, ITN ignored", flush=True)
        return False, None, None
    if not verify_payfast(data):
        return False, None, None
    if data.get("payment_status") != "COMPLETE":
        print("PayFast: Payment not COMPLETE - " + str(data.get("payment_status")), flush=True)
        return False, None, None
    # TODO before enabling:
    # 1. Validate with PayFast server postback
    # 2. Check pf_payment_id not already processed in Neon payments table
    # 3. Check amount_gross matches plan
    # 4. Update Neon users plan + plan_expires
    print("PayFast: verified but upgrade logic not enabled yet", flush=True)
    return False, None, None
