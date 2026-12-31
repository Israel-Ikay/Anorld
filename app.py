# app.py - Anorld AI v3.1 - Entry point only
# All chat/upload/voice/document logic lives in brain.py
# Admin reads same DB as brain: Neon Postgres if DATABASE_URL set
import os
import html as html_lib
from datetime import date
from flask import request, jsonify, send_from_directory

from brain import app, get_db, DB_TYPE

ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "")

@app.route("/chat.html")
def chat_page():
    return send_from_directory(".", "chat.html")

@app.route("/anorld-logo.png")
def logo():
    return send_from_directory(".", "anorld-logo.png")

def admin_ok():
    if not ADMIN_PASSWORD:
        return False
    return request.args.get("key", "") == ADMIN_PASSWORD

@app.route("/admin/download-chats")
def admin_download_chats():
    if not admin_ok():
        return "Unauthorized. Set ADMIN_PASSWORD in Render Environment.", 403
    try:
        conn = get_db()
        rows = conn.execute(
            "SELECT phone_hash, role, content, created_at FROM chats ORDER BY id DESC LIMIT 5000"
        ).fetchall()
        conn.close()
        chats = [
            {"phone_hash": r[0][:8] + "****", "role": r[1], "content": r[2], "time": r[3]}
            for r in rows
        ]
        return jsonify({"app": "Anorld AI - A product of PageIT CBC", "db": DB_TYPE, "chats": chats})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/admin")
def admin():
    if not admin_ok():
        return (
            "<!DOCTYPE html><html><head><meta name='viewport' content='width=device-width, initial-scale=1'>"
            "<title>Anorld Admin Login</title></head>"
            "<body style='font-family:Arial;background:#fff;padding:20px;color:#0E7CC4;text-align:center'>"
            "<h2>ANORLD AI - Admin</h2><p>A product of PageIT CBC</p>"
            "<form method='GET' action='/admin' style='max-width:300px;margin:auto;padding:20px;border-radius:16px;border:2px solid #0E7CC4'>"
            "<input type='password' name='key' placeholder='Enter Admin Password' style='width:100%;padding:12px;border-radius:10px;border:1px solid #0E7CC4;margin-bottom:10px;box-sizing:border-box'>"
            "<button style='width:100%;padding:12px;background:#0E7CC4;color:#fff;border:none;border-radius:12px;font-weight:bold'>Enter Dashboard</button>"
            "</form></body></html>"
        )
    today = date.today().isoformat()
    chats = []
    feedback_items = []
    db_error = ""
    try:
        conn = get_db()
        chats = conn.execute(
            "SELECT phone_hash, role, content, created_at FROM chats ORDER BY id DESC LIMIT 5000"
        ).fetchall()
        feedback_items = conn.execute(
            "SELECT feedback FROM feedback ORDER BY id DESC LIMIT 5000"
        ).fetchall()
        conn.close()
    except Exception as e:
        db_error = str(e)
        print("admin db error: " + db_error, flush=True)

    questions_today = sum(1 for c in chats if c[1] == "user" and str(c[3])[:10] == today)
    users_today = len(set(c[0] for c in chats if str(c[3])[:10] == today))
    good = sum(1 for x in feedback_items if x[0] == "good")
    bad = sum(1 for x in feedback_items if x[0] == "bad")

    preview = ""
    for phone_hash, role, content, created_at in chats[:20]:
        safe = html_lib.escape(str(content or ""))[:500]
        preview += (
            "<div style='background:#fff;padding:12px;border-radius:12px;margin-bottom:10px;border:1px solid #BFE3F7'>"
            "<b>" + html_lib.escape(str(created_at)[:16].replace("T", " ")) + " - " +
            html_lib.escape(str(phone_hash)[:8]) + "**** - " + html_lib.escape(str(role)) + "</b><br>" +
            safe + "</div>"
        )

    key = html_lib.escape(request.args.get("key", ""))
    error_html = "<p style='color:red'><b>DB ERROR:</b> " + html_lib.escape(db_error) + "</p>" if db_error else ""
    return (
        "<!DOCTYPE html><html><head><meta name='viewport' content='width=device-width, initial-scale=1'>"
        "<title>Anorld Pulse - Admin</title></head>"
        "<body style='font-family:Arial;background:#fff;padding:16px;color:#0E7CC4'>"
        "<h2>Anorld Pulse</h2>"
        "<p><b>Knows The World, Lives In South Africa</b> - A product of PageIT CBC - Today: " + today + " - DB: <b>" + DB_TYPE + "</b></p>"
        + error_html +
        "<a href='/admin/download-chats?key=" + key + "' style='display:inline-block;background:#0E7CC4;color:#fff;padding:12px 18px;border-radius:12px;text-decoration:none;font-weight:bold'>Download Chats JSON</a>"
        "<h3>TODAY</h3><p>Questions: <b>" + str(questions_today) + "</b> - Users: <b>" + str(users_today) + "</b></p>"
        "<p>Good: <b>" + str(good) + "</b> - Bad: <b>" + str(bad) + "</b> - Total messages: <b>" + str(len(chats)) + "</b></p>"
        "<hr><h3>RECENT - Last 20</h3>" + (preview if preview else "<p>No chats yet.</p>") +
        "<p style='text-align:center;font-size:12px'>Anorld AI - A product of PageIT CBC</p></body></html>"
    )

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
