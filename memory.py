import sqlite3, datetime, json, os, hashlib
DB = "anorld_memory.db"
USAGE_FILE = "anorld_usage.json"

def _hash_phone(phone):
    if not phone:
        return "guest"
    return hashlib.sha256(str(phone).strip().replace(" ", "").encode()).hexdigest()

def init_memory():
    conn = sqlite3.connect(DB)
    c = conn.cursor()
    c.execute("""CREATE TABLE IF NOT EXISTS users (
        phone TEXT PRIMARY KEY,
        name TEXT,
        province TEXT,
        language TEXT DEFAULT 'English',
        plan TEXT DEFAULT 'ZERO',
        plan_expires TEXT,
        questions_today INTEGER DEFAULT 0,
        code_today INTEGER DEFAULT 0,
        questions_this_month INTEGER DEFAULT 0,
        last_reset TEXT,
        last_month_reset TEXT,
        last_seen TEXT,
        created_at TEXT
    )""")
    c.execute("""CREATE TABLE IF NOT EXISTS chats (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        phone TEXT, role TEXT, message TEXT, timestamp TEXT
    )""")
    c.execute("""CREATE TABLE IF NOT EXISTS codes (
        code TEXT PRIMARY KEY, plan TEXT, used_by TEXT, created_at TEXT
    )""")
    try:
        c.execute("ALTER TABLE users ADD COLUMN questions_this_month INTEGER DEFAULT 0")
    except:
        pass
    try:
        c.execute("ALTER TABLE users ADD COLUMN last_month_reset TEXT")
    except:
        pass
    try:
        c.execute("ALTER TABLE users ADD COLUMN code_today INTEGER DEFAULT 0")
    except:
        pass
    conn.commit()
    conn.close()

def get_user(phone):
    conn = sqlite3.connect(DB)
    c = conn.cursor()
    c.execute("SELECT * FROM users WHERE phone=?", (phone,))
    row = c.fetchone()
    conn.close()
    if not row:
        return None
    cols = ["phone", "name", "province", "language", "plan", "plan_expires", "questions_today", "code_today", "questions_this_month", "last_reset", "last_month_reset", "last_seen", "created_at"]
    user = {}
    for i, col in enumerate(cols):
        if i < len(row):
            user[col] = row[i]
    user["plan"] = user.get("plan") or "ZERO"
    user["questions_today"] = user.get("questions_today") or 0
    user["code_today"] = user.get("code_today") or 0
    user["questions_this_month"] = user.get("questions_this_month") or 0
    # Always keep phone in user dict - brain.py needs it for counting
    user["phone"] = phone
    return user

def save_user(phone, name=None, province=None, language=None, plan=None, plan_expires=None):
    today = datetime.datetime.now().strftime("%Y-%m-%d")
    month = datetime.datetime.now().strftime("%Y-%m")
    conn = sqlite3.connect(DB)
    c = conn.cursor()
    c.execute("INSERT OR IGNORE INTO users (phone, created_at, last_reset, last_month_reset) VALUES (?, ?, ?, ?)", (phone, str(datetime.datetime.now()), today, month))
    if name:
        c.execute("UPDATE users SET name=? WHERE phone=?", (name, phone))
    if province:
        c.execute("UPDATE users SET province=? WHERE phone=?", (province, phone))
    if language:
        c.execute("UPDATE users SET language=? WHERE phone=?", (language, phone))
    if plan:
        c.execute("UPDATE users SET plan=? WHERE phone=?", (plan, phone))
    if plan_expires:
        c.execute("UPDATE users SET plan_expires=? WHERE phone=?", (plan_expires, phone))
    c.execute("UPDATE users SET last_seen=? WHERE phone=?", (str(datetime.datetime.now()), phone))
    conn.commit()
    conn.close()

def save_chat(phone, role, message):
    conn = sqlite3.connect(DB)
    c = conn.cursor()
    c.execute("INSERT INTO chats (phone, role, message, timestamp) VALUES (?, ?, ?, ?)", (phone, role, message[:1000], str(datetime.datetime.now())))
    c.execute("DELETE FROM chats WHERE phone=? AND id NOT IN (SELECT id FROM chats WHERE phone=? ORDER BY id DESC LIMIT 20)", (phone, phone))
    conn.commit()
    conn.close()

def get_history(phone, limit=5):
    conn = sqlite3.connect(DB)
    c = conn.cursor()
    c.execute("SELECT role, message FROM chats WHERE phone=? ORDER BY id DESC LIMIT ?", (phone, limit))
    rows = c.fetchall()
    conn.close()
    return list(reversed(rows))

def increment_questions(phone, is_code=False):
    # IMPORTANT: Question counting is now done ONLY in brain.py check_and_use()
    # - Text + Voice + Upload share ONE total: ZERO 5/day, PRO 50/month, BUSINESS 150/month
    # - Voice trial 1/day + Upload trial 1/day for ZERO
    # If we also counted here, 1 question would use 2. So here we ONLY count CODE.
    # This keeps pricing.py check_code_limit() (2 free code per day) working.
    if not is_code:
        return
    today = datetime.datetime.now().strftime("%Y-%m-%d")
    month = datetime.datetime.now().strftime("%Y-%m")
    conn = sqlite3.connect(DB)
    c = conn.cursor()
    c.execute("SELECT last_reset, last_month_reset, questions_today, code_today, questions_this_month FROM users WHERE phone=?", (phone,))
    row = c.fetchone()
    if not row:
        conn.close()
        return
    last_reset, last_month_reset, q_today, c_today, q_month = row
    q_today = q_today or 0
    c_today = c_today or 0
    q_month = q_month or 0
    if last_reset != today:
        c_today = 0
    c_today = c_today + 1
    c.execute("UPDATE users SET code_today=?, last_reset=?, last_month_reset=? WHERE phone=?", (c_today, today, month, phone))
    conn.commit()
    conn.close()

def create_code(plan):
    from pricing import generate_code
    code = generate_code(plan)
    conn = sqlite3.connect(DB)
    c = conn.cursor()
    c.execute("INSERT INTO codes (code, plan, created_at) VALUES (?, ?, ?)", (code, plan, str(datetime.datetime.now())))
    conn.commit()
    conn.close()
    return code

def upgrade_user(phone, code):
    conn = sqlite3.connect(DB)
    c = conn.cursor()
    c.execute("SELECT plan FROM codes WHERE code=? AND used_by IS NULL", (code,))
    row = c.fetchone()
    if not row:
        conn.close()
        return False, None
    plan = row[0]
    month = datetime.datetime.now().strftime("%Y-%m")
    expires = (datetime.datetime.now() + datetime.timedelta(days=30)).isoformat()
    c.execute("UPDATE codes SET used_by=? WHERE code=?", (phone, code))
    c.execute("UPDATE users SET plan=?, plan_expires=?, questions_today=0, code_today=0, questions_this_month=0, last_month_reset=? WHERE phone=?", (plan, expires, month, phone))
    conn.commit()
    conn.close()
    return True, plan

def forget_user(phone):
    conn = sqlite3.connect(DB)
    c = conn.cursor()
    c.execute("DELETE FROM users WHERE phone=?", (phone,))
    c.execute("DELETE FROM chats WHERE phone=?", (phone,))
    conn.commit()
    conn.close()
    # Also delete brain.py usage - otherwise Questions left would stay used after Forget me
    try:
        if os.path.exists(USAGE_FILE):
            with open(USAGE_FILE, "r") as f:
                data = json.load(f)
            key = _hash_phone(phone)
            if key in data:
                del data[key]
                with open(USAGE_FILE, "w") as f:
                    json.dump(data, f)
    except Exception as e:
        print(f"Forget usage clear failed: {e}")
    return "Done. I forgot you, as requested. Type Hi to start again."

init_memory()
