<div align="center">

# BrightCart Support Assistant

**A single-company AI support desk for e-commerce teams.** It classifies customer tickets, finds answers in the company policy documents, drafts replies with a local LLM, and keeps a human agent in control of every reply.

[![CI](https://github.com/Santosh9192/Cart_Chat_Bot/actions/workflows/ci.yml/badge.svg)](https://github.com/Santosh9192/Cart_Chat_Bot/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115%2B-009688?logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=0B1F2F)
![Vite](https://img.shields.io/badge/Vite-7-646CFF?logo=vite&logoColor=white)
![Tailwind CSS](https://img.shields.io/badge/Tailwind_CSS-4-06B6D4?logo=tailwindcss&logoColor=white)
![scikit-learn](https://img.shields.io/badge/scikit--learn-TF--IDF_%2B_LogReg-F7931E?logo=scikitlearn&logoColor=white)
![ChromaDB](https://img.shields.io/badge/ChromaDB-vector_search-7C3AED)
![Ollama](https://img.shields.io/badge/Ollama-qwen2.5%3A3b-000000?logo=ollama&logoColor=white)
![Tests](https://img.shields.io/badge/tests-141_backend_%C2%B7_51_frontend-2EA043)
![License](https://img.shields.io/badge/license-MIT-green)

</div>

---

## Visual Demo

### Demo video

A narrated walkthrough of the full app (4:32): customer form, login, AI ticket processing, classifier, RAG answer, human approval, admin document upload, and the new policy answer.

<video src="demo_output/BrightCart_Demo.mp4" controls width="100%"></video>

Watch or download the video: [demo_output/BrightCart_Demo.mp4](demo_output/BrightCart_Demo.mp4)
Or watch the demo on Google Drive:[Demo video on Google Drive](https://drive.google.com/file/d/172qyLVzwjDfd3OKqi4qTQC38A74HCnN5/view?usp=drive_link)

> Note: In the VS Code preview, the player above plays the video. On GitHub, click the link to open and play the MP4 file.

### Screenshots

These screenshots follow the app flow: first the customer query form, then login, then the dashboard and each page in turn. They are shown two in a row to save space.

<table>
  <tr>
    <td width="50%" valign="top">
      <img src="screenshots/public-support.png" alt="Customer Support Form" width="100%">
      <b>1. Customer Support Form (public)</b><br>
      Customers send a query without a login. They add an email, an optional order number, a subject, and a message.
    </td>
    <td width="50%" valign="top">
      <img src="screenshots/login.png" alt="Login" width="100%">
      <b>2. Login</b><br>
      Agent sign-in page. A link opens the public customer support form.
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <img src="screenshots/overview.png" alt="Overview" width="100%">
      <b>3. Overview (dashboard)</b><br>
      Totals, needs-a-human queue, recent tickets, and (for admins) the escalated-to-admin queue.
    </td>
    <td width="50%" valign="top">
      <img src="screenshots/new-ticket.png" alt="New Ticket" width="100%">
      <b>4. New Ticket</b><br>
      Submit a ticket with optional customer details. The result shows category, priority, draft reply, and sources.
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <img src="screenshots/agent-dashboard.png" alt="Agent Dashboard" width="100%">
      <b>5. Agent Dashboard</b><br>
      Ticket list with search, status filters and paging. Ticket detail shows the AI draft, verified order facts, model prediction with correction controls, approve / escalate / close actions, and cited policy sources.
    </td>
    <td width="50%" valign="top">
      <img src="screenshots/analytics.png" alt="Analytics" width="100%">
      <b>6. Analytics</b><br>
      Totals, auto-reply rate, approval rate, edit rate, correction accuracy, and charts by status, category, priority, escalation reason, and last 7 days.
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <img src="screenshots/ask-docs.png" alt="Ask the Docs" width="100%">
      <b>7. Ask the Docs</b><br>
      Ask a policy question directly. The answer uses the retrieved policy text and lists its sources with match scores.
    </td>
    <td width="50%" valign="top">
      <img src="screenshots/orders.png" alt="Orders" width="100%">
      <b>8. Orders (admin)</b><br>
      Upload an order CSV in replace or merge mode, search orders, export, or delete a record. Customer verification uses this list.
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <img src="screenshots/documents.png" alt="Documents" width="100%">
      <b>9. Documents (admin)</b><br>
      Upload <code>.md</code> or <code>.pdf</code> policy files, see chunks per file and index size, delete a file, or rebuild the search index.
    </td>
    <td width="50%" valign="top">
      <img src="screenshots/audit.png" alt="Audit" width="100%">
      <b>10. Audit (admin)</b><br>
      The latest 100 important actions: ticket create, approve, escalate, correct, assign, close, plus order and document changes and background AI processing.
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <img src="screenshots/users.png" alt="Users" width="100%">
      <b>11. Users (admin)</b><br>
      Add agents and admins, reset passwords, activate or deactivate accounts.
    </td>
    <td width="50%" valign="top"></td>
  </tr>
</table>

> **Live demo:** not hosted. Run the app locally with the steps below.

---

## Table of Contents

- [About the Project](#about-the-project)
- [Features](#features)
- [Tech Stack](#tech-stack)
- [How It Works](#how-it-works)
- [Architecture](#architecture)
- [Project Structure](#project-structure)
- [Getting Started](#getting-started)
- [Environment Variables](#environment-variables)
- [Usage & Examples](#usage--examples)
- [Pages and Roles](#pages-and-roles)
- [Workflow: Corrections, Retraining, Email, Demo Data](#workflow-corrections-retraining-email-demo-data)
- [Add Your Own Documents](#add-your-own-documents)
- [API Reference](#api-reference)
- [Testing](#testing)
- [Roadmap & Known Issues](#roadmap--known-issues)
- [Security Notes](#security-notes)
- [Contributing](#contributing)
- [License](#license)
- [Contact](#contact)

---

## About the Project

### Problem

Small e-commerce support teams get the same questions every day: refund timing, shipping delays, order status, account access, and returns. Reading every ticket by hand is slow. Fully automatic AI replies are risky: one wrong refund answer can cost money and trust.

### Solution

BrightCart Support Assistant does the first pass for the agent:

1. It reads the ticket and predicts the **category** and **priority** with a small machine learning model.
2. It searches the company policy documents with a **vector database** (RAG) and finds the relevant text.
3. It writes a reply with a **local LLM** (Ollama) using only the found policy text.
4. It checks the answer with a **confidence guard**. Weak answers go to a human with a clear reason.
5. A human agent **approves** every reply before it is sent. The app records who reviewed it and when.

The app also checks the order number and customer email against the order list, so order facts in a reply come from real data.

### Who it is for

- Support teams that want faster draft replies without sending customer data to a paid AI API.
- Developers and students who want a full, local example of a RAG support desk with a human approval step.

---

## Features

| | Feature | What it does |
|---|---|---|
| 1 | **Ticket classifier** | Predicts **category** (billing, technical, account, shipping, returns, general) and **priority** (low, medium, high, urgent). A small rule layer raises priority on clear urgency words ("urgent", "hacked", "charged twice", "not working"). Rules never lower the ML result. |
| 2 | **RAG over policy docs** | Searches `.md` and `.pdf` policy documents in a Chroma vector database and returns the 4 most relevant chunks. Every chunk has a citation (`title - section`). |
| 3 | **Local LLM drafts** | Qwen2.5 3B on Ollama writes the reply using only the retrieved policy text. No paid API, no API keys, no GPU needed. |
| 4 | **Confidence guard** | Sends the ticket to a human when category confidence is low, retrieval similarity is low, the LLM says the answer is not in the policies, or the reply is vague or not grounded in the policy text. |
| 5 | **Human approval is mandatory** | Every reply starts as a draft. An agent must approve it before it is sent. The app records who reviewed each ticket and when. |
| 6 | **Customer form without login** | Customers use `/support`. The app checks the order number and email against the order list, answers at once with a ticket number, and the AI writes the draft in the background. |
| 7 | **Order verification** | A verified order adds its facts (status, items, dates) to the AI prompt. A given order with a wrong email or unknown number goes to `needs_human` with no draft, so wrong order facts cannot reach the customer. |
| 8 | **Real ticket workflow** | Customer name, email, and channel; assign to an agent; close a ticket; export CSV; optional email sending of approved replies over SMTP; admin escalation queue. |
| 9 | **Learning loop** | Agents correct the predicted category and priority. Analytics shows correction accuracy and edit rate. `scripts/retrain.py` retrains the classifier with corrected tickets. |
| 10 | **Admin tools** | Orders CSV upload (replace or merge), policy document upload and index rebuild, audit log of important actions, user management, and login rate limiting. |
| 11 | **Login and roles** | All business pages and API routes need a signed-in account. Roles: `agent` (tickets, analytics, ask docs) and `admin` (all agent actions plus users, orders, documents, audit). Passwords use PBKDF2-SHA256; login uses signed JWT tokens. |

---

## Tech Stack

| Part | Tool |
|---|---|
| Backend API | FastAPI + Uvicorn + Pydantic |
| Storage | SQLAlchemy + SQLite (WAL) |
| Login and security | PyJWT (HS256) + PBKDF2-SHA256 password hashes |
| Ticket classifier | scikit-learn (TF-IDF word + char n-grams + Logistic Regression) + joblib |
| Embeddings | sentence-transformers `all-MiniLM-L6-v2` (CPU) |
| Vector DB | Chroma (persistent, cosine similarity) |
| Document loading | Markdown + PDF via PyMuPDF |
| LLM | Ollama + `qwen2.5:3b` (local, no API key, no GPU) |
| Email (optional) | Python `smtplib` (any SMTP server) |
| Frontend | React 19 + Vite + Tailwind CSS 4 + Axios + React Router + Lucide React |
| CI | GitHub Actions (backend tests, frontend tests, build) |
| Tests | pytest + pytest-cov, Vitest + Testing Library, Playwright |

---

## How It Works

**Ticket flow (AI first, human approves, admin only for exceptions):**

```text
Customer form (/support) or agent (New Ticket)
       |
       v
Check order number + email against the order list
       |-- order given but not verified --> needs_human, no AI draft
       |-- verified --> order facts go into the AI prompt
       v
Public form: ticket saved as `processing`, customer gets the ticket
number at once; the AI job runs in the background.
Agent form: the same pipeline runs inside the request.
       |
       v
ML classifier (category, priority)  -- rule layer raises clear urgency
       |
       v
Embedding -> Chroma top 4 chunks + citations
       |
       v
Ollama LLM -> draft reply
       |
       v
Confidence guard (confidence + similarity + grounding checks)
       |-- auto_replied --> draft is ready; agent only reviews and approves
       |-- needs_human  --> guard failed; agent reads and answers
       v
Agent approves (optional edit), closes, or escalates to admin
       |
       v
Admin handles only escalated tickets
Reviewer email and time are saved
```

- If the server stops while a ticket is `processing`, the next start moves it back to `needs_human` with a clear reason. The agent clicks **Regenerate AI draft**.
- Every reply stays a draft until a human agent approves it. Agents do the normal work alone. A ticket goes to the admin queue only when an agent clicks **Escalate to admin**.
- In development you can also run the Vite dev server on port 5173. Vite proxies `/api` to port 8000, so there is one API URL everywhere.

---

## Architecture

One FastAPI server serves both the JSON API and the built React dashboard. Ollama runs on the same host.

```text
Browser
  |  https/http :8000
  v
FastAPI (one server)
  |-- /api/*            JSON API: login, users, tickets, analytics, ask, admin data
  |-- /, /tickets, ...  Built React app (frontend/dist) with SPA fallback
  |-- /api/docs         Interactive API docs
  |
  |-- SQLite (backend/data/tickets.db)   tickets + users + orders + audit log
  |-- ML classifier (scikit-learn + joblib: backend/models/)
  |-- Embeddings (all-MiniLM-L6-v2) + Chroma (backend/vector_db/)
  |-- Policy docs (backend/data/docs/*.md, *.pdf)
  v
Ollama (qwen2.5:3b) on the same host
```

---

## Project Structure

```text
backend/
  .env.example          Settings template
  requirements.txt      Python dependencies
  pytest.ini            Pytest settings
  data/
    docs/*.md           Company policy documents (7 sample files)
    orders.csv          Sample order records (customer verification)
    tickets.csv         Synthetic ticket dataset (generated, 1,620 rows)
    test_tickets.csv    Held-out test split (generated)
    tickets.db          SQLite store: tickets + orders + users (created at runtime)
  src/
    config.py           Paths, thresholds, model names, auth and web settings
    data_gen.py         Generates the ticket dataset
    classifier.py       Trains, loads, and applies the ML models
    embeddings.py       Embedding model wrapper
    vector_store.py     Chroma index build and search (Markdown + PDF)
    llm.py              Ollama LLM client
    rag.py              RAG pipeline, prompt, confidence guard
    store.py            SQLAlchemy models, CRUD, stats, analytics, orders, audit
    auth.py             Password hashing, JWT tokens, login dependency, admin bootstrap
    mailer.py           Optional SMTP sender for approved replies
    ratelimit.py        In-memory login and public form attempt limiter
    api.py              FastAPI app: all routes, background AI jobs, static dashboard
  scripts/
    setup.py            One-time setup (orders, data, classifier, vector DB)
    retrain.py          Retrain classifier with human-corrected tickets
    seed_demo.py        Add 3 sample tickets to an empty dashboard
    seed_orders.py      Write sample orders to data/orders.csv and load them
    evaluate.py         Classifier and RAG evaluation
    smoke_test.py       Runs 3 sample tickets through the pipeline
  tests/                15 pytest modules (store, auth, workflow, public, admin data, ...)
  models/               Saved classifier and metrics (after setup, gitignored)
  vector_db/            Chroma index files (after setup, gitignored)
frontend/
  index.html
  vite.config.js        Vite + Tailwind + /api dev proxy + Vitest config
  package.json
  .env.example          Optional VITE_API_URL override
  src/
    main.jsx            React entry + Router + AuthProvider
    App.jsx             Layout, navigation, protected routes
    AuthContext.jsx     Login state, token storage, logout
    api.js              Axios client: /api base, auth header, 401 handling
    components/         StatusBadge, SourceList, ProtectedRoute
    pages/              Login, PublicSupport, Overview, NewTicket, Tickets, Analytics,
                        AskDocs, Orders, Documents, Audit, Users
    test/               Vitest + Testing Library tests
  e2e/smoke.mjs         Browser click-through (Playwright + installed Chrome)
screenshots/            UI screenshots used in this README
demo_output/            Demo video (BrightCart_Demo.mp4)
.github/workflows/ci.yml  CI: backend tests, frontend tests, build
LICENSE                 MIT License
README.md
```

---

## Getting Started

### Prerequisites

- **Python 3.11 or newer** (tested on 3.14)
- **Node.js 24** with npm (tested on npm 11)
- **Ollama** with the Qwen2.5 3B model (for local runs):
  ```powershell
  ollama pull qwen2.5:3b
  ollama list
  ```
  Keep Ollama running (`ollama serve`) while the app runs.

### Step-by-step setup

Run backend commands from `backend/` and frontend commands from `frontend/`.

```powershell
# 1. Clone the repository
git clone https://github.com/Santosh9192/Cart_Chat_Bot.git
cd Cart_Chat_Bot

# 2. Backend: install, build models and vector DB, create .env
cd backend
python -m pip install -r requirements.txt
python scripts/setup.py
copy .env.example .env
cd ../frontend

# 3. Frontend: install and build
npm install
npm run build
```

`setup.py` writes sample orders to `backend/data/orders.csv`, generates the dataset (`backend/data/tickets.csv` and `test_tickets.csv`), trains the category and priority models, and indexes the policy docs into Chroma. It downloads the embedding model (about 90 MB) on first run.

Then edit `backend/.env` before first start:

- Set `SECRET_KEY` to a long random string.
- Set `ADMIN_PASSWORD` to your own value.

The first admin account (`ADMIN_EMAIL`) is created on the first server start when no users exist. If `ADMIN_PASSWORD` is empty, the server creates a random password and prints it in the log once.

### Run the app

Production-style single server (API + built dashboard):

```powershell
cd backend
python -m uvicorn src.api:app --host 0.0.0.0 --port 8000
```

Open <http://localhost:8000> and sign in with the admin account from `backend/.env`. The API reads the built dashboard from `frontend/dist`.

Development mode (two terminals, hot reload):

```powershell
# Terminal 1 - backend
cd backend
python -m uvicorn src.api:app --port 8000 --reload

# Terminal 2 - frontend
cd frontend
npm run dev
```

Open <http://localhost:5173>. Vite sends `/api` calls to port 8000.

---

## Environment Variables

Copy `backend/.env.example` to `backend/.env` and edit:

| Variable | Default | Purpose |
|---|---|---|
| `SECRET_KEY` | sample value | Signs login tokens. Set a long random string. Change it to sign out all users. |
| `TOKEN_EXPIRE_MINUTES` | `720` | Login lifetime in minutes. |
| `ADMIN_EMAIL`, `ADMIN_PASSWORD`, `ADMIN_NAME` | `admin@brightcart.local`, sample value, `Admin` | First admin account, created only when the users table is empty. |
| `CORS_ORIGINS` | `http://localhost:5173,http://127.0.0.1:5173` | Browser origins allowed to call the API from another host. Same-origin production needs no entry. |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama server URL. |
| `OLLAMA_MODEL` | `qwen2.5:3b` | Model name in Ollama. |
| `OLLAMA_TIMEOUT` | `180` | Timeout in seconds for one LLM call. |
| `EMBEDDING_MODEL` | `all-MiniLM-L6-v2` | sentence-transformers model. |
| `DB_PATH` | `backend/data/tickets.db` | SQLite database path. |
| `LOGIN_MAX_ATTEMPTS`, `LOGIN_WINDOW_SECONDS` | `10`, `300` | Failed logins per email + IP before a temporary block. |
| `PUBLIC_MAX_TICKETS`, `PUBLIC_WINDOW_SECONDS` | `5`, `600` | Public form tickets per IP before a temporary block. |
| `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `SMTP_FROM`, `SMTP_STARTTLS` | empty, `587`, ..., `support@brightcart.local`, `true` | Optional email sending of approved replies. Leave `SMTP_HOST` empty to skip email. |
| `MIN_CATEGORY_CONFIDENCE` | `0.30` | Below this, the guard sends the ticket to a human. |
| `MIN_RETRIEVAL_SIMILARITY` | `0.30` | Below this, the guard sends the ticket to a human. |
| `MIN_GROUNDING_OVERLAP` | `0.25` | Share of reply words that must come from the retrieved policies. |
| `TOP_K` | `4` | Number of policy chunks retrieved. |

Raise the guard thresholds to send more tickets to a human. Lower them to auto-reply more tickets.

The frontend uses `/api` by default. Set `VITE_API_URL` in `frontend/.env` only if the API runs on another host.

Example `backend/.env`:

```dotenv
SECRET_KEY=replace-with-a-long-random-string
ADMIN_EMAIL=admin@brightcart.local
ADMIN_PASSWORD=replace-with-a-strong-password
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=qwen2.5:3b
```

---

## Usage & Examples

### Customer support form (no login)

Open <http://localhost:8000/support>. The customer writes a query, their email, and an optional order number. The form answers at once with a ticket number. The ticket starts as `processing` and the AI writes the reply in the background. The Agent Dashboard updates a `processing` ticket by itself.

- **Verified order:** its facts are added to the AI prompt. With no guard problem the ticket becomes `auto_replied` (draft ready, agent only checks and approves). If the guard fails it becomes `needs_human` with the draft kept for the agent.
- **Order not verified:** if the order number is unknown or the email does not match, the ticket is `needs_human`, marked `order not verified`, and no AI draft is made.
- Every reply needs human approval before it is sent.

### Example API call

```powershell
$login = Invoke-RestMethod -Method Post http://localhost:8000/api/auth/login -ContentType "application/json" -Body '{"email":"admin@brightcart.local","password":"your-password"}'
$headers = @{ Authorization = "Bearer $($login.access_token)" }
Invoke-RestMethod -Method Post http://localhost:8000/api/tickets -Headers $headers -ContentType "application/json" -Body '{"subject":"Refund not received","body":"I returned my earbuds 7 days ago and the refund is still missing."}'
```

The response includes the predicted `category`, `priority`, the draft `reply`, the guard decision, and the policy `sources` with citations.

Check health:

```powershell
Invoke-RestMethod http://localhost:8000/api/health
```

Expected output includes `ready: true`, `llm_available: true`, and the order count.

---

## Pages and Roles

| Page | Access | What it does |
|---|---|---|
| **Overview** | agent | Totals, needs-a-human queue, recent tickets, and (for admins) the escalated-to-admin queue. |
| **New Ticket** | agent | Submit a ticket with optional customer name, email, channel, and order number. See category, priority, draft reply, sources, and guard decision. |
| **Agent Dashboard** | agent | Ticket list with search, status filters (Processing, Needs human, Auto replied, Admin escalations, Approved, Closed), and paging. On a ticket: read the AI draft, regenerate it, edit and approve the reply, close, assign or unassign, correct the prediction, see order facts and the reviewer. **Escalate to admin** sends a ticket to the admin queue; an admin can clear the escalation. **Export CSV** downloads all tickets. |
| **Analytics** | agent | Totals, auto-reply rate, approval rate, edit rate, correction accuracy, counts by status, category, priority, escalation reason, and last 7 days. |
| **Ask the Docs** | agent | Direct policy question answering with RAG and sources. |
| **Orders** | admin | List and search order records, download a sample CSV or the shown orders, delete one order, and upload a CSV in **replace** or **merge** mode. Customer verification uses this list. |
| **Documents** | admin | See policy documents, chunks per file, and index size. Upload `.md` or `.pdf` files (max 5 MB each), delete one document, or click **Rebuild index**. A file with the same name is replaced. |
| **Audit** | admin | The latest 100 important actions: ticket create, approve, escalate, correct, assign, close, plus order and document changes and background AI processing. |
| **Users** | admin | Add agents and admins, reset passwords, activate or deactivate accounts. |

---

## Workflow: Corrections, Retraining, Email, Demo Data

Run these commands from `backend/`.

- **Correct a prediction:** open a ticket in the Agent Dashboard, pick the right category and priority, and click **Save correction**. The original prediction is kept (`predicted_*`), the human label is stored (`corrected_*`), and the audit log records the change.
- **Retrain with corrections:** run `python scripts/retrain.py`. It adds corrected tickets to the built-in dataset, retrains the models, and prints the new metrics. Restart the API to load the new model.
- **Reply email:** set the `SMTP_*` values in `.env`. When an agent approves a reply for a ticket with a customer email, the app sends it and saves `reply_sent_at`. Without SMTP, the reply is approved but not emailed, and the dashboard shows why.
- **Public form and order verification:** customers use `/support` without a login. Each ticket is checked against the `orders` table (columns `order_id, customer_email, customer_name, status, items, total, placed_at, shipped_at, delivered_at`). A ticket is verified only when the order exists and its email equals the form email. A wrong email or unknown order gives no AI draft and the ticket waits for a human. On first start, when the orders table is empty, the app loads `backend/data/orders.csv`. An admin can upload a new CSV on the **Orders** page.
- **Admin workload:** agents handle the normal queue alone. The Overview page shows a separate **Escalated to admin** list only to admins. Agents use **Escalate to admin** when they cannot resolve a ticket. Approving or closing a ticket clears the escalation flag.
- **Demo data:** `python scripts/seed_demo.py` adds 3 sample tickets so a new dashboard is not empty. It does not call the LLM.
- **Quality metrics:** the Analytics page shows the edit rate (approved tickets whose reply was edited) and classifier accuracy on human-corrected tickets.
- **CI:** `.github/workflows/ci.yml` runs backend tests, frontend tests, and the frontend build on every push and pull request.

---

## Add Your Own Documents

1. As an admin, open the **Documents** page and upload `.md` or `.pdf` files. The app saves them in `backend/data/docs/` and rebuilds the search index at once. In `.md` files, use `## Heading` for sections. A PDF is split by page (`Page 1`, `Page 2`, ...). The title comes from the first line of an `.md` file or the PDF file name.
2. Without the page, put files in `backend/data/docs/` and, from `backend/`, run `python -m src.vector_store` to rebuild the Chroma index.

Each search hit includes `source` (file name), `title`, `section`, and `citation` (`title - section`). The API stores and returns these in `sources`, so every draft reply shows its source chunks.

---

## API Reference

All endpoints are under `/api`. All need `Authorization: Bearer <token>` from `POST /api/auth/login`, except `/health`, `/auth/login`, `/public/tickets`, and `/docs`.

<details>
<summary><b>Show all 30 endpoints</b></summary>

| Method | Path | Access | Purpose |
|---|---|---|---|
| GET | `/api/health` | public | Status, active LLM, Ollama availability, and readiness: `classifier_ready`, `index_ready`, `orders` count, and `ready` (classifier and index are both usable). |
| POST | `/api/auth/login` | public | Sign in. Returns token and user. |
| POST | `/api/public/tickets` | public | Customer support form. Body: `subject`, `body`, `customer_email`, optional `customer_name` and `order_id`. Checks order number + email, starts background AI processing, and routes to `auto_replied` or `needs_human`. A given order with a wrong email or unknown number goes to `needs_human` with no draft. Rate limited per IP. |
| GET | `/api/auth/me` | user | Current user. |
| GET | `/api/users` | admin | List users. |
| POST | `/api/users` | admin | Add a user (name, email, password, role). |
| PATCH | `/api/users/{id}` | admin | Change name, role, active flag, or password. |
| POST | `/api/tickets` | user | Create ticket: classify, retrieve, draft reply, route. Optional `customer_name`, `customer_email`, `order_id`, `channel`. A verified order puts its facts in the draft. |
| GET | `/api/tickets` | user | List tickets. Query: `status`, `category`, `assigned_to`, `q`, `escalated` (`true` for the admin queue), `limit` (1-200, default 50), `offset`. Returns `{items, total, limit, offset}`. |
| GET | `/api/tickets/export.csv` | user | Download all tickets as CSV. |
| GET | `/api/tickets/{id}` | user | Get one ticket. |
| POST | `/api/tickets/{id}/draft` | user | Regenerate the AI reply draft (for example after the LLM was down or the order facts changed). Uses verified order facts when present. Returns 409 if the ticket is already approved. |
| POST | `/api/tickets/{id}/approve` | user | Approve reply (optional `{"edited_reply": "..."}`), save reviewer and time, and email the customer if SMTP is set and the ticket has an email. |
| POST | `/api/tickets/{id}/escalate` | user | Mark ticket for a human; saves reviewer and time. |
| POST | `/api/tickets/{id}/escalate-admin` | user | Send ticket to the admin queue (`escalated_to_admin = true`, status `needs_human`); saves reviewer and time. Returns 409 if the ticket is approved or closed. |
| POST | `/api/tickets/{id}/clear-escalation` | admin | Admin marks an escalated ticket as taken care of (`escalated_to_admin = false`). |
| POST | `/api/tickets/{id}/close` | user | Close the ticket. |
| POST | `/api/tickets/{id}/assign` | user | Assign to current user (no body), to `{"email": "..."}`, or unassign with `{"unassign": true}`. |
| POST | `/api/tickets/{id}/correct` | user | Save a human correction: `{"category": "..."}`, `{"priority": "..."}`, or both. |
| GET | `/api/audit` | admin | Recent audit log entries (`limit`, `ticket_id`). |
| GET | `/api/admin/orders` | admin | List all order records and the total count. |
| POST | `/api/admin/orders/upload` | admin | Upload an order CSV (`file`, max 5 MB) and `mode=replace` (default) or `mode=merge`. Needs `order_id` and `customer_email` columns. Returns `{imported, total, filename, mode}`. |
| DELETE | `/api/admin/orders/{order_id}` | admin | Delete one order record. Returns `{deleted, total}` or 404. |
| GET | `/api/admin/docs` | admin | List policy documents (name, size, type, modified time, `chunks`) and `indexed_chunks`. |
| POST | `/api/admin/docs/upload` | admin | Upload one or more `.md` / `.pdf` files (`files`, max 5 MB each). Saves them in `backend/data/docs/` and rebuilds the search index. Returns `{uploaded, chunks, indexed_chunks}`. |
| POST | `/api/admin/docs/reindex` | admin | Rebuild the search index from the saved documents (clears it when none are left). Returns `{chunks, indexed_chunks, total}`. |
| DELETE | `/api/admin/docs/{name}` | admin | Delete one policy document and rebuild the search index. Returns `{deleted, chunks, indexed_chunks, total}`. |
| POST | `/api/ask` | user | Ask a policy question with RAG (503 if Ollama is down). |
| GET | `/api/stats` | user | Ticket counts and auto-reply rate. |
| GET | `/api/analytics` | user | Counts by status, category, priority, escalation reason, last 7 days, `escalated_to_admin` count, plus `edit_rate` and `corrections` accuracy. |
| GET | `/api/docs` | public | Interactive API documentation. |

</details>

---

## Testing

### Backend tests — 141 tests, no Ollama needed

```powershell
cd backend
python -m pytest
python -m pytest --cov=src --cov-report=term-missing
```

Tests use a temporary SQLite database and stubbed models for API and RAG tests. They cover password hashing, tokens, login, rate limits, user roles, ticket paging and search, reviewer tracking, corrections, assignment, close, CSV export, reply email, audit log, admin uploads, and guard logic.

### Frontend tests — 51 tests, mocked API, no server needed

```powershell
cd frontend
npm test
```

### Browser end-to-end test (real Chrome)

```powershell
# Start the server first (API on 8000 with Ollama ready). Then:
cd frontend
npm run e2e                                       # uses the dev server on 5173
$env:BASE_URL="http://127.0.0.1:8000"; npm run e2e   # uses the production server
```

It uses `E2E_EMAIL` / `E2E_PASSWORD` (default `admin@brightcart.local` / `brightcart-admin`, matching `backend/.env.example`). Change them if your `.env` uses other values. The test adds one ticket to the database each run.

### Classifier and RAG evaluation

Run from `backend/`:

```powershell
python scripts/evaluate.py --fast    # classifier + retrieval only
python scripts/evaluate.py           # also runs 3 tickets through the LLM
python scripts/smoke_test.py         # 3 tickets through the full pipeline with Ollama
```

`backend/models/metrics.json` stores the classifier report. The dataset has **1,620 tickets**: 180 templates (30 per category), filled with random orders, products, amounts, and days, plus greetings, closing lines, and urgency phrases.

`evaluate.py` also tests the classifier on **36 hand-written tickets** that are not from the templates:

- **Category:** 36/36 (100%)
- **Priority:** 23/36 (64%). Many labels depend on judgement, and the test tickets have few urgency words.

With real tickets, agents can fix the category and priority, and `scripts/retrain.py` adds those corrections to the training data. Retrain after you collect a few hundred real tickets for best results.

---

## Roadmap & Known Issues

### Planned features

- [ ] Replace SQLite with PostgreSQL for larger teams and many app servers.
- [ ] Move background AI jobs to a separate worker queue for high ticket volume.
- [ ] Train on real ticket data instead of the synthetic dataset.
- [ ] Add a settings page for policy documents and guard thresholds.
- [ ] Add charts and alerts for guard failure reasons.

### Known issues and limits

- **Synthetic dataset:** 1,620 generated tickets from 180 wordings. Correct wrong results in the dashboard and retrain with `scripts/retrain.py` to fit real traffic.
- **Small local LLM:** 3B parameters. Guard checks reduce wrong replies but cannot remove them. Keep human review on.
- **Fictional policies:** policy documents are for BrightCart. Replace `backend/data/docs/*.md` and rebuild the index.
- **SQLite:** fits one company with a small support team on one server. Move to PostgreSQL if you need many app servers.
- **Ollama down:** `/api/ask` returns 503. Tickets created while Ollama is down go to a human with reason "LLM unavailable".
- **Background jobs:** AI jobs run inside the API process (FastAPI background tasks), not in a separate queue. The LLM takes about 10 to 60 seconds per draft on a CPU. On a server restart, `processing` tickets go back to `needs_human` with a clear reason. For very high volume, move the job to a separate worker.
- **Email:** approved replies are sent only when SMTP is set and the ticket has a customer email. Nothing else delivers replies to customers.
- **Rate limit:** kept in memory on one server and resets on restart.
- **End-to-end test:** needs a live API, Ollama, and the app server or dev server. It adds one ticket to the database each run.
- **No hosted demo:** the app is made for local use with Ollama. The demo video shows the full flow.

---

## Security Notes

- Passwords use PBKDF2-SHA256 with a random salt. The hash is never returned by the API.
- Tokens expire after `TOKEN_EXPIRE_MINUTES`. Deactivating a user blocks new logins and rejects that user's existing tokens on the next request.
- Admins cannot deactivate or demote their own account. Only admins can list, add, or change users.
- All ticket, analytics, and ask routes need a valid login. Request bodies have size and format limits.
- Login tokens are stored in browser local storage. Keep the site on HTTPS when it is on the internet.
- Never commit `backend/.env`; it is gitignored. Use `.env.example` as the template.

---

## Contributing

1. Fork the repository.
2. Create a branch for your change: `git checkout -b feature/short-name`.
3. Make your change and keep the existing style.
4. Run the checks: `cd backend && python -m pytest` and `cd frontend && npm test && npm run build`.
5. Commit your work with a clear message.
6. Push the branch to your fork and open a pull request. Explain what changed and why.

Do not commit secrets, `.env` files, database files, or model files.

---

## License

This project is licensed under the MIT License. See [LICENSE](LICENSE) for the full text.

---

## Contact

- GitHub: [https://github.com/Santosh9192](https://github.com/Santosh9192)
- LinkedIn: [https://www.linkedin.com/in/santosh-babar-839767407](https://www.linkedin.com/in/santosh-babar-839767407)
- Repository: [Cart_Chat_Bot](https://github.com/Santosh9192/Cart_Chat_Bot)

For bugs and feature requests, open an issue on the repository.

---

<div align="center">
<sub>Built with FastAPI, React, scikit-learn, ChromaDB, and Ollama. Every reply needs a human approval.</sub>
</div>
