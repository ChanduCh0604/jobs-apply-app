# AI Job Hunter Agent MVP

Local-first starter for daily job discovery, resume matching, human approval and application logs.

## Run backend
cd backend
python -m venv .venv
.venv\\Scripts\\activate  # Windows
pip install -r requirements.txt
uvicorn app.main:app --reload

API docs: http://127.0.0.1:8000/docs

## Run frontend
cd frontend
npm install
npm run dev

## MySQL
Set DATABASE_URL to mysql+pymysql://user:password@localhost:3306/job_hunter.
Without it, SQLite is used for local development.

## Workflow
1. Upload a text-based PDF resume.
2. Add job details and the job description (from a permitted source or job alert).
3. Review the preliminary keyword match score.
4. Approve or reject each job.
5. After applying on the employer/platform website, select Mark as applied.

LinkedIn and Naukri access must follow their terms. This starter does not scrape logged-in pages,
bypass CAPTCHA, or submit applications automatically. Use permitted feeds/APIs, job-alert
emails/exports, public career pages where allowed, or manually add job links.

The current matching algorithm is a transparent keyword baseline, not a guaranteed ATS score.


## Configured job-search profile
- Roles: Java Developer, Spring Boot Developer, Full Stack Developer, Software Engineer,
  Backend Developer, Graduate Engineer Trainee, Associate Software Engineer
- Locations: Hyderabad, Bangalore, Remote
- Experience: Fresher / 0 years
- Daily discovery target: 50 relevant listings
- Approval: required before every application
- Platforms targeted: LinkedIn and Naukri

The profile is exposed at `GET /api/config`. Live platform discovery is not enabled in this
starter; connect only permitted APIs, job-alert feeds, exports, or other allowed sources.
