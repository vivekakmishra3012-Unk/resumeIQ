# ResumeIQ — AI-Powered Resume Analyser & ATS Optimizer

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-3.0%2B-000000?logo=flask&logoColor=white)
![Gemini](https://img.shields.io/badge/Google%20Gemini-2.5%20Flash-4285F4?logo=googlegemini&logoColor=white)
![PDFPlumber](https://img.shields.io/badge/PDF%20Parsing-pdfplumber-6C63FF)
![Frontend](https://img.shields.io/badge/Frontend-HTML%20%7C%20CSS%20%7C%20JS-FF6B9D)

**ResumeIQ** is a full-stack AI-powered resume analysis platform built with **Flask**, **Google Gemini 2.5 Flash**, and a sleek dark-themed **HTML / CSS / JavaScript** frontend. Upload your PDF resume to get an instant ATS score, section-by-section diagnostics, missing keyword insights, and role/company-targeted rewrite recommendations.

---

## Table of Contents

- [Features](#features)
- [Pages & User Flow](#pages--user-flow)
- [Tech Stack](#tech-stack)
- [Project Structure](#project-structure)
- [Getting Started](#getting-started)
- [API Reference](#api-reference)
- [How It Works](#how-it-works)
- [Security & Production Notes](#security--production-notes)
- [Limitations](#limitations)
- [Author](#author)

---

## Features

- **Quick ATS Analysis (`/api/analyse-basic`)**
  - Upload any text-based PDF resume (up to 10 MB)
  - Generates an **ATS Score (0–100)** and **Letter Grade** (e.g., `B+`)
  - Detailed overview, key strengths, and quick wins
  - **Section-by-Section Scores** (`contact_info`, `summary`, `experience`, `skills`, `education`, `formatting`)
  - **Critical Issues** with section, problem, exact fix, and impact level (`high` / `medium` / `low`)
  - Highlights **formatting issues**, **missing sections**, and **missing keywords**

- **Targeted Role & Company Analysis (`/api/analyse-targeted`)**
  - Tailors your resume for a specific **Job Role**, **Company**, and optional **Experience Level**
  - Provides **Targeted ATS Score**, **Match Percentage**, and **Projected Score After Changes**
  - Generates **Company Insights** (culture, hiring style, and key candidate traits)
  - Compares **What Matches** vs. **Critical Gaps**
  - Gives prioritized, word-for-word **Targeted Changes** (`critical` / `high` / `medium`)
  - Recommends **keywords to add**, **skills to highlight**, **skills to acquire**, and **cover letter tips**

- **Built-in User Authentication**
  - Account registration, login, logout, and session persistence via Flask sessions
  - Protected analysis endpoints using `@login_required`
  - Lightweight JSON file store (`users.json`) — no external database setup required

- **Robust PDF & AI Output Processing**
  - Multi-page PDF text extraction using `pdfplumber` with page markers
  - Resilient JSON sanitizer (`clean_and_parse_json`) that handles markdown fences, comments, trailing commas, Python booleans, and single quotes from LLM responses

- **Modern Dark UI**
  - Custom animated landing page with starfield canvas and glassmorphic navbar
  - Split-panel Sign In / Sign Up authentication interface
  - Interactive analysis dashboard with modern typography (`Syne` + `DM Sans`) and smooth visual feedback

---

## Pages & User Flow

| Route | File | Description |
|-------|------|-------------|
| `GET /` | `static/home.html` | Animated landing page introducing ResumeIQ |
| `GET /auth` | `static/index.html` | User Sign In & Registration portal |
| `GET /app` | `static/app.html` | Main ResumeIQ dashboard (Quick & Targeted Analysis) |

---

## Tech Stack

| Layer | Technology |
|-------|------------|
| **Backend** | Python, Flask 3.0+ |
| **AI Model** | Google Gemini 2.5 Flash (`generativelanguage.googleapis.com`) |
| **PDF Extraction** | `pdfplumber` |
| **HTTP Client** | `requests` |
| **Auth / Storage** | Flask Sessions, SHA-256 hashing, JSON file store (`users.json`) |
| **Frontend** | Vanilla HTML5, CSS3, JavaScript (`Syne` & `DM Sans` fonts) |

---

## Project Structure

```text
resumeIQ/
├── README.md                          # Repository documentation
└── ResumeIQ_v4_Final/
    └── resumeiq/
        ├── app.py                     # Flask server, auth routes, PDF & Gemini API logic
        ├── requirements.txt           # Python dependencies
        ├── users.json                 # Local user store (created/updated on register)
        └── static/
            ├── home.html              # Landing page (/)
            ├── index.html             # Sign In / Sign Up page (/auth)
            └── app.html               # Main analysis dashboard (/app)
```

---

## Getting Started

### Prerequisites

- **Python 3.10+** installed
- A **Google AI Studio API key** (free tier available at [aistudio.google.com](https://aistudio.google.com/))

### 1. Clone the Repository

```bash
git clone https://github.com/vivekakmishra3012-Unk/resumeIQ.git
cd resumeIQ/ResumeIQ_v4_Final/resumeiq
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure Your Gemini API Key

Open `app.py` and replace the placeholder with your Google AI Studio API key:

```python
GEMINI_API_KEY = "YOUR_GOOGLE_AI_STUDIO_API_KEY"
```

### 4. Run the Application

```bash
python app.py
```

### 5. Open in Your Browser

Visit **[http://localhost:5000](http://localhost:5000)**, create an account at `/auth`, and start analyzing your resume on `/app`!

---

## API Reference

### Authentication Endpoints

| Method | Endpoint | Body (JSON) | Description |
|--------|----------|-------------|-------------|
| `POST` | `/api/register` | `{ "name", "email", "password" }` | Creates a new account (min 6-char password) and starts a session |
| `POST` | `/api/login` | `{ "email", "password" }` | Authenticates an existing user and starts a session |
| `POST` | `/api/logout` | — | Clears the current user session |
| `GET` | `/api/me` | — | Returns `{ "logged_in": true/false, "user": ... }` |

### Analysis Endpoints *(Require Authentication)*

#### `POST /api/analyse-basic`
Performs a general ATS audit of an uploaded PDF resume.

- **Content-Type:** `multipart/form-data`
- **Form Fields:**
  - `resume` *(required)* — PDF file (max 10 MB, text-based)
- **Response (JSON):** `ats_score`, `score_grade`, `overview`, `strengths`, `critical_issues`, `formatting_issues`, `missing_sections`, `keywords_missing`, `quick_wins`, `section_scores`, `resume_text`

#### `POST /api/analyse-targeted`
Performs a role- and company-specific resume evaluation.

- **Content-Type:** `multipart/form-data`
- **Form Fields:**
  - `resume` *(required)* — PDF file (max 10 MB, text-based)
  - `job_role` *(required)* — e.g. `"Senior Backend Engineer"`
  - `company` *(required)* — e.g. `"Google"`
  - `experience` *(optional)* — e.g. `"3 years in Python development"`
- **Response (JSON):** `targeted_ats_score`, `match_percentage`, `company_insights`, `resume_match_analysis`, `targeted_changes`, `keywords_to_add`, `skills_to_highlight`, `skills_to_acquire`, `cover_letter_tips`, `projected_score_after_changes`, `overall_recommendation`, `job_role`, `company`

---

## How It Works

```text
PDF Resume Upload
       │
       ▼
pdfplumber Text Extraction (multi-page)
       │
       ▼
Structured Prompt Engineering (Basic / Targeted)
       │
       ▼
Google Gemini 2.5 Flash API (JSON mode, temp=0.1)
       │
       ▼
JSON Sanitizer & Parser (clean_and_parse_json)
       │
       ▼
Interactive Dashboard Visualization (app.html)
```

---

## Security & Production Notes

Before deploying ResumeIQ publicly, consider the following hardening steps:

- **Environment Variables:** Store `GEMINI_API_KEY` and `app.secret_key` in environment variables (e.g., via `.env` and `python-dotenv`) rather than hardcoding them in `app.py`.
- **User Data:** Do not commit `users.json` containing real user records to public repositories. Add `users.json` to `.gitignore` and use a proper database (e.g., PostgreSQL or SQLite) in production.
- **Password Hashing:** Replace unsalted SHA-256 with a salted adaptive hashing algorithm such as `werkzeug.security.generate_password_hash` / `bcrypt`.
- **Debug Mode:** Run with `debug=False` behind a production WSGI server like `gunicorn` when deploying.

---

## Limitations

- Works best with **text-based PDFs**; scanned image-only PDFs cannot be parsed without OCR.
- Maximum upload file size is **10 MB**.
- Analysis quality and availability depend on your Google Gemini API quota.

---

## Author

Built by **Vivek Mishra** — [@vivekakmishra3012-Unk](https://github.com/vivekakmishra3012-Unk)
