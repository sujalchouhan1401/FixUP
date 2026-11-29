# FixUP — AI-Powered Campus Complaint Prioritization Platform

FixUp is an AI-powered campus grievance management and issue prioritization platform designed for **JK Lakshmipat University (JKLU)**. Instead of manual triage and administrative backlog, FixUp uses Natural Language Processing (NLP) and Machine Learning to classify complaints, estimate urgency levels, recommend responsible departments, eliminate duplicates, and rank community concerns.

---

## 🌟 Key Highlights & Design Decisions

- **Login-Free Accessibility**: Students can instantly voice issues, track status, and vote on existing problems without login, registration, or account barriers.
- **Smart Priority Ranking**: Community upvotes dynamically rank tickets **within** objective AI urgency tiers (`High`, `Medium`, `Low`). High-urgency safety hazards always remain top priority.
- **AI Clarity Checker**: Evaluates pre-submission text for location, problem, timeline, and impact completeness, providing immediate non-blocking tips.
- **Duplicate Detection**: Uses TF-IDF vectorization and cosine similarity against active complaints to detect duplicates and encourage students to "Support Existing Complaint".

---

## 🏗️ Architecture & Workflow

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                       FIXUP SMART CAMPUS ENGINE                             │
│                                                                             │
│  [Student Input]                                                            │
│         │                                                                   │
│         ├─► [AI Clarity Checker] ──► Real-time completeness tips (4 factors)│
│         │                                                                   │
│         └─► [Duplicate Detector] ──► TF-IDF + Cosine Similarity vs SQLite   │
│                   │                                                         │
│                   ├──► Similar Match? ──► [Support Existing Ticket (Upvote)]│
│                   │                                                         │
│                   └──► New Complaint ──► [ML Category & Priority Pipelines] │
│                                                   │                         │
│                                      ┌────────────┴────────────┐            │
│                                      ▼                         ▼            │
│                               [High Urgency]            [Medium Urgency]    │
│                               (Ranked by votes)         (Ranked by votes)   │
│                                      │                         │            │
│                                      └────────────┬────────────┘            │
│                                                   ▼                         │
│                                      [Public Community Feed]                │
│                                      (High > Medium > Low)                  │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 🛠️ Technology Stack

| Layer | Technologies |
|---|---|
| **Frontend** | React 18, Vite, Tailwind CSS, Lucide React, Axios, React Router 7 |
| **Backend** | Python 3, Flask, Flask-CORS, SQLite3 |
| **Machine Learning** | Scikit-learn (TF-IDF Vectorizer + Logistic Regression), Joblib |
| **Anonymous Voting** | Client-generated UUID (`localStorage`) + Backend SHA-256 Hashing |

---

## 📂 Project Structure

```
FixUP/
├── fixup_backend/                    # Flask ML & Database Backend
│   ├── app.py                        # Application entry point & CORS configuration
│   ├── category_model.pkl            # Pre-trained TF-IDF Logistic Regression category model
│   ├── priority_model.pkl            # Pre-trained TF-IDF Logistic Regression priority model
│   ├── requirements.txt              # Backend Python dependencies
│   ├── database/
│   │   └── db.py                     # SQLite connection, schema definition & initialization
│   ├── routes/
│   │   ├── complaint_routes.py       # Submission, tracking, history & dashboard endpoints
│   │   ├── community_routes.py       # Clarity checker, duplicate detection & voting endpoints
│   │   └── ml_routes.py              # Raw prediction endpoint (/api/predict)
│   ├── services/
│   │   ├── clarity_service.py        # NLP rule-based complaint clarity analyzer
│   │   ├── duplicate_service.py      # TF-IDF cosine similarity duplicate detector
│   │   ├── vote_service.py           # Anonymous SHA-256 voting & Smart Priority Ranking
│   │   ├── ml_service.py             # Model loader & inference wrapper
│   │   └── complaint_service.py      # Complaint persistence & unique ID generator
│   ├── test_backend.py               # Core backend unit test suite
│   ├── test_phase5.py                # AI intelligence & smart ranking test suite
│   └── verify_phase5_live.py         # Live 10-point end-to-end integration test
├── frontend/                         # Modern React + Vite Frontend
│   ├── package.json                  # Frontend dependencies & scripts
│   ├── vite.config.js                # Vite build config & proxy settings
│   ├── tailwind.config.js            # Tailwind typography & brand palette
│   ├── src/
│   │   ├── App.jsx                   # Route configuration
│   │   ├── components/               # Navbar, Footer, StatusBadge, PriorityBadge
│   │   ├── pages/
│   │   │   ├── Dashboard.jsx         # Live SQLite metrics & analytics
│   │   │   ├── SubmitComplaint.jsx   # Guided form with clarity & duplicate check modal
│   │   │   ├── CommunityComplaints.jsx # Community feed with Smart Priority Ranking
│   │   │   ├── TrackComplaint.jsx    # Status history & audit timeline tracker
│   │   │   └── ComplaintHistory.jsx  # Searchable public complaint ledger
│   │   └── services/
│   │       ├── api.js                # Centralized Axios client with X-Voter-Token header
│   │       └── voterToken.js         # Browser token generator (localStorage UUID)
│   └── .env.example                  # Environment template (VITE_API_BASE_URL)
└── README.md
```

---

## 🚀 Getting Started

### Prerequisites
- **Python 3.10+**
- **Node.js 18+** & npm

---

### 1. Setup Backend

```bash
cd fixup_backend

# Install dependencies
pip install -r requirements.txt

# Start the Flask backend server
python app.py
```
> The backend runs on `http://127.0.0.1:5000`.

---

### 2. Setup Frontend

```bash
cd frontend

# Install npm dependencies
npm install

# Start Vite development server
npm run dev
```
> The frontend runs on `http://127.0.0.1:5173`.

---

## 📡 API Endpoints

### Machine Learning & AI Intelligence
- `POST /api/predict`: Predicts category and priority from complaint text.
- `POST /api/complaints/check-clarity`: Analyzes completeness across location, problem, timeline, and impact.
- `POST /api/complaints/check-duplicates`: Compares text against existing issues via TF-IDF cosine similarity.

### Complaint Management
- `POST /api/complaints`: Submits a complaint, generates unique ID (`FIX-YYYYMMDD-XXXX`), and logs initial status.
- `GET /api/complaints/<id>`: Tracks complaint details and complete audit timeline.
- `GET /api/complaints`: Lists all public complaints for history view.
- `GET /api/dashboard/summary`: Returns live aggregated statistics (totals, pending, category/priority counts).

### Community Prioritization
- `GET /api/community/complaints`: Returns complaints grouped and sorted by Smart Priority Ranking.
- `POST /api/community/complaints/<id>/vote`: Upvotes an active complaint using anonymous `X-Voter-Token`.
- `DELETE /api/community/complaints/<id>/vote`: Removes a previously cast upvote.

---

## 🧪 Testing & Verification

Run the automated test suites inside `fixup_backend/`:

```bash
cd fixup_backend

# 1. Core backend regression tests
python test_backend.py

# 2. AI clarity, duplicate detection, and smart ranking tests
python test_phase5.py

# 3. Live end-to-end verification
python verify_phase5_live.py
```

---

## 🌐 Production Deployment

The project is pre-configured with `render.yaml`, `Procfile`, `vercel.json`, and `_redirects` for instant deployment.

### Option A: Render (Backend) + Vercel (Frontend) — Recommended

#### 1. Deploy Backend on [Render](https://render.com)
1. In Render Dashboard, click **New +** → **Web Service** → select `FixUP`.
2. Settings:
   - **Root Directory**: `fixup_backend`
   - **Environment**: `Python 3`
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `gunicorn app:app`
3. Click **Create Web Service** and copy your backend URL (`https://<your-backend>.onrender.com`).

#### 2. Deploy Frontend on [Vercel](https://vercel.com)
1. In Vercel Dashboard, click **Add New...** → **Project** → import `FixUP`.
2. Settings:
   - **Framework Preset**: `Vite`
   - **Root Directory**: `frontend`
   - **Build Command**: `npm run build`
   - **Output Directory**: `dist`
3. Under **Environment Variables**:
   - `VITE_API_BASE_URL` = `https://<your-backend>.onrender.com`
4. Click **Deploy**.

---

### Option B: 1-Click Multi-Service on Render
Connect your repository in Render and create a **Blueprint Instance**. Render will automatically read `render.yaml` and provision both the `fixup-backend` web service and `fixup-frontend` static site connected together.

---

## 🛡️ Privacy & Security Design
- No passwords, emails, or personal student accounts stored.
- Upvotes use browser-generated UUIDs hashed using SHA-256 on the backend.
- Resolved and Rejected complaints are permanently locked against voting.
