import os, sqlite3, json, re
from datetime import datetime
from email.message import EmailMessage
import smtplib
import requests
import pandas as pd
import streamlit as st

st.set_page_config(page_title="AI Freelance Client Hunter", page_icon="🎯", layout="wide")
DB = "client_hunter.db"
COUNTRIES = ["United States", "United Kingdom", "Canada", "Australia"]

def connect():
    c = sqlite3.connect(DB, check_same_thread=False)
    c.row_factory = sqlite3.Row
    return c

def init():
    with connect() as c:
        c.execute("""CREATE TABLE IF NOT EXISTS leads (
            id INTEGER PRIMARY KEY AUTOINCREMENT, business_name TEXT NOT NULL,
            contact_name TEXT DEFAULT '', industry TEXT DEFAULT '', country TEXT DEFAULT '',
            city TEXT DEFAULT '', website_url TEXT DEFAULT '', business_email TEXT DEFAULT '',
            linkedin_url TEXT DEFAULT '', source_url TEXT DEFAULT '', audit TEXT DEFAULT '',
            opportunity TEXT DEFAULT '', score INTEGER DEFAULT 0, email_subject TEXT DEFAULT '',
            email_message TEXT DEFAULT '', linkedin_message TEXT DEFAULT '',
            approval TEXT DEFAULT 'Draft', email_status TEXT DEFAULT 'Not sent',
            opt_out INTEGER DEFAULT 0, created_at TEXT DEFAULT '')""")

def rows():
    with connect() as c:
        return pd.read_sql_query("SELECT * FROM leads ORDER BY id DESC", c)

def get_lead(i):
    with connect() as c:
        r = c.execute("SELECT * FROM leads WHERE id=?", (i,)).fetchone()
        return dict(r) if r else None

def update(i, **kw):
    if not kw: return
    cols = ", ".join(f"{k}=?" for k in kw)
    with connect() as c:
        c.execute(f"UPDATE leads SET {cols} WHERE id=?", (*kw.values(), i))

def add(d):
    with connect() as c:
        c.execute("""INSERT INTO leads (business_name,contact_name,industry,country,city,
            website_url,business_email,linkedin_url,source_url,created_at)
            VALUES (?,?,?,?,?,?,?,?,?,?)""",
            (d["business_name"], d.get("contact_name",""), d.get("industry",""),
             d.get("country",""), d.get("city",""), d.get("website_url",""),
             d.get("business_email",""), d.get("linkedin_url",""), d.get("source_url",""),
             datetime.utcnow().isoformat()))

def inspect_site(url):
    if not url: return "No website URL supplied; website existence has not been verified."
    if not url.startswith(("http://","https://")): url = "https://" + url
    try:
        r = requests.get(url, timeout=12, headers={"User-Agent":"ClientHunter/1.0"})
        title = re.search(r"<title[^>]*>(.*?)</title>", r.text, re.I|re.S)
        desc = re.search(r'<meta[^>]+name=["\']description["\'][^>]+content=["\'](.*?)["\']', r.text, re.I|re.S)
        return f"HTTP {r.status_code}; page title: {title.group(1).strip() if title else 'not found'}; meta description: {desc.group(1).strip() if desc else 'not found'}"
    except Exception as e:
        return f"Website fetch failed: {e}"

def ask_local_ai(prompt):
    base = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434").rstrip("/")
    model = os.getenv("OLLAMA_MODEL", "qwen2.5:3b")
    try:
        r = requests.post(base + "/api/chat", json={
            "model": model, "stream": False,
            "messages":[{"role":"system","content":"You are a cautious B2B sales research assistant. Never invent facts. Return valid JSON only."},
                        {"role":"user","content":prompt}],
            "format":"json", "options":{"temperature":0.25}
        }, timeout=240)
        r.raise_for_status()
        return r.json().get("message",{}).get("content",""), ""
    except Exception as e:
        return "", str(e)

def make_drafts(lead, audit):
    prompt = f"""Create honest, personalized outreach for this prospect. Return JSON keys:
score (0-100), opportunity, email_subject, email_message, linkedin_message.
Business data: {json.dumps(lead)}
Public homepage check: {audit}
Services: website development/redesign, landing pages, AI chatbots, lead capture and workflow automation.
Never claim a website is missing unless verified. Do not invent a person's name, company facts, pain points, or results.
Email should be short, respectful, specific to known evidence, and include a low-pressure question."""
    raw, err = ask_local_ai(prompt)
    if raw:
        try:
            data = json.loads(re.sub(r"^\`\`\`(?:json)?|\`\`\`$", "", raw.strip(), flags=re.M))
            return data, ""
        except Exception:
            return {}, "The model response was not valid JSON. Try again or edit drafts manually."
    return {}, "Local AI is unavailable: " + err

init()
st.title("🎯 AI Freelance Client Hunter")
st.caption("Prospect CRM • Website checks • AI outreach drafts • Human approval")
st.info("Target markets: USA, UK, Canada and Australia. Every outreach message requires your approval.")
df = rows()
a,b,c = st.columns(3)
a.metric("Prospects", len(df))
b.metric("Awaiting review", int((df.approval == "Pending").sum()) if len(df) else 0)
c.metric("Emails sent", int((df.email_status == "Sent").sum()) if len(df) else 0)

tab1, tab2, tab3, tab4 = st.tabs(["Leads", "Add / Import", "Research & Draft", "Approval & Sending"])
with tab1:
    if len(df):
        st.dataframe(df[["id","business_name","country","industry","website_url","score","approval","email_status"]], use_container_width=True, hide_index=True)
        st.download_button("Export leads CSV", df.to_csv(index=False).encode(), "client_hunter_leads.csv", "text/csv")
    else: st.write("No leads yet. Add a prospect or import a CSV.")
with tab2:
    with st.form("lead_form"):
        x,y = st.columns(2)
        name = x.text_input("Business name *")
        person = y.text_input("Contact name")
        industry = x.text_input("Industry")
        country = y.selectbox("Country", COUNTRIES)
        city = x.text_input("City")
        website = y.text_input("Website URL")
        email = x.text_input("Public business email")
        linkedin = y.text_input("LinkedIn URL")
        source = st.text_input("Source URL")
        submit = st.form_submit_button("Add prospect")
    if submit:
        if name.strip():
            add(dict(business_name=name.strip(), contact_name=person, industry=industry, country=country,
                     city=city, website_url=website, business_email=email, linkedin_url=linkedin, source_url=source))
            st.success("Prospect added."); st.rerun()
        else: st.error("Business name is required.")
    st.divider()
    upload = st.file_uploader("Import CSV", type=["csv"])
    st.caption("Required column: business_name. Optional: contact_name, industry, country, city, website_url, business_email, linkedin_url, source_url.")
    if upload and st.button("Import CSV now"):
        data = pd.read_csv(upload).fillna("")
        if "business_name" not in data.columns: st.error("CSV must include business_name.")
        else:
            for _, r in data.iterrows():
                if str(r.get("business_name","")).strip():
                    add({k:str(r.get(k,"")) for k in ["business_name","contact_name","industry","country","city","website_url","business_email","linkedin_url","source_url"]})
            st.success("CSV imported."); st.rerun()
with tab3:
    if len(df):
        opts = {f"#{r.id} — {r.business_name} ({r.country})": int(r.id) for r in df.itertuples()}
        selected = st.selectbox("Select prospect", list(opts))
        lid = opts[selected]
        lead = get_lead(lid)
        if st.button("Inspect website and generate AI drafts", type="primary"):
            audit = inspect_site(lead["website_url"])
            result, err = make_drafts(lead, audit)
            if result:
                update(lid, audit=audit, opportunity=result.get("opportunity",""),
                       score=max(0,min(100,int(result.get("score",0)))),
                       email_subject=result.get("email_subject",""),
                       email_message=result.get("email_message",""),
                       linkedin_message=result.get("linkedin_message",""), approval="Pending")
                st.success("Drafts generated. Review them in Approval & Sending."); st.rerun()
            else: st.error(err)
        st.write("**Latest website check:**", lead.get("audit") or "Not checked yet.")
        st.write("**Opportunity:**", lead.get("opportunity") or "Not assessed yet.")
    else: st.info("Add leads first.")
with tab4:
    pending = rows()
    pending = pending[pending.approval.isin(["Pending","Draft"])] if len(pending) else pending
    if pending.empty: st.success("No drafts awaiting review.")
    for _, r in pending.iterrows():
        lead = get_lead(int(r.id))
        with st.expander(f"#{lead['id']} — {lead['business_name']} | score {lead['score']}"):
            st.write(lead["opportunity"])
            subj = st.text_input("Email subject", lead["email_subject"], key=f"s{lead['id']}")
            body = st.text_area("Email message", lead["email_message"], height=160, key=f"e{lead['id']}")
            li = st.text_area("LinkedIn message (manual send)", lead["linkedin_message"], height=110, key=f"l{lead['id']}")
            p,q = st.columns(2)
            if p.button("Save edits (still pending)", key=f"save{lead['id']}"):
                update(lead["id"], email_subject=subj, email_message=body, linkedin_message=li, approval="Pending")
                st.success("Saved. Approval is still required."); st.rerun()
            if q.button("Approve drafts", key=f"approve{lead['id']}", type="primary"):
                update(lead["id"], email_subject=subj, email_message=body, linkedin_message=li, approval="Approved")
                st.success("Approved."); st.rerun()
            if st.button("Reject drafts", key=f"reject{lead['id']}"):
                update(lead["id"], approval="Rejected"); st.rerun()
    st.divider()
    st.subheader("Send an approved email")
    all_df = rows()
    approved = all_df[(all_df.approval == "Approved") & (all_df.email_status != "Sent") & (all_df.opt_out == 0)] if len(all_df) else all_df
    if len(approved):
        mapping = {f"#{r.id} — {r.business_name} → {r.business_email}": int(r.id) for r in approved.itertuples()}
        chosen = st.selectbox("Approved email", list(mapping))
        if st.button("Send this approved email"):
            l = get_lead(mapping[chosen])
            required = ["SMTP_HOST","SMTP_PORT","SMTP_USER","SMTP_PASSWORD","FROM_EMAIL"]
            missing = [k for k in required if not os.getenv(k)]
            if missing: st.error("Configure Streamlit secrets/environment variables: " + ", ".join(missing))
            elif not l["business_email"] or "@" not in l["business_email"]: st.error("Recipient email is missing or invalid.")
            else:
                msg = EmailMessage(); msg["Subject"] = l["email_subject"]; msg["From"] = os.getenv("FROM_EMAIL"); msg["To"] = l["business_email"]; msg.set_content(l["email_message"])
                try:
                    port = int(os.getenv("SMTP_PORT","587"))
                    if port == 465:
                        with smtplib.SMTP_SSL(os.getenv("SMTP_HOST"),port,timeout=20) as s: s.login(os.getenv("SMTP_USER"),os.getenv("SMTP_PASSWORD")); s.send_message(msg)
                    else:
                        with smtplib.SMTP(os.getenv("SMTP_HOST"),port,timeout=20) as s: s.starttls(); s.login(os.getenv("SMTP_USER"),os.getenv("SMTP_PASSWORD")); s.send_message(msg)
                    update(l["id"], email_status="Sent"); st.success("Email sent."); st.rerun()
                except Exception as e: st.error("Email sending failed: " + str(e))
    else: st.caption("No eligible approved emails. Approve a draft and add a recipient email first.")
    st.caption("LinkedIn messages are drafts only; send them manually. This app does not scrape LinkedIn or automate LinkedIn messaging.")

with st.expander("Deployment and local AI notes"):
    st.markdown("""
    **Streamlit Community Cloud:** the dashboard and CRM deploy remotely. The SQLite database on Community Cloud is not guaranteed to persist across restarts; use a managed database for production.

    **Local Ollama:** Streamlit Cloud cannot reach Ollama running on your own computer at localhost. To use AI in the cloud, configure a securely reachable remote Ollama endpoint or replace the model connection with a hosted AI provider. Never expose Ollama publicly without authentication and network protections.

    **Secrets:** add credentials in Streamlit Cloud → App → Settings → Secrets. Never commit API keys or SMTP passwords to GitHub.

    Follow applicable privacy, direct-marketing, anti-spam and platform rules in each target country. Verify prospect details and all generated claims before contacting anyone.
    """)
