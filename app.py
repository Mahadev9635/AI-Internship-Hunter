import streamlit as st
import requests
import pandas as pd
import io
import json

st.set_page_config(page_title="AI Internship Hunter", page_icon="🎯", layout="wide")

st.title("🎯 AI Internship Hunter")
st.caption("Find opportunities. Build your resume. Prepare applications.")

if "applications" not in st.session_state:
    st.session_state.applications = []

with st.sidebar:
    st.header("⚙️ AI Settings")
    provider = st.selectbox("Provider", ["Groq", "OpenAI", "Gemini", "OpenRouter", "DeepSeek", "Mistral", "Claude", "Custom OpenAI Compatible"])

    defaults = {
        "Groq": ("https://api.groq.com/openai/v1", "llama-3.3-70b-versatile"),
        "OpenAI": ("https://api.openai.com/v1", "gpt-4o-mini"),
        "Gemini": ("", "gemini-2.5-flash"),
        "OpenRouter": ("https://openrouter.ai/api/v1", "openai/gpt-4o-mini"),
        "DeepSeek": ("https://api.deepseek.com/v1", "deepseek-chat"),
        "Mistral": ("https://api.mistral.ai/v1", "mistral-small-latest"),
        "Claude": ("", "claude-sonnet-4-20250514"),
        "Custom OpenAI Compatible": ("", "")
    }

    base_default, model_default = defaults[provider]
    api_key = st.text_input("Your API Key", type="password")
    model = st.text_input("Model", model_default)
    base_url = st.text_input("API Base URL", base_default)

    st.divider()
    st.caption("Use your own provider API key. Never share it or upload it to GitHub.")

def ai(prompt, system="You are an expert internship and career assistant. Be accurate and never invent facts."):
    if not api_key:
        st.error("Please enter your AI API key in the sidebar.")
        return None
    try:
        if provider == "Gemini":
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
            r = requests.post(url, params={"key": api_key}, json={
                "system_instruction": {"parts": [{"text": system}]},
                "contents": [{"parts": [{"text": prompt}]}]
            }, timeout=60)
            r.raise_for_status()
            return r.json()["candidates"][0]["content"]["parts"][0]["text"]

        if provider == "Claude":
            r = requests.post("https://api.anthropic.com/v1/messages", headers={
                "x-api-key": api_key,
                "anthropic-version": "2023-06-01",
                "content-type": "application/json"
            }, json={
                "model": model,
                "max_tokens": 1800,
                "system": system,
                "messages": [{"role": "user", "content": prompt}]
            }, timeout=60)
            r.raise_for_status()
            return "\n".join(x["text"] for x in r.json()["content"] if x["type"] == "text")

        if not base_url.strip():
            st.error("Enter the API Base URL.")
            return None

        r = requests.post(base_url.rstrip("/") + "/chat/completions",
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            json={"model": model, "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": prompt}
            ], "temperature": 0.4}, timeout=60)
        r.raise_for_status()
        return r.json()["choices"][0]["message"]["content"]

    except requests.exceptions.HTTPError:
        st.error(f"API error {r.status_code}: {r.text[:1000]}")
    except Exception as e:
        st.error(f"Connection or response error: {e}")
    return None

def show_download(text, filename):
    st.download_button("⬇️ Download", text, filename, mime="text/plain")

tabs = st.tabs([
    "🔎 Find Internships",
    "📄 Resume Builder",
    "🎯 Resume Matcher",
    "✉️ Cover Letter",
    "📋 Applications",
    "🎤 Interview Prep"
])

# 1. Internship search assistant
with tabs[0]:
    st.header("Find Internship Opportunities")
    col1, col2 = st.columns(2)
    with col1:
        role = st.text_input("Desired Role", "Python Developer")
        skills = st.text_input("Skills", "Python, AI, Machine Learning")
        location = st.selectbox("Search Region", ["India", "International", "Both"])
    with col2:
        work = st.selectbox("Work Mode", ["Remote", "On-site", "Hybrid", "Any"])
        duration = st.selectbox("Duration", ["1 month", "2-3 months", "3-6 months", "6+ months", "Any"])
        experience = st.selectbox("Experience", ["Beginner", "Student", "Intermediate"])

    if st.button("Generate Internship Search Plan", type="primary"):
        prompt = f"""
        Help me find real internship opportunities.
        Role: {role}; Skills: {skills}; Region: {location};
        Mode: {work}; Duration: {duration}; Level: {experience}.
        Give:
        1. Target job titles.
        2. Search queries for Google and job portals.
        3. Relevant platforms and their official URLs.
        4. Keywords and filters.
        5. A weekly application strategy.
        Clearly distinguish suggested searches from verified live vacancies.
        Never invent vacancy listings or application links.
        """
        with st.spinner("Preparing your search plan..."):
            result = ai(prompt)
        if result:
            st.markdown(result)
            show_download(result, "internship_search_plan.txt")

    st.info("This version generates search plans, not verified live job listings. You must open job portals to confirm vacancies.")

# 2. Resume builder
with tabs[1]:
    st.header("AI Resume Builder")
    name = st.text_input("Full Name")
    email = st.text_input("Email")
    phone = st.text_input("Phone")
    city = st.text_input("City / Country")
    degree = st.text_input("Degree and College")
    grad = st.text_input("Graduation Year")
    objective = st.text_area("Career Objective / Target Role")
    resume_skills = st.text_area("Your Skills")
    projects = st.text_area("Your Projects and Achievements")
    education = st.text_area("Education Details")
    experience_text = st.text_area("Experience / Volunteering (if any)")

    if st.button("Build My Resume", type="primary"):
        if not name or not objective:
            st.warning("Name and target role are required.")
        else:
            prompt = f"""
            Create a clean, ATS-friendly one-page resume in Markdown.
            Use only these facts. Never invent experience, qualifications,
            dates, contact details or achievements.
            Name: {name}
            Email: {email}
            Phone: {phone}
            Location: {city}
            Education: {degree}, {grad}. {education}
            Target: {objective}
            Skills: {resume_skills}
            Projects: {projects}
            Experience: {experience_text}
            Use placeholders for missing details. Make it professional.
            """
            with st.spinner("Creating your resume..."):
                result = ai(prompt, "You are a professional ATS resume writer.")
            if result:
                st.markdown(result)
                show_download(result, "my_resume.md")

# 3. Resume matcher
with tabs[2]:
    st.header("Resume and Internship Matcher")
    resume = st.text_area("Paste your resume", height=200)
    job = st.text_area("Paste internship description", height=200)

    if st.button("Analyze Match"):
        if resume and job:
            prompt = f"""
            Compare this resume with this internship description.
            RESUME: {resume}
            JOB: {job}
            Give an estimated match score with clear reasoning,
            matching skills, missing skills, improvement suggestions,
            and interview preparation topics. Do not claim the score
            is an actual employer ATS score.
            """
            with st.spinner("Analyzing match..."):
                result = ai(prompt)
            if result:
                st.markdown(result)
                show_download(result, "resume_match.txt")
        else:
            st.warning("Paste both resume and job description.")

# 4. Cover letter
with tabs[3]:
    st.header("Cover Letter Generator")
    company = st.text_input("Company Name")
    job_title = st.text_input("Internship Role")
    motivation = st.text_area("Why do you want this internship?")
    relevant = st.text_area("Your relevant skills and projects")

    if st.button("Generate Cover Letter"):
        if company and job_title:
            prompt = f"""
            Write a professional, personalized internship cover letter.
            Company: {company}
            Role: {job_title}
            Motivation: {motivation}
            Actual skills/projects: {relevant}
            Do not invent experience or achievements.
            Use placeholders for unknown facts.
            """
            with st.spinner("Writing cover letter..."):
                result = ai(prompt)
            if result:
                st.markdown(result)
                show_download(result, "cover_letter.txt")
        else:
            st.warning("Enter company and role.")

# 5. Application tracker
with tabs[4]:
    st.header("Application Tracker")
    with st.form("application_form"):
        company_name = st.text_input("Company")
        applied_role = st.text_input("Role")
        application_link = st.text_input("Application URL")
        status = st.selectbox("Status", ["Interested", "Applied", "Assessment", "Interview", "Selected", "Rejected"])
        notes = st.text_area("Notes")
        submitted = st.form_submit_button("Save Application")

    if submitted:
        st.session_state.applications.append({
            "Company": company_name,
            "Role": applied_role,
            "URL": application_link,
            "Status": status,
            "Notes": notes
        })
        st.success("Application saved in this session.")

    if st.session_state.applications:
        df = pd.DataFrame(st.session_state.applications)
        st.dataframe(df, use_container_width=True)
        st.download_button(
            "Download Application Tracker CSV",
            df.to_csv(index=False).encode("utf-8"),
            "applications.csv",
            "text/csv"
        )
    else:
        st.info("No applications tracked yet. Add your first application above.")

    st.caption("Tracker data currently lasts for this browser session. Download the CSV to keep a copy.")

# 6. Interview preparation
with tabs[5]:
    st.header("AI Interview Coach")
    interview_role = st.text_input("Interview Role")
    interview_skills = st.text_area("Skills / Topics")
    difficulty = st.selectbox("Difficulty", ["Beginner", "Intermediate", "Advanced"])
    if st.button("Generate Interview Questions"):
        if interview_role:
            prompt = f"""
            Prepare 10 internship interview questions for {interview_role}.
            Skills: {interview_skills}. Level: {difficulty}.
            Include technical, HR and project questions, plus suggested
            answer frameworks. Do not fabricate the candidate's experience.
            """
            with st.spinner("Preparing interview practice..."):
                result = ai(prompt)
            if result:
                st.markdown(result)
                show_download(result, "interview_prep.txt")
        else:
            st.warning("Enter an interview role.")

st.divider()
st.caption("AI Internship Hunter | Review all AI-generated content before applying.")
