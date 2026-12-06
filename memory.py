# memory.py - Anorld Memory v2.1 - POPIA + Pricing + CODE GATE
import sqlite3, datetime
DB = "anorld_memory.db"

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
        last_reset TEXT,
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
        c.execute("ALTER TABLE users ADD COLUMN code_today INTEGER DEFAULT 0")
    except:
        pass
    conn.commit(); conn.close()

def get_user(phone):
    conn = sqlite3.connect(DB); c = conn.cursor()
    c.execute("SELECT * FROM users WHERE phone=?", (phone,)); row = c.fetchone(); conn.close()
    if row:
        return {"phone": row[0], "name": row[1], "province": row[2], "language": row[3], "plan": row[4] or "ZERO", "plan_expires": row[5], "questions_today": row[6] or 0, "code_today": row[7] or 0, "last_reset": row[8]}
    return None

def save_user(phone, name=None, province=None, language=None):
    conn = sqlite3.connect(DB); c = conn.cursor()
    c.execute("INSERT OR IGNORE INTO users (phone, created_at, last_reset) VALUES (?, ?, ?)", (phone, str(datetime.datetime.now()), datetime.datetime.now().strftime("%Y-%m-%d")))
    if name: c.execute("UPDATE users SET name=? WHERE phone=?", (name, phone))
    if province: c.execute("UPDATE users SET province=? WHERE phone=?", (province, phone))
    if language: c.execute("UPDATE users SET language=? WHERE phone=?", (language, phone))
    c.execute("UPDATE users SET last_seen=? WHERE phone=?", (str(datetime.datetime.now()), phone))
    conn.commit(); conn.close()

def save_chat(phone, role, message):
    conn = sqlite3.connect(DB); c = conn.cursor()
    c.execute("INSERT INTO chats (phone, role, message, timestamp) VALUES (?, ?, ?, ?)", (phone, role, message[:1000], str(datetime.datetime.now())))
    c.execute("DELETE FROM chats WHERE phone=? AND id NOT IN (SELECT id FROM chats WHERE phone=? ORDER BY id DESC LIMIT 20)", (phone, phone))
    conn.commit(); conn.close()

def get_history(phone, limit=5):
    conn = sqlite3.connect(DB); c = conn.cursor()
    c.execute("SELECT role, message FROM chats WHERE phone=? ORDER BY id DESC LIMIT ?", (phone, limit))
    rows = c.fetchall(); conn.close()
    return list(reversed(rows))

def increment_questions(phone, is_code=False):
    today = datetime.datetime.now().strftime("%Y-%m-%d")
    conn = sqlite3.connect(DB); c = conn.cursor()
    c.execute("SELECT last_reset, questions_today, code_today FROM users WHERE phone=?", (phone,))
    row = c.fetchone()
    if row and row[0] != today:
        c.execute("UPDATE users SET questions_today=1, code_today=?, last_reset=? WHERE phone=?", (1 if is_code else 0, today, phone))
    else:
        c.execute("UPDATE users SET questions_today = COALESCE(questions_today,0)+1 WHERE phone=?", (phone,))
        if is_code:
            c.execute("UPDATE users SET code_today = COALESCE(code_today,0)+1 WHERE phone=?", (phone,))
    conn.commit(); conn.close()

def create_code(plan):
    from pricing import generate_code
    code = generate_code(plan)
    conn = sqlite3.connect(DB); c = conn.cursor()
    c.execute("INSERT INTO codes (code, plan, created_at) VALUES (?, ?, ?)", (code, plan, str(datetime.datetime.now())))
    conn.commit(); conn.close()
    return code

def upgrade_user(phone, code):
    conn = sqlite3.connect(DB); c = conn.cursor()
    c.execute("SELECT plan FROM codes WHERE code=? AND used_by IS NULL", (code,))
    row = c.fetchone()
    if not row:
        conn.close()
        return False, None
    plan = row[0]
    expires = (datetime.datetime.now() + datetime.timedelta(days=30)).isoformat()
    c.execute("UPDATE codes SET used_by=? WHERE code=?", (phone, code))
    c.execute("UPDATE users SET plan=?, plan_expires=?, questions_today=0, code_today=0 WHERE phone=?", (plan, expires, phone))
    conn.commit(); conn.close()
    return True, plan

def forget_user(phone):
    conn = sqlite3.connect(DB); c = conn.cursor()
    c.execute("DELETE FROM users WHERE phone=?", (phone,))
    c.execute("DELETE FROM chats WHERE phone=?", (phone,))
    conn.commit(); conn.close()
    return "Done. I forgot you, as requested. Hasta la vista, baby. Type Hi to start again."

init_memory() 
