# auto_pay.py - Anorld PayFast v2.3
import os, hashlib, urllib.parse, calendar, datetime
from memory import create_code, upgrade_user, save_user, get_user

PAYFAST_PASSPHRASE = os.getenv("PAYFAST_PASSPHRASE", "")
PAYFAST_MERCHANT_ID = os.getenv("PAYFAST_MERCHANT_ID", "")
PAYFAST_MERCHANT_KEY = os.getenv("PAYFAST_MERCHANT_KEY", "")

def add_one_calendar_month(start_date):
    year = start_date.year
    month = start_date.month + 1
    if month > 12:
        month = 1
        year = year + 1
    last_day = calendar.monthrange(year, month)[1]
    day = min(start_date.day, last_day)
    return datetime.datetime(year, month, day, start_date.hour, start_date.minute, start_date.second)

def verify_payfast(data):
    pf_data = dict(data)
    signature = pf_data.pop("signature", None)
    if not signature:
        print("PayFast: No signature")
        return False
    pf_param_string = ""
    for key in sorted(pf_data):
        if pf_data[key] != "":
            pf_param_string += f"{key}={urllib.parse.quote_plus(str(pf_data[key]))}&"
    pf_param_string = pf_param_string.rstrip("&")
    if PAYFAST_PASSPHRASE:
        pf_param_string += f"&passphrase={urllib.parse.quote_plus(PAYFAST_PASSPHRASE)}"
    calc_sig = hashlib.md5(pf_param_string.encode()).hexdigest()
    is_valid = calc_sig == signature
    if not is_valid:
        print(f"PayFast: Signature FAILED. Calc: {calc_sig} Got: {signature}")
    return is_valid

def get_payfast_link(phone, plan):
    if not PAYFAST_MERCHANT_ID or not PAYFAST_MERCHANT_KEY:
        print("PayFast ERROR: Merchant ID/Key not set in Render Env Vars!")
        return "https://payfast.co.za - Eish, payments are resting for a bit. Type MENU and try again in 5 mins."
    amount = "25" if plan == "PRO" else "50"
    item_name = f"Anorld {plan}"
    base = "https://payfast.co.za/eng/process/"
    link = (
        f"{base}?merchant_id={PAYFAST_MERCHANT_ID}"
        f"&merchant_key={PAYFAST_MERCHANT_KEY}"
        f"&amount={amount}"
        f"&item_name={urllib.parse.quote_plus(item_name)}"
        f"&m_payment_id={phone}"
        f"&email_confirmation=1"
    )
    return link

def handle_payfast_payment(data):
    if data.get("payment_status") != "COMPLETE":
        print(f"PayFast: Payment not COMPLETE - {data.get('payment_status')}")
        return False, None, None
    phone = data.get("m_payment_id", "").strip()
    try:
        amount = float(data.get("amount_gross", 0))
    except:
        print("PayFast: Bad amount")
        return False, None, None
    if amount == 25:
        plan = "PRO"
    elif amount == 50:
        plan = "BUSINESS"
    else:
        print(f"PayFast: Unknown amount {amount}")
        return False, None, None
    code = create_code(plan)
    success, _ = upgrade_user(phone, code)
    if success:
        now = datetime.datetime.now()
        expires = add_one_calendar_month(now)
        save_user(phone, plan=plan, plan_expires=expires.isoformat())
        print(f"PayFast: Unlocked {phone} to {plan} - Expires: {expires.strftime('%d %b %Y')} - Success: {success}")
    return success, plan, phone
