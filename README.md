# AI Internship Hunter

A Streamlit application for internship search planning, resume creation, resume matching, cover letters, application tracking and interview preparation.

## Run locally
```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Enter your own AI provider credentials in the sidebar.

## Deploy
Push this folder to GitHub and deploy app.py through Streamlit Community Cloud.

Add no API keys to GitHub. Configure secrets only through Streamlit settings if you later add server-side credentials.

## Limitations
Search planning is AI-generated, not live vacancy verification. The tracker is session-based; export CSV to preserve records. Applications are not submitted automatically.
