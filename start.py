import time
import pyautogui
import mysql.connector
import os
import json
from openai import OpenAI




import time
import pyautogui
import mysql.connector
import os
import json
from openai import OpenAI

# ============ CONFIG ============
OPENAI_KEY = os.getenv("OPENAI_API_KEY")  # safer
if not OPENAI_KEY:
    OPENAI_KEY = "sk-proj-"  # put your key here only for testing

DB_CONFIG = {
    "host": "localhost",
    "user": "root",        # adjust if you set a MySQL user/password
    "password": "",
    "database": "rpa_memory"
}

MODEL = "gpt-4o-mini"  # cheap and good enough for MVP
# ================================


# ---------- DB FUNCTIONS ----------
def db_connect():
    return mysql.connector.connect(**DB_CONFIG)

def get_pending_job():
    conn = db_connect()
    cur = conn.cursor(dictionary=True)
    cur.execute("SELECT * FROM jobs WHERE status='pending' ORDER BY id ASC LIMIT 1")
    job = cur.fetchone()
    conn.close()
    return job

def update_job_status(job_id, status):
    conn = db_connect()
    cur = conn.cursor()
    cur.execute("UPDATE jobs SET status=%s WHERE id=%s", (status, job_id))
    conn.commit()
    conn.close()

def log_action(job_id, step_name, action, result):
    conn = db_connect()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO actions (job_id, step_name, action, result) VALUES (%s,%s,%s,%s)",
        (job_id, step_name, action, result)
    )
    conn.commit()
    conn.close()
# ----------------------------------


# ---------- AI FUNCTIONS ----------
client = OpenAI(api_key=OPENAI_KEY)

def generate_cover_letter(job_desc, resume_summary):
    prompt = f"""
    Write a professional cover letter for the following job.

    Job Description:
    {job_desc}

    Candidate Summary:
    {resume_summary}
    """
    response = client.chat.completions.create(
        model=MODEL,
        messages=[{"role": "user", "content": prompt}]
    )
    return response.choices[0].message.content.strip()
# ----------------------------------


# ---------- RPA FUNCTIONS ----------
def type_in_notepad(text):
    time.sleep(5)  # give time to focus Notepad window
    pyautogui.typewrite(text, interval=0.02)
    pyautogui.press("enter")
# ----------------------------------


# ---------- MAIN FLOW ----------
if __name__ == "__main__":
    print("🔎 Fetching job from DB...")
    job = get_pending_job()

    if not job:
        print("⚠️ No pending jobs in DB.")
        exit()

    print(f"✅ Found job: {job['job_title']} at {job['company']}")

    # For MVP, hardcode resume summary
    resume_summary = "Master's in Computer Information Systems, 10+ years in Python, RPA, SQL, automation, data pipelines."

    try:
        print("✍️ Generating cover letter...")
        cover_letter = generate_cover_letter(job["description"], resume_summary)
        print("----- COVER LETTER -----")
        print(cover_letter[:300] + "...\n")  # preview

        # RPA: Type into Notepad (make sure Notepad is open + focused)
        
        print("⌨️ Switching to Notepad in 5 seconds...")
        type_in_notepad(cover_letter)

        # Log success
        log_action(job["id"], "cover_letter", "Generated + Typed in Notepad", "success")
        update_job_status(job["id"], "applied")
        print("✅ Done. Action logged and job marked as applied.")

    except Exception as e:
        log_action(job["id"], "cover_letter", "Failed", str(e))
        update_job_status(job["id"], "failed")
        print("❌ Error:", e)
