# AI Freelance Client Hunter

A Streamlit application for managing freelance web-development and AI-integration prospects.

## Features
- Lead CRM with manual entry and CSV import/export
- Public homepage metadata check
- AI-generated email and LinkedIn drafts through an Ollama-compatible endpoint
- Human review, edit, approve, or reject workflow
- Email sending only after explicit approval and SMTP configuration
- LinkedIn messages remain manual drafts

## Deploy on Streamlit Community Cloud
1. In Streamlit Community Cloud, choose **New app**.
2. Select repository `meherhaxor-svg/hello-world`.
3. Select branch `main`.
4. Set main file path to `app.py`.
5. Click **Deploy**.

## Local run
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

## AI configuration
By default, the app connects to Ollama at `http://localhost:11434` using model `qwen2.5:3b`. This works when the app and Ollama run on the same computer.

**Important:** Streamlit Community Cloud is remote and cannot access Ollama on your personal computer's localhost. Cloud AI requires a secure remote model endpoint or a hosted AI provider. Configure `OLLAMA_BASE_URL` and `OLLAMA_MODEL` in Streamlit secrets/environment if using a remote compatible endpoint. Do not expose an unauthenticated Ollama server to the public internet.

## Streamlit secrets
Add SMTP credentials only in Streamlit Cloud → App settings → Secrets, never in this repository. Supported variables: `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `FROM_EMAIL`. Optional AI variables: `OLLAMA_BASE_URL`, `OLLAMA_MODEL`.

## Important limitations
- No automated prospect discovery is included; add leads manually or by CSV.
- No LinkedIn scraping or automated LinkedIn messaging.
- Website inspection is a basic homepage fetch, not a full SEO/security/performance audit.
- Community Cloud local filesystem/SQLite storage is not a reliable production database. Use managed persistent storage for long-term use.
- Check applicable privacy, anti-spam, and direct-marketing rules. Verify AI-generated claims before outreach.
