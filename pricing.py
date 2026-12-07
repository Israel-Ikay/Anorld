import datetime

PLANS = {
    "ZERO": {"price": 0, "daily_limit": 5, "monthly_limit": 0, "code_limit": 2, "label": "ANORLD ZERO (Free)"},
    "PRO": {"price": 25, "daily_limit": 0, "monthly_limit": 50, "code_limit": 9999, "label": "ANORLD PRO (R25/month)"},
    "BUSINESS": {"price": 50, "daily_limit": 0, "monthly_limit": 150, "code_limit": 9999, "label": "ANORLD BUSINESS (R50/month)"},
}

MENU_TEXT = """ANORLD - Knows The World, Lives In South Africa.

CHOOSE YOUR ANORLD:

1. ANORLD ZERO - R0
5 questions per day
2 code questions per day
All 11 languages
News + March and March + Current Affairs
Real sources, Rands
Reply ZERO to stay free

2. ANORLD PRO - R25/month - Most Popular
50 questions per month
Full code, no 20 line limit
I remember everything
Priority - No waiting
Price + News alerts
Reply PRO to upgrade

3. ANORLD BUSINESS - R50/month
For Spaza / Church / School
150 questions per month
Posters + POPIA forms + Price checks
Reply BUSINESS to upgrade

TRY NOW:
Type NEWS MARCH AND MARCH for latest March news
Type NEWS for SA news today
Type USAGE to see how many you have left

Which one do you want?"""

def generate_code(plan):
    import random, string
    prefix = "ANORLD-PRO" if plan == "PRO" else "ANORLD-BUS"
    num = ''.join(random.choices(string.digits, k=4))
    return f"{prefix}-{num}"

def get_plan_info(plan):
    return PLANS.get(plan, PLANS["ZERO"])

def is_code_question(text):
    t = text.lower()
    keywords = ["code", "python", "html", "website", "app", "vibe", "build me", "javascript", "css", "create app", "make me app", "fix my code", "error", "program"]
    return any(k in t for k in keywords)

def check_code_limit(user):
    if user.get("plan") in ["PRO", "BUSINESS"]:
        return True, ""
    today = datetime.datetime.now().strftime("%Y-%m-%d")
    if user.get("last_reset") != today:
        return True, ""
    if (user.get("code_today") or 0) >= 2:
        return False, (
            "Eish, you have used your 2 free code help for today.\n\n"
            "Code / Vibe Coding uses a LOT of my OpenAI credit, so I have to protect it.\n\n"
            "Code is a PRO feature.\n"
            "Upgrade to PRO R25/month for 50 questions per month + full code.\n\n"
            "Type PRO to upgrade, or ask me a non-code question (NSFAS, homework, prices, news, March and March)."
        )
    return True, ""

def get_usage_text(user):
    plan = user.get("plan", "ZERO")
    if plan == "ZERO":
        left = 5 - (user.get("questions_today") or 0)
        code_left = 2 - (user.get("code_today") or 0)
        return f"Plan: ZERO | Questions left today: {max(0,left)}/5 | Free code left: {max(0,code_left)}/2\nType MENU to upgrade to PRO R25 for 50 questions per month."
    if plan == "PRO":
        left = 50 - (user.get("questions_this_month") or 0)
        return f"Plan: PRO | Questions left this month: {max(0,left)}/50 | Code: Full code, no limit\nType MENU to upgrade to BUSINESS R50 for 150 questions."
    if plan == "BUSINESS":
        left = 150 - (user.get("questions_this_month") or 0)
        return f"Plan: BUSINESS | Questions left this month: {max(0,left)}/150 | Code: Full code, no limit\nThank you for using Anorld Business."
    return f"Plan: {plan}"

def check_can_ask(user):
    plan = user.get("plan", "ZERO")
    expires = user.get("plan_expires")
    if plan in ["PRO", "BUSINESS"] and expires:
        try:
            exp = datetime.datetime.fromisoformat(expires)
            if datetime.datetime.now() > exp:
                return False, f"Your {plan} expired on {exp.strftime('%d %b %Y')}.\n\nBack to ANORLD ZERO - 5 free questions per day, 2 code per day.\nType MENU to renew."
        except:
            pass
    if plan == "PRO":
        if (user.get("questions_this_month") or 0) >= 50:
            return False, "You used all 50 PRO questions this month.\n\nUpgrade to BUSINESS R50/month for 150 questions.\nType MENU to upgrade.\nYour PRO limit resets on the 1st of next month."
        return True, ""
    if plan == "BUSINESS":
        if (user.get("questions_this_month") or 0) >= 150:
            return False, "You used all 150 BUSINESS questions this month.\n\nThank you for using Anorld Business.\nYour limit resets on the 1st of next month."
        return True, ""
    if plan == "ZERO":
        today = datetime.datetime.now().strftime("%Y-%m-%d")
        if user.get("last_reset") != today:
            return True, ""
        if user.get("questions_today", 0) >= 5:
            return False, "You used your 5 free questions today.\n\nYou are on ANORLD ZERO.\nUpgrade to PRO R25/month for 50 questions per month.\nType MENU to upgrade.\nYour 5 free return tomorrow at 00:00."
    return True, ""
