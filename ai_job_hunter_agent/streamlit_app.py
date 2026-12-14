import re
import sqlite3
from datetime import datetime
from io import BytesIO
from pathlib import Path

import fitz
import pandas as pd
import streamlit as st

APP_DIR = Path(__file__).resolve().parent
DB_PATH = APP_DIR / "job_hunter_streamlit.db"
PREFERRED_ROLES = [
    "Java Developer", "Spring Boot Developer", "Full Stack Developer",
    "Software Engineer", "Backend Developer", "Graduate Engineer Trainee",
    "Associate Software Engineer",
]
PREFERRED_LOCATIONS = ["Hyderabad", "Bangalore", "Remote"]

st.set_page_config(page_title="AI Job Hunter", page_icon="🎯", layout="wide")


def connect():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with connect() as conn:
        conn.execute("""CREATE TABLE IF NOT EXISTS profile (
            id INTEGER PRIMARY KEY CHECK (id = 1), resume_name TEXT, resume_text TEXT,
            updated_at TEXT)""")
        conn.execute("""CREATE TABLE IF NOT EXISTS jobs (
            id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL, company TEXT,
            location TEXT, source TEXT, url TEXT UNIQUE NOT NULL, description TEXT,
            match_score REAL, match_reason TEXT, status TEXT DEFAULT 'PENDING_REVIEW',
            discovered_at TEXT, reviewed_at TEXT)""")


def get_resume():
    with connect() as conn:
        row = conn.execute("SELECT * FROM profile WHERE id=1").fetchone()
    return row


def score_match(resume_text, description):
    stop = {"and", "the", "for", "with", "you", "are", "will", "our", "your", "this", "that", "from", "have", "has", "years", "year", "job", "role", "work", "using", "their", "required", "preferred", "experience"}
    def terms(value):
        return {w for w in re.findall(r"[a-zA-Z][a-zA-Z0-9+#.]{1,}", (value or "").lower()) if len(w) > 2 and w not in stop}
    a, b = terms(resume_text), terms(description)
    if not a or not b:
        return 0.0, "Insufficient resume or job-description text."
    common = sorted(a & b)
    return round(min(100, len(common) / len(b) * 180), 1), "Shared keywords: " + (", ".join(common[:15]) if common else "none detected")


init_db()
st.title("🎯 AI Job Hunter Agent")
st.caption("Resume-based job tracking with manual listings and approval before every application.")

with st.sidebar:
    st.header("Your job preferences")
    st.write("**Roles**")
    for role in PREFERRED_ROLES:
        st.write(f"• {role}")
    st.write("**Locations**")
    st.write("Hyderabad · Bangalore · Remote")
    st.write("**Experience:** Fresher / 0 years")
    st.write("**Daily target:** 50 listings")
    st.info("Every application requires your approval. This app does not automatically log in to LinkedIn/Naukri or submit applications.")

resume = get_resume()
with st.expander("1. Upload or update your resume", expanded=not bool(resume)):
    uploaded = st.file_uploader("Choose your resume (PDF)", type=["pdf"])
    if st.button("Save resume", disabled=uploaded is None):
        try:
            pdf = fitz.open(stream=uploaded.getvalue(), filetype="pdf")
            extracted = "\n".join(page.get_text() for page in pdf).strip()
            if not extracted:
                st.error("No selectable text was found. Please upload a text-based PDF.")
            else:
                with connect() as conn:
                    conn.execute("INSERT OR REPLACE INTO profile (id, resume_name, resume_text, updated_at) VALUES (1, ?, ?, ?)",
                                 (uploaded.name, extracted, datetime.utcnow().isoformat()))
                st.success(f"Saved {uploaded.name}; extracted {len(extracted)} characters.")
                st.rerun()
        except Exception as exc:
            st.error(f"Could not read this PDF: {exc}")
    if resume:
        st.caption(f"Current resume: {resume['resume_name']} · Updated: {resume['updated_at']}")

st.divider()
st.subheader("2. Add a job listing")
with st.form("add_job_form", clear_on_submit=True):
    c1, c2 = st.columns(2)
    title = c1.text_input("Job title *", placeholder="Java Developer")
    company = c2.text_input("Company", placeholder="Company name")
    c3, c4 = st.columns(2)
    location = c3.selectbox("Location", PREFERRED_LOCATIONS + ["Other / Not specified"])
    source = c4.selectbox("Found on", ["LinkedIn", "Naukri", "Company careers page", "Referral", "Other"])
    url = st.text_input("Job URL *", placeholder="https://...")
    description = st.text_area("Job description", height=180, placeholder="Paste the job description here...")
    submitted = st.form_submit_button("Add job and calculate match", type="primary")
    if submitted:
        if not title.strip() or not url.strip():
            st.error("Job title and job URL are required.")
        elif not url.lower().startswith(("https://", "http://")):
            st.error("Enter a valid URL beginning with http:// or https://")
        else:
            current_resume = get_resume()
            match, reason = score_match(current_resume["resume_text"] if current_resume else "", description)
            try:
                with connect() as conn:
                    conn.execute("""INSERT INTO jobs
                        (title, company, location, source, url, description, match_score, match_reason, status, discovered_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'PENDING_REVIEW', ?)""",
                        (title.strip(), company.strip() or "Unknown", location, source, url.strip(), description, match, reason, datetime.utcnow().isoformat()))
                st.success(f"Job added. Resume keyword match: {match}%")
                st.rerun()
            except sqlite3.IntegrityError:
                st.warning("This job URL is already in your tracker.")

st.divider()
st.subheader("3. Review and track jobs")
with connect() as conn:
    jobs_df = pd.read_sql_query("SELECT * FROM jobs ORDER BY match_score DESC, discovered_at DESC", conn)

if jobs_df.empty:
    st.info("No jobs yet. Upload your resume and add a job listing above to get started.")
else:
    counts = jobs_df["status"].value_counts().to_dict()
    a, b, c, d, e = st.columns(5)
    a.metric("Total", len(jobs_df))
    b.metric("Pending", counts.get("PENDING_REVIEW", 0))
    c.metric("Approved", counts.get("APPROVED", 0))
    d.metric("Applied", counts.get("APPLIED", 0))
    e.metric("Rejected", counts.get("REJECTED", 0))
    filter_status = st.selectbox("Filter", ["All", "PENDING_REVIEW", "APPROVED", "APPLIED", "REJECTED"])
    view_df = jobs_df if filter_status == "All" else jobs_df[jobs_df.status == filter_status]
    for _, job in view_df.iterrows():
        with st.container(border=True):
            left, right = st.columns([5, 1])
            left.markdown(f"**{job['title']}** — {job['company']}")
            left.caption(f"{job['location']} · {job['source']} · Match: {job['match_score']}% · Status: {job['status']}")
            left.write(job["match_reason"] or "No match details")
            left.markdown(f"[Open job listing]({job['url']})")
            if job["description"]:
                with left.expander("View job description"):
                    st.write(job["description"])
            if job["status"] == "PENDING_REVIEW":
                if right.button("Approve", key=f"approve_{job['id']}", type="primary"):
                    with connect() as conn:
                        conn.execute("UPDATE jobs SET status='APPROVED', reviewed_at=? WHERE id=? AND status='PENDING_REVIEW'", (datetime.utcnow().isoformat(), int(job['id'])))
                    st.rerun()
                if right.button("Reject", key=f"reject_{job['id']}"):
                    with connect() as conn:
                        conn.execute("UPDATE jobs SET status='REJECTED', reviewed_at=? WHERE id=? AND status='PENDING_REVIEW'", (datetime.utcnow().isoformat(), int(job['id'])))
                    st.rerun()
            elif job["status"] == "APPROVED":
                if right.button("Mark applied", key=f"applied_{job['id']}"):
                    with connect() as conn:
                        conn.execute("UPDATE jobs SET status='APPLIED' WHERE id=? AND status='APPROVED'", (int(job['id']),))
                    st.rerun()
    csv = jobs_df.drop(columns=["description", "match_reason"], errors="ignore").to_csv(index=False).encode("utf-8")
    st.download_button("Download job log (CSV)", data=csv, file_name="job_log.csv", mime="text/csv")

st.caption("Note: Matching is a simple keyword-overlap estimate, not an ATS score. Job discovery is manual in this version. Streamlit Community Cloud's local filesystem may reset; use a hosted database if you need durable production storage.")
