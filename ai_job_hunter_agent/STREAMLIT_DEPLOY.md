# Deploy the Streamlit version

1. Commit `streamlit_app.py` and the root-level `requirements.txt` to the GitHub repository.
2. In Streamlit Community Cloud, select the repository and branch containing these files.
3. Set **Main file path** to `streamlit_app.py` (exactly; repository root).
4. Click **Deploy**.

This Streamlit app is a standalone dashboard. It does not run the existing FastAPI/React frontend. It supports PDF resume text extraction, manual job entry, keyword-match estimates, duplicate URL prevention, approve/reject, mark-applied, and CSV export.

Important: Streamlit Community Cloud local storage is not guaranteed to persist across app restarts/redeployments. For durable records, configure a hosted database before relying on it for long-term tracking. The current version does not automatically discover jobs from LinkedIn/Naukri or submit applications.
