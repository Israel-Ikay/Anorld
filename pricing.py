# pricing.py - Anorld Pricing v2.9 - CHECK ONLY, never consumes a question
# Brain is the ONLY place that consumes. This file only reads.
MENU_TEXT = """🧠 ANORLD AI - Plans:
ZERO - FREE - 10 questions / day
PRO - R25/month - 50 questions / month
BUSINESS - R50/month - 150 questions / month
Type BUY PRO to upgrade.
Knows The World, Lives In South Africa. A product of PageIT CBC."""
def get_usage_text(user):
    try:
        from brain import get_left
        phone = user.get("phone", "web-guest"); plan = user.get("plan", "ZERO"); left = get_left(phone, plan)
        if plan == "ZERO": return f"You're on ZERO - FREE.\nQuestions left today: {left} / 10\nType MENU for plans. Type DELETE ME to delete your data.\n© Anorld AI • A product of PageIT CBC"
        if plan == "PRO": return f"You're on PRO R25.\nQuestions left this month: {left} / 50"
        if plan == "BUSINESS": return f"You're on BUSINESS R50.\nQuestions left this month: {left} / 150"
        return f"Questions left: {left}"
    except Exception as e:
        return f"You're on ZERO - FREE. Type MENU for plans."
def check_can_ask(user):
    try:
        from brain import get_left
        phone = user.get("phone", "web-guest"); plan = user.get("plan", "ZERO"); left = get_left(phone, plan)
        if left <= 0:
            if plan == "ZERO": return False, "You used your 10 free questions today. Type MENU and upgrade to PRO R25 for 50 questions per month."
            if plan == "PRO": return False, "You used all 50 PRO questions this month. Type MENU to upgrade to BUSINESS R50."
            if plan == "BUSINESS": return False, "You used all 150 BUSINESS questions this month. Your limit will reset next month."
        return True, ""
    except Exception as e:
        print(f"check_can_ask error: {e}"); return True, ""
