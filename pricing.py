# pricing.py - Anorld Pricing v3.0 - CHECK ONLY, never consumes a question
# Brain is the ONLY place that consumes. This file only reads.

MENU_TEXT = """**ANORLD AI - Plans**

**ZERO - FREE**
10 questions per day

**PRO - R25/month**
50 questions per month
Coming soon

**BUSINESS - R50/month**
150 questions per month
Coming soon

Paid plans are coming soon. For now, everyone is on FREE with 10 questions per day. Your limit resets at midnight.

Type **USAGE** to see questions left.
Knows The World, Lives In South Africa. A product of PageIT CBC."""

def get_usage_text(user):
    try:
        from brain import get_left, mask_phone
        phone = user.get("phone", "guest")
        plan = user.get("plan", "ZERO")
        left = get_left(phone, plan)
        if plan == "ZERO":
            return (
                "**Plan: ZERO - FREE**\n"
                "Your ID: " + mask_phone(phone) + "\n"
                "Questions left today: " + str(left) + " / 10\n\n"
                "Type **MENU** for plans. Type **DELETE ME** to delete your data."
            )
        if plan == "PRO":
            return "**Plan: PRO - R25/month**\nQuestions left this month: " + str(left) + " / 50"
        if plan == "BUSINESS":
            return "**Plan: BUSINESS - R50/month**\nQuestions left this month: " + str(left) + " / 150"
        return "Questions left: " + str(left)
    except Exception as e:
        print("get_usage_text error: " + str(e), flush=True)
        return "**Plan: ZERO - FREE**\nType **MENU** for plans. Type **DELETE ME** to delete your data."

def check_can_ask(user):
    try:
        from brain import get_left
        phone = user.get("phone", "guest")
        plan = user.get("plan", "ZERO")
        left = get_left(phone, plan)
        if left <= 0:
            if plan == "ZERO":
                return False, "You have used your 10 free questions for today.\n\nYour limit resets at midnight. Type **MENU** to see plans."
            if plan == "PRO":
                return False, "You have used all 50 PRO questions this month. Type **MENU** to see plans."
            if plan == "BUSINESS":
                return False, "You have used all 150 BUSINESS questions this month. Your limit will reset next month."
        return True, ""
    except Exception as e:
        print("check_can_ask error: " + str(e), flush=True)
        return True, ""
