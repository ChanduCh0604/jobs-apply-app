import os, re
from datetime import datetime
from io import BytesIO
import fitz
import pandas as pd
from fastapi import FastAPI, Depends, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from sqlalchemy import create_engine, Column, Integer, String, Text, Float, DateTime, desc
from sqlalchemy.orm import declarative_base, sessionmaker, Session

URL = os.getenv("DATABASE_URL", "sqlite:///./job_hunter.db")
engine = create_engine(URL, connect_args={"check_same_thread": False} if URL.startswith("sqlite") else {}, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
Base = declarative_base()

class Resume(Base):
    __tablename__ = "resumes"
    id = Column(Integer, primary_key=True)
    filename = Column(String(255))
    text = Column(Text)
    uploaded_at = Column(DateTime, default=datetime.utcnow)

class Job(Base):
    __tablename__ = "jobs"
    id = Column(Integer, primary_key=True)
    title = Column(String(255), nullable=False)
    company = Column(String(255), default="Unknown")
    location = Column(String(255), default="Not specified")
    source = Column(String(80), default="Manual")
    url = Column(String(1000), unique=True, nullable=False)
    description = Column(Text, default="")
    match_score = Column(Float, default=0)
    match_reason = Column(Text, default="")
    status = Column(String(40), default="PENDING_REVIEW")
    discovered_at = Column(DateTime, default=datetime.utcnow)
    reviewed_at = Column(DateTime, nullable=True)

Base.metadata.create_all(engine)
app = FastAPI(title="AI Job Hunter Agent API", version="0.1.0")
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173","http://127.0.0.1:5173"], allow_methods=["*"], allow_headers=["*"])

def db_session():
    db = SessionLocal()
    try: yield db
    finally: db.close()

def match_score(resume, description):
    stop = {"and","the","for","with","you","are","will","our","your","this","that","from","have","has","years","year","job","role","work","using","their","required","preferred","experience"}
    def terms(s):
        return {w for w in re.findall(r"[a-zA-Z][a-zA-Z0-9+#.]{1,}", (s or "").lower()) if len(w)>2 and w not in stop}
    a, b = terms(resume), terms(description)
    if not a or not b: return 0.0, "Insufficient resume or job-description text."
    common = sorted(a & b)
    score = round(min(100, len(common)/len(b)*180), 1)
    return score, "Shared keywords: " + (", ".join(common[:15]) if common else "none detected")

class JobInput(BaseModel):
    title: str
    company: str = "Unknown"
    location: str = "Not specified"
    source: str = "Manual"
    url: str
    description: str = ""


JOB_AGENT_CONFIG = {
    "preferred_roles": [
        "Java Developer",
        "Spring Boot Developer",
        "Full Stack Developer",
        "Software Engineer",
        "Backend Developer",
        "Graduate Engineer Trainee",
        "Associate Software Engineer"
    ],
    "locations": ["Hyderabad", "Bangalore", "Remote"],
    "experience_level": "Fresher / 0 years",
    "daily_discovery_target": 50,
    "application_mode": "Human approval required for every application",
    "platforms": ["LinkedIn", "Naukri"]
}

@app.get("/api/config")
def get_agent_config():
    return JOB_AGENT_CONFIG

@app.get("/api/health")
def health(): return {"status":"ok"}

@app.post("/api/resume")
async def upload_resume(file: UploadFile = File(...), db: Session = Depends(db_session)):
    if not file.filename.lower().endswith(".pdf"): raise HTTPException(400, "Upload a PDF resume.")
    try:
        doc = fitz.open(stream=await file.read(), filetype="pdf")
        extracted = "\\n".join(p.get_text() for p in doc).strip()
    except Exception as e: raise HTTPException(400, f"Could not read PDF: {e}")
    if not extracted: raise HTTPException(400, "No selectable text found in PDF.")
    db.query(Resume).delete()
    db.add(Resume(filename=file.filename, text=extracted))
    db.commit()
    return {"message":"Resume uploaded and parsed", "characters":len(extracted)}

@app.post("/api/jobs")
def add_job(data: JobInput, db: Session = Depends(db_session)):
    if db.query(Job).filter(Job.url == data.url).first(): raise HTTPException(409, "Duplicate job URL.")
    resume = db.query(Resume).order_by(desc(Resume.uploaded_at)).first()
    score, reason = match_score(resume.text if resume else "", data.description)
    job = Job(**data.model_dump(), match_score=score, match_reason=reason)
    db.add(job); db.commit(); db.refresh(job)
    return job

@app.get("/api/jobs")
def list_jobs(status: str | None = None, db: Session = Depends(db_session)):
    q = db.query(Job)
    if status: q = q.filter(Job.status == status)
    return q.order_by(desc(Job.match_score), desc(Job.discovered_at)).all()

@app.post("/api/jobs/{job_id}/review")
def review(job_id: int, decision: str, db: Session = Depends(db_session)):
    if decision not in ["APPROVED","REJECTED"]: raise HTTPException(400, "Use APPROVED or REJECTED.")
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job: raise HTTPException(404, "Job not found.")
    if job.status != "PENDING_REVIEW": raise HTTPException(409, "Already reviewed.")
    job.status, job.reviewed_at = decision, datetime.utcnow()
    db.commit()
    return {"id":job.id,"status":job.status}

@app.post("/api/jobs/{job_id}/mark-applied")
def mark_applied(job_id: int, db: Session = Depends(db_session)):
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job: raise HTTPException(404, "Job not found.")
    if job.status != "APPROVED": raise HTTPException(409, "Approve the job first.")
    job.status = "APPLIED"; db.commit()
    return {"id":job.id,"status":job.status}

@app.get("/api/stats")
def stats(db: Session = Depends(db_session)):
    rows = db.query(Job).all()
    return {"discovered":len(rows),"pending":sum(x.status=="PENDING_REVIEW" for x in rows),
            "approved":sum(x.status=="APPROVED" for x in rows),"applied":sum(x.status=="APPLIED" for x in rows),
            "rejected":sum(x.status=="REJECTED" for x in rows),"daily_target":50}

@app.get("/api/export.csv")
def export_csv(db: Session = Depends(db_session)):
    rows = [{"title":x.title,"company":x.company,"location":x.location,"source":x.source,"url":x.url,
             "match_score":x.match_score,"status":x.status,"discovered_at":x.discovered_at.isoformat()} for x in db.query(Job).all()]
    out = BytesIO(pd.DataFrame(rows).to_csv(index=False).encode("utf-8"))
    return StreamingResponse(out, media_type="text/csv", headers={"Content-Disposition":"attachment; filename=job_log.csv"})
