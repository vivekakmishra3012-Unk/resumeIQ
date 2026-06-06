import os
import re
import json
import uuid
import hashlib
import pdfplumber
import requests
from datetime import datetime
from flask import (
    Flask, request, jsonify, send_from_directory,
    session, redirect, url_for
)

app = Flask(__name__, static_folder="static")
app.secret_key = "resumeiq-super-secret-key-2025"
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024  # 10MB

# ── ⚙️  PUT YOUR GOOGLE AI STUDIO KEY HERE ────────────────────────────────────
GEMINI_API_KEY = "GEMINI API KEY"
# ─────────────────────────────────────────────────────────────────────────────

GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent"
ALLOWED_EXTENSIONS = {"pdf"}

# ── Simple file-based user store (no database needed) ────────────────────────
USERS_FILE = "users.json"

def load_users():
    if not os.path.exists(USERS_FILE):
        return {}
    with open(USERS_FILE, "r") as f:
        return json.load(f)

def save_users(users):
    with open(USERS_FILE, "w") as f:
        json.dump(users, f, indent=2)

def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

def login_required(f):
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user" not in session:
            return jsonify({"error": "Not authenticated"}), 401
        return f(*args, **kwargs)
    return decorated

# ── PDF + Gemini helpers ──────────────────────────────────────────────────────

def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS

def extract_text_from_pdf(file_stream):
    text_pages = []
    with pdfplumber.open(file_stream) as pdf:
        for i, page in enumerate(pdf.pages):
            t = page.extract_text()
            if t:
                text_pages.append(f"[Page {i+1}]\n{t}")
    return "\n\n".join(text_pages)

def call_gemini(system_prompt, user_prompt):
    url = f"{GEMINI_URL}?key={GEMINI_API_KEY}"
    body = {
        "system_instruction": {"parts": [{"text": system_prompt}]},
        "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
        "generationConfig": {
            "temperature": 0.1,
            "maxOutputTokens": 8192,
            "responseMimeType": "application/json"
        }
    }
    resp = requests.post(url, headers={"Content-Type": "application/json"}, json=body, timeout=120)
    if resp.status_code != 200:
        try:
            msg = resp.json().get("error", {}).get("message", "Gemini API Error")
        except Exception:
            msg = f"Gemini API error: HTTP {resp.status_code}"
        raise ValueError(msg)
    data = resp.json()
    try:
        return data["candidates"][0]["content"]["parts"][0]["text"].strip()
    except (KeyError, IndexError):
        raise ValueError("Unexpected Gemini API response structure.")

def clean_and_parse_json(raw):
    text = raw.strip()
    text = re.sub(r'^```(?:json)?\s*', '', text, flags=re.MULTILINE)
    text = re.sub(r'\s*```$', '', text, flags=re.MULTILINE)
    text = text.strip()
    start = text.find('{')
    end = text.rfind('}')
    if start != -1 and end != -1 and end > start:
        text = text[start:end+1]
    text = re.sub(r'//[^\n]*', '', text)
    text = re.sub(r'/\*.*?\*/', '', text, flags=re.DOTALL)
    text = re.sub(r',\s*([}\]])', r'\1', text)
    text = re.sub(r'\bTrue\b', 'true', text)
    text = re.sub(r'\bFalse\b', 'false', text)
    text = re.sub(r'\bNone\b', 'null', text)
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        fixed = re.sub(r"(?<![\\])'", '"', text)
        fixed = re.sub(r',\s*([}\]])', r'\1', fixed)
        return json.loads(fixed)

# ── Auth Routes ───────────────────────────────────────────────────────────────

@app.route("/api/register", methods=["POST"])
def register():
    data = request.get_json()
    name = data.get("name", "").strip()
    email = data.get("email", "").strip().lower()
    password = data.get("password", "").strip()

    if not name or not email or not password:
        return jsonify({"error": "All fields are required."}), 400
    if len(password) < 6:
        return jsonify({"error": "Password must be at least 6 characters."}), 400

    users = load_users()
    if email in users:
        return jsonify({"error": "An account with this email already exists."}), 400

    users[email] = {
        "id": str(uuid.uuid4()),
        "name": name,
        "email": email,
        "password": hash_password(password),
        "created_at": datetime.now().isoformat()
    }
    save_users(users)
    session["user"] = {"name": name, "email": email}
    return jsonify({"success": True, "name": name})

@app.route("/api/login", methods=["POST"])
def login():
    data = request.get_json()
    email = data.get("email", "").strip().lower()
    password = data.get("password", "").strip()

    if not email or not password:
        return jsonify({"error": "Email and password are required."}), 400

    users = load_users()
    user = users.get(email)
    if not user or user["password"] != hash_password(password):
        return jsonify({"error": "Invalid email or password."}), 401

    session["user"] = {"name": user["name"], "email": email}
    return jsonify({"success": True, "name": user["name"]})

@app.route("/api/logout", methods=["POST"])
def logout():
    session.clear()
    return jsonify({"success": True})

@app.route("/api/me")
def me():
    if "user" in session:
        return jsonify({"logged_in": True, "user": session["user"]})
    return jsonify({"logged_in": False})

# ── Analysis Routes ───────────────────────────────────────────────────────────

@app.route("/api/analyse-basic", methods=["POST"])
@login_required
def analyse_basic():
    if "resume" not in request.files:
        return jsonify({"error": "No resume file uploaded."}), 400
    file = request.files["resume"]
    if not file or not allowed_file(file.filename):
        return jsonify({"error": "Please upload a valid PDF file."}), 400

    try:
        resume_text = extract_text_from_pdf(file.stream)
    except Exception as e:
        return jsonify({"error": f"Could not read PDF: {str(e)}"}), 400

    if not resume_text.strip():
        return jsonify({"error": "Could not extract text. Use a non-scanned PDF."}), 400

    system = (
        "You are an expert ATS resume analyst and career coach. "
        "Return ONLY a single valid JSON object. "
        "No markdown, no code fences, no comments, no trailing commas, no text outside JSON."
    )
    prompt = f"""Analyse the resume below. Return a single valid JSON object with EXACTLY this structure.
No trailing commas. No comments. No extra text. Pure JSON only.

{{
  "ats_score": 72,
  "score_grade": "B+",
  "overview": "Your 2-3 sentence assessment here.",
  "strengths": ["strength one", "strength two", "strength three"],
  "critical_issues": [
    {{
      "section": "Section Name",
      "issue": "What is specifically wrong",
      "fix": "Exactly what to change or add",
      "impact": "high"
    }}
  ],
  "formatting_issues": ["formatting problem one", "formatting problem two"],
  "missing_sections": ["Missing Section Name"],
  "keywords_missing": ["keyword1", "keyword2", "keyword3", "keyword4", "keyword5"],
  "quick_wins": ["quick win one", "quick win two", "quick win three"],
  "section_scores": {{
    "contact_info": 8,
    "summary": 5,
    "experience": 7,
    "skills": 6,
    "education": 9,
    "formatting": 7
  }}
}}

Replace all example values with real analysis. impact must be "high", "medium", or "low".

RESUME:
{resume_text}

RETURN ONLY THE JSON OBJECT. NOTHING ELSE."""

    raw = ""
    try:
        raw = call_gemini(system, prompt)
        data = clean_and_parse_json(raw)
        data["resume_text"] = resume_text[:3000]
        return jsonify(data)
    except json.JSONDecodeError as e:
        return jsonify({"error": f"AI returned invalid JSON: {e}", "raw": raw[:600]}), 500
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        return jsonify({"error": f"Analysis failed: {str(e)}"}), 500


@app.route("/api/analyse-targeted", methods=["POST"])
@login_required
def analyse_targeted():
    job_role = request.form.get("job_role", "").strip()
    company = request.form.get("company", "").strip()
    experience = request.form.get("experience", "").strip()

    if not job_role or not company:
        return jsonify({"error": "Job role and company name are required."}), 400
    if "resume" not in request.files:
        return jsonify({"error": "No resume file uploaded."}), 400

    file = request.files["resume"]
    if not file or not allowed_file(file.filename):
        return jsonify({"error": "Please upload a valid PDF file."}), 400

    try:
        resume_text = extract_text_from_pdf(file.stream)
    except Exception as e:
        return jsonify({"error": f"Could not read PDF: {str(e)}"}), 400

    if not resume_text.strip():
        return jsonify({"error": "Could not extract text. Use a non-scanned PDF."}), 400

    system = (
        "You are a world-class career strategist with deep knowledge of how top companies hire. "
        "Return ONLY a single valid JSON object. "
        "No markdown, no code fences, no comments, no trailing commas, no text outside JSON."
    )
    prompt = f"""Analyse this resume for a job application at {company} for the {job_role} role.

Target Company: {company}
Target Role: {job_role}
Candidate Experience: {experience or "Not specified"}

Return a single valid JSON object with EXACTLY this structure.
No trailing commas. No comments. No extra text. Pure JSON only.

{{
  "targeted_ats_score": 65,
  "match_percentage": 58,
  "company_insights": {{
    "culture": "Detailed description of what {company} values in employees",
    "hiring_style": "How {company} evaluates {job_role} candidates",
    "key_traits": ["trait one", "trait two", "trait three"]
  }},
  "resume_match_analysis": {{
    "what_matches": ["specific match point one", "specific match point two"],
    "critical_gaps": ["gap one", "gap two", "gap three"]
  }},
  "targeted_changes": [
    {{
      "section": "Section Name",
      "current_problem": "What is currently wrong or missing",
      "exact_change": "Word-for-word what to write as replacement",
      "reason": "Why this matters specifically for {company} and {job_role}",
      "priority": "critical"
    }}
  ],
  "keywords_to_add": ["keyword1", "keyword2", "keyword3", "keyword4", "keyword5", "keyword6"],
  "skills_to_highlight": ["skill one", "skill two", "skill three"],
  "skills_to_acquire": ["skill to learn one", "skill to learn two"],
  "cover_letter_tips": ["tip one specific to {company}", "tip two"],
  "projected_score_after_changes": 85,
  "overall_recommendation": "2-3 sentence strategic advice for getting into {company} as {job_role}."
}}

Replace all example values with real specific analysis.
priority must be "critical", "high", or "medium".

RESUME:
{resume_text}

RETURN ONLY THE JSON OBJECT. NOTHING ELSE."""

    raw = ""
    try:
        raw = call_gemini(system, prompt)
        data = clean_and_parse_json(raw)
        data["job_role"] = job_role
        data["company"] = company
        return jsonify(data)
    except json.JSONDecodeError as e:
        return jsonify({"error": f"AI returned invalid JSON: {e}", "raw": raw[:600]}), 500
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        return jsonify({"error": f"Targeted analysis failed: {str(e)}"}), 500


# ── Static pages ──────────────────────────────────────────────────────────────

@app.route("/")
def home():
    return send_from_directory("static", "home.html")

@app.route("/auth")
def auth_page():
    return send_from_directory("static", "index.html")

@app.route("/app")
def main_app():
    return send_from_directory("static", "app.html")

if __name__ == "__main__":
    os.makedirs("static", exist_ok=True)
    print("\n✅  ResumeIQ is running!")
    print("👉  Open: http://localhost:5000\n")
    app.run(debug=True, port=5000)
