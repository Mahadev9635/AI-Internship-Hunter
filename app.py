import streamlit as st
import requests, sqlite3, pandas as pd, json, io, re
from pathlib import Path
from datetime import datetime
from urllib.parse import quote

st.set_page_config(page_title="AI Internship Hunter", page_icon="🎯", layout="wide")

DB = Path(__file__).with_name("internships.db")

def init_db():
    with sqlite3.connect(DB) as con:
        con.execute("""CREATE TABLE IF NOT EXISTS applications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company TEXT, role TEXT, location TEXT, url TEXT,
            status TEXT, notes TEXT, created TEXT)""")

init_db()

st.markdown("""
<style>
.stApp {background:#0b1020}
.block-container {max-width:1200px;padding-top:2rem}
[data-testid="stMetric"] {background:#151e34;padding:16px;border-radius:12px}
</style>
""", unsafe_allow_html=True)

st.title("🎯 AI Internship Hunter")
st.caption("Discover opportunities • Build your resume • Track applications")

with st.sidebar:
    st.header("⚙️ AI Configuration")
    provider = st.selectbox("AI Provider", [
        "Groq", "Gemini", "OpenAI", "OpenRouter",
        "DeepSeek", "Mistral", "Custom OpenAI Compatible"
    ])
    defaults = {
        "Groq": ("https://api.groq.com/openai/v1", "llama-3.3-70b-versatile"),
        "Gemini": ("", "gemini-3.5-flash-lite"),
        "OpenAI": ("https://api.openai.com/v1", "gpt-4o-mini"),
        "OpenRouter": ("https://openrouter.ai/api/v1", "openai/gpt-4o-mini"),
        "DeepSeek": ("https://api.deepseek.com/v1", "deepseek-chat"),
        "Mistral": ("https://api.mistral.ai/v1", "mistral-small-latest"),
        "Custom OpenAI Compatible": ("", "")
    }
    base_default, model_default = defaults[provider]
    api_key = st.text_input("Your API Key", type="password")
    model = st.text_input("Model", model_default)
    base_url = st.text_input("API Base URL", base_default)
    st.caption("Your API key stays in this session. Never commit it to GitHub.")

def ai(prompt, system="You are a professional internship and career assistant. Never invent facts."):
    if not api_key:
        st.error("Enter your API key in the sidebar.")
        return None
    try:
        if provider == "Gemini":
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
            r = requests.post(url, params={"key": api_key}, json={
                "system_instruction": {"parts":[{"text":system}]},
                "contents":[{"parts":[{"text":prompt}]}]
            }, timeout=60)
            r.raise_for_status()
            return r.json()["candidates"][0]["content"]["parts"][0]["text"]

        r = requests.post(base_url.rstrip("/") + "/chat/completions",
            headers={"Authorization":f"Bearer {api_key}",
                     "Content-Type":"application/json"},
            json={"model":model,"messages":[
                {"role":"system","content":system},
                {"role":"user","content":prompt}
            ],"temperature":0.4},timeout=60)
        r.raise_for_status()
        return r.json()["choices"][0]["message"]["content"]
    except Exception as e:
        st.error(f"AI API error: {e}")
        return None

def save_application(company, role, location, url, status, notes=""):
    with sqlite3.connect(DB) as con:
        con.execute("""INSERT INTO applications
        (company,role,location,url,status,notes,created)
        VALUES (?,?,?,?,?,?,?)""",
        (company,role,location,url,status,notes,datetime.now().isoformat(timespec="seconds")))

def get_applications():
    with sqlite3.connect(DB) as con:
        return pd.read_sql_query("SELECT * FROM applications ORDER BY id DESC",con)

def fetch_jobs(keyword, region):
    jobs = []
    errors = []
    try:
        data = requests.get(
            "https://www.arbeitnow.com/api/job-board-api",
            params={"search":keyword},timeout=20).json()
        for j in data.get("data",[]):
            loc = str(j.get("location",""))
            title = str(j.get("title",""))
            if "intern" not in title.lower() and "intern" not in str(j.get("description","")).lower():
                continue
            is_india = "india" in loc.lower()
            if region == "India" and not is_india:
                continue
            if region == "International" and is_india:
                continue
            jobs.append({
                "Company":j.get("company_name","Not specified"),
                "Role":title,
                "Location":loc or "Not specified",
                "Source":"Arbeitnow",
                "URL":j.get("url",""),
                "Date":j.get("created_at","")
            })
    except Exception as e:
        errors.append("Arbeitnow: " + str(e))

    try:
        data = requests.get(
            "https://remotive.com/api/remote-jobs",
            params={"search":keyword+" internship"},timeout=20).json()
        for j in data.get("jobs",[]):
            loc = str(j.get("candidate_required_location","Remote"))
            if region == "India" and "india" not in loc.lower():
                continue
            if region == "International" and "india" in loc.lower():
                continue
            jobs.append({
                "Company":j.get("company_name","Not specified"),
                "Role":j.get("title",""),
                "Location":loc,
                "Source":"Remotive",
                "URL":j.get("url",""),
                "Date":j.get("publication_date","")
            })
    except Exception as e:
        errors.append("Remotive: " + str(e))

    unique = {}
    for j in jobs:
        if j["URL"]:
            unique[j["URL"]] = j
    return list(unique.values()), errors

tabs = st.tabs([
    "🔎 Find Internships", "📄 Resume Builder", "🎯 Resume Matcher",
    "✉️ Cover Letter", "📋 Application Tracker", "🎤 Interview Coach"
])

with tabs[0]:
    st.header("Live Internship Discovery")
    c1,c2 = st.columns(2)
    with c1:
        role = st.text_input("Desired role", "Python Developer")
        skills = st.text_input("Your skills", "Python, AI, Machine Learning")
    with c2:
        region = st.selectbox("Region",["India","International","Both"])
        workmode = st.selectbox("Work mode",["Any","Remote","Hybrid","On-site"])
    if st.button("🔍 Search Internships",type="primary"):
        regions = ["India","International"] if region == "Both" else [region]
        all_jobs = []
        with st.spinner("Searching public job feeds..."):
            for rg in regions:
                found, errs = fetch_jobs(role,rg)
                all_jobs.extend(found)
        st.session_state["jobs"] = all_jobs
        if not all_jobs:
            st.warning("No matching listings found in these feeds. Try another keyword or search region.")
        else:
            st.success(f"Found {len(all_jobs)} listings. Check the original job page before applying.")

    jobs = st.session_state.get("jobs",[])
    if jobs:
        df = pd.DataFrame(jobs)
        if workmode != "Any":
            df = df[df["Role"].str.contains("remote",case=False,na=False)] if workmode == "Remote" else df
        st.dataframe(df[["Company","Role","Location","Source","Date"]],use_container_width=True)
        for i,j in enumerate(jobs):
            with st.expander(f"{j['Role']} — {j['Company']}"):
                st.write("Location:",j["Location"])
                st.write("Source:",j["Source"])
                st.link_button("Open original listing",j["URL"])
                if st.button("Add to tracker",key=f"addjob{i}"):
                    save_application(j["Company"],j["Role"],j["Location"],j["URL"],"Interested")
                    st.success("Added to application tracker.")

    st.caption("Listings come from public job feeds and are not employer-verified. Availability may change.")

with tabs[1]:
    st.header("AI Resume Builder")
    with st.form("resume_form"):
        name = st.text_input("Full name")
        email = st.text_input("Email")
        phone = st.text_input("Phone")
        city = st.text_input("City / Country")
        degree = st.text_input("Degree and college")
        graduation = st.text_input("Graduation year")
        target = st.text_input("Target internship role")
        resume_skills = st.text_area("Skills")
        projects = st.text_area("Projects and achievements")
        education = st.text_area("Education details")
        experience = st.text_area("Experience / volunteering")
        build = st.form_submit_button("✨ Generate ATS Resume")
    if build:
        if not name or not target:
            st.warning("Name and target role are required.")
        else:
            prompt = f"""Create a professional ATS-friendly one-page resume in Markdown.
Use only the supplied facts. Never invent qualifications, dates or achievements.
Name: {name}; Email: {email}; Phone: {phone}; Location: {city}
Degree: {degree}; Graduation: {graduation}; Education: {education}
Target: {target}; Skills: {resume_skills}; Projects: {projects}
Experience: {experience}. Use placeholders for missing details."""
            with st.spinner("Building resume..."):
                result = ai(prompt,"You are an expert ATS resume writer.")
            if result:
                st.session_state["resume"] = result
    resume_text = st.session_state.get("resume","")
    if resume_text:
        st.markdown(resume_text)
        st.download_button("Download Markdown Resume",resume_text,"resume.md")
        try:
            from reportlab.lib.pagesizes import letter
            from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
            from reportlab.lib.styles import getSampleStyleSheet
            from reportlab.lib.units import inch
            from xml.sax.saxutils import escape
            buffer = io.BytesIO()
            doc = SimpleDocTemplate(buffer,pagesize=letter)
            styles = getSampleStyleSheet()
            story = []
            for line in resume_text.splitlines():
                safe = escape(line.strip())
                if safe:
                    story.append(Paragraph(safe,styles["Normal"]))
                    story.append(Spacer(1,5))
            doc.build(story)
            st.download_button("Download PDF Resume",buffer.getvalue(),"resume.pdf","application/pdf")
        except Exception as e:
            st.info("PDF export unavailable: " + str(e))
        try:
            from docx import Document
            docx = Document()
            for line in resume_text.splitlines():
                docx.add_paragraph(line)
            b = io.BytesIO()
            docx.save(b)
            st.download_button("Download DOCX Resume",b.getvalue(),"resume.docx")
        except Exception as e:
            st.info("DOCX export unavailable: " + str(e))

with tabs[2]:
    st.header("Resume vs Internship Matcher")
    resume_input = st.text_area("Paste resume",height=180)
    job_input = st.text_area("Paste internship description",height=180)
    if st.button("Analyze Resume Match"):
        if resume_input and job_input:
            with st.spinner("Analyzing..."):
                result = ai(f"""Compare this resume and internship description.
Give estimated match score, matching skills, missing skills, improvements
and interview topics. Do not claim this is an employer ATS score.
RESUME:\n{resume_input}\nJOB:\n{job_input}""")
            if result:
                st.markdown(result)
                st.download_button("Download analysis",result,"resume_match.txt")
        else:
            st.warning("Paste both resume and job description.")

with tabs[3]:
    st.header("Cover Letter Generator")
    company = st.text_input("Company name")
    job_title = st.text_input("Internship role")
    motivation = st.text_area("Why do you want this internship?")
    relevant = st.text_area("Your relevant skills and projects")
    if st.button("Generate Cover Letter"):
        if company and job_title:
            result = ai(f"""Write a professional personalized cover letter.
Company: {company}; Role: {job_title}; Motivation: {motivation}
Skills/projects: {relevant}. Never invent achievements. Use placeholders
for missing facts.""")
            if result:
                st.markdown(result)
                st.download_button("Download letter",result,"cover_letter.txt")
        else:
            st.warning("Enter company and role.")

with tabs[4]:
    st.header("Application Tracker")
    st.caption("Applications are saved in a local SQLite database.")
    with st.form("manual_application"):
        company_name = st.text_input("Company")
        applied_role = st.text_input("Role")
        app_location = st.text_input("Location")
        app_url = st.text_input("Application URL")
        status = st.selectbox("Status",["Interested","Approved to apply","Applied","Assessment","Interview","Selected","Rejected"])
        notes = st.text_area("Notes")
        submitted = st.form_submit_button("Save Application")
    if submitted:
        if company_name and applied_role:
            save_application(company_name,applied_role,app_location,app_url,status,notes)
            st.success("Saved.")
        else:
            st.warning("Company and role are required.")

    df = get_applications()
    if not df.empty:
        st.dataframe(df,use_container_width=True)
        st.download_button("Download Tracker CSV",df.to_csv(index=False).encode("utf-8"),"applications.csv","text/csv")
        st.subheader("Approval before applying")
        options = {f"{r['company']} — {r['role']} (ID {r['id']})":r for _,r in df.iterrows()}
        chosen = st.selectbox("Select application",list(options.keys()))
        item = options[chosen]
        st.write("Original application URL:",item["url"] or "Not provided")
        approved = st.checkbox("I reviewed this opportunity and approve proceeding to the employer's application page.")
        if st.button("Confirm approval and open application"):
            if not approved:
                st.warning("Approval checkbox is required.")
            elif item["url"] and str(item["url"]).startswith(("https://","http://")):
                with sqlite3.connect(DB) as con:
                    con.execute("UPDATE applications SET status='Approved to apply' WHERE id=?",(int(item["id"]),))
                st.link_button("Continue to employer application page",item["url"])
                st.info("You must review and submit the application yourself. This app does not auto-submit.")
            else:
                st.warning("No valid application URL is saved.")
    else:
        st.info("No applications yet.")

with tabs[5]:
    st.header("AI Interview Coach")
    interview_role = st.text_input("Interview role")
    interview_skills = st.text_area("Skills / topics")
    difficulty = st.selectbox("Difficulty",["Beginner","Intermediate","Advanced"])
    if st.button("Generate Interview Practice"):
        if interview_role:
            result = ai(f"Prepare 10 {difficulty} internship interview questions for {interview_role}. Topics: {interview_skills}. Include technical, HR, project questions and answer frameworks.")
            if result:
                st.markdown(result)
                st.download_button("Download interview prep",result,"interview_prep.txt")
        else:
            st.warning("Enter an interview role.")

st.divider()
st.caption("AI Internship Hunter • Verify opportunities and review all AI-generated content before applying.")
