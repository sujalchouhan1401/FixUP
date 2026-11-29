# FixUp: AI-Powered Campus Complaint Prioritization & Management Platform
## Comprehensive Technical Project Report & Academic Documentation

---

# Executive Summary

**FixUp** is an artificial intelligence-driven campus grievance prioritization and management platform developed for **JK Lakshmipat University (JKLU)**. Traditional campus administrative workflows rely on manual triage of grievance tickets, which creates severe operational bottlenecks, delays in addressing hazardous emergencies, duplicate submissions, and a lack of public transparency.

FixUp addresses these challenges through a **login-free, community-driven architecture** integrated with Machine Learning (Natural Language Processing with TF-IDF and Logistic Regression). The platform automatically classifies incoming complaint text into relevant campus categories, predicts urgency tiers, routes complaints to responsible university departments, alerts users to missing information via an **AI Clarity Checker**, detects semantic duplicates with **TF-IDF Cosine Similarity**, and democratizes campus triage through **Community Upvoting & Smart Priority Ranking**.

---

# 1. Project Overview & Motivation

### 1.1 Problem Statement
In higher education institutions, students encounter daily issues concerning infrastructure, IT and Wi-Fi networks, hostel facilities, laboratory equipment, and electrical utilities. Standard grievance management systems suffer from:
1. **High Friction & Account Barriers**: Compulsory student authentication discourages students from reporting minor or communal issues.
2. **Manual Triage Delay**: Administrative officers must manually read every complaint to decide who to assign it to and how urgent it is.
3. **Information Deficiency**: Grievances often lack actionable specifics (e.g. *"fan not working"* without location or room number).
4. **Duplicate Spam**: Multiple students report the exact same outage independently, cluttering departmental ticket queues.
5. **Misaligned Priorities**: Administrative staff may attend to routine requests before hazardous incidents (e.g. electrical sparking or water leakage) due to lack of an intelligent ranking mechanism.

### 1.2 Core Architectural Principles
- **Zero Authentication / Login-Free**: Instant access for any student or visitor to submit, track, and vote without requiring registration, passwords, or personal identity disclosure.
- **AI-Assisted Operational Triage**: ML models predict category, priority, and department in sub-second inference time.
- **Smart Priority Hierarchy**: Community upvotes dynamically re-rank tickets **within** their AI-predicted priority tiers, ensuring objective emergency safety issues (`High`) are never overshadowed by popular minor requests (`Low`).
- **Privacy-Preserving Community Voice**: Anonymous browser tokens are hashed via SHA-256 on the backend, enforcing one-vote-per-complaint without storing personal identifiers.

---

# 2. System Architecture

```mermaid
graph TD
    User([Student / Campus Member]) -->|Browser Visit| Frontend[React 18 + Vite Frontend]
    
    subgraph Client-Side Interaction
        Frontend --> Form[Submit Complaint Page]
        Frontend --> ClarityUI[Live AI Clarity Indicator]
        Frontend --> DupModal[Duplicate Detection Modal]
        Frontend --> CommUI[Community Voice Page]
        Frontend --> TrackUI[Status Tracking Page]
        Frontend --> DashUI[Public Metrics Dashboard]
    end

    Form -->|Debounced Input| ClarityAPI["POST /api/complaints/check-clarity"]
    Form -->|Pre-submission Check| DupAPI["POST /api/complaints/check-duplicates"]
    Form -->|Submit Ticket| SubmitAPI["POST /api/complaints"]
    CommUI -->|Cast Upvote| VoteAPI["POST /api/community/complaints/:id/vote"]
    
    subgraph Backend Processing [Flask ML & REST Engine]
        ClarityAPI --> ClarityService[Clarity NLP Service]
        DupAPI --> DuplicateService[TF-IDF Cosine Similarity Engine]
        SubmitAPI --> MLService[ML Prediction Pipeline]
        SubmitAPI --> ComplaintService[Complaint Management Service]
        VoteAPI --> VoteService[Anonymous SHA-256 Vote Service]
        
        MLService --> CatModel[(category_model.pkl)]
        MLService --> PrioModel[(priority_model.pkl)]
    end
    
    subgraph Data Layer [SQLite Database]
        ComplaintService --> DBComplaints[(Complaints Table)]
        ComplaintService --> DBHistory[(StatusHistory Table)]
        VoteService --> DBVotes[(Votes Table)]
        DuplicateService --> DBComplaints
        VoteService --> DBComplaints
    end
```

---

# 3. Technology Stack

| Layer | Component | Version / Library | Function |
|---|---|---|---|
| **Frontend** | Framework | React 18.3.1 + Vite 6 | Fast Single-Page Application (SPA) |
| | Styling | Tailwind CSS 3.4 | Custom responsive layout & glassmorphism |
| | Icons | Lucide React | Modern vector iconography |
| | Routing | React Router 7 | Client-side routing with deep link support |
| | Network | Axios 1.7 | HTTP client with automatic header interceptor |
| **Backend** | Web Framework | Flask 3.0+ | Lightweight RESTful microservices |
| | CORS | Flask-CORS 4.0+ | Cross-Origin Resource Sharing handling |
| | WSGI Server | Gunicorn 21.2+ | Production-grade Unix HTTP WSGI server |
| **Machine Learning** | Model Framework | Scikit-learn 1.3+ | Pipeline, TF-IDF Vectorizer, Logistic Regression |
| | Serialization | Joblib 1.3+ | Fast model loading and memory mapping |
| | Preprocessing | Python Regex & String | Custom NLP cleaning pipeline (`clean_text`) |
| **Database** | Storage Engine | SQLite3 | Relational ACID-compliant local database |
| **Deployment** | Backend Hosting | Render (Web Service) | Native Python container with Gunicorn |
| | Frontend Hosting| Vercel / Render Static | Global Edge CDN with SPA fallback rewrite |

---

# 4. Machine Learning & NLP Pipeline

### 4.1 Text Preprocessing (`clean_text`)
Incoming grievance strings are normalized through a deterministic NLP preprocessing function identical to the model training script:
```python
def clean_text(text: str) -> str:
    text = str(text).lower()
    text = re.sub(r'http\S+|www\S+', '', text)       # Strip URLs
    text = re.sub(r'[^a-zA-Z0-9\s]', ' ', text)     # Remove special characters
    text = re.sub(r'\s+', ' ', text).strip()         # Normalize whitespace
    return text
```

### 4.2 Machine Learning Models
Both models are pre-trained scikit-learn `Pipeline` objects combining a `TfidfVectorizer` and a `LogisticRegression` classifier:
1. **Category Model (`category_model.pkl`)**:
   - Classifies complaints into categories: `Hostel`, `Infrastructure`, `IT/Wi-Fi`, `Academic`, `Mess/Canteen`, `Security`, `Medical/Health`, etc.
   - Size on disk: ~335 KB.
2. **Priority Model (`priority_model.pkl`)**:
   - Classifies urgency into three classes: `High`, `Medium`, `Low`.
   - Size on disk: ~111 KB.

### 4.3 Automated Department Mapping
FixUp maps the predicted category to the university department responsible for resolving the grievance:

$$\text{Department} = f(\text{Predicted Category})$$

| Predicted Category | Responsible Campus Department |
|---|---|
| **Hostel** | Hostel Administration |
| **Infrastructure** | Facilities / Maintenance |
| **IT/Wi-Fi** | IT Support Services |
| **Academic** | Academic Affairs |
| **Mess/Canteen** | Food & Mess Committee |
| **Security** | Campus Security |
| **Medical/Health** | Campus Health Center |
| *Default / Other* | General Administration |

---

# 5. Core Intelligent Features (Phase 5)

### 5.1 AI Complaint Clarity Checker
- **Objective**: Improve grievance quality before submission by guiding students to provide essential contextual details.
- **Mechanism**: An NLP rule-based analyzer evaluates incoming text against four foundational dimensions:
  1. **Location Dimension**: Detects room numbers, blocks, hostels, labs, floors (e.g., *"Room 204"*, *"Block B"*, *"Lecture Hall 3"*).
  2. **Problem Dimension**: Detects actionable issues (e.g., *"leaking"*, *"sparking"*, *"disconnected"*, *"broken"*).
  3. **Timeline Dimension**: Evaluates when the issue started (e.g., *"since yesterday"*, *"past 3 days"*, *"this morning"*).
  4. **Impact Dimension**: Assesses scope of disruption (e.g., *"affects all students"*, *"safety hazard"*, *"cannot study"*).
- **Output Statuses**:
  - `Clear` (Score $\ge 70$): Comprehensive, ready for immediate dispatch.
  - `Needs more details` (Score $40 - 69$): Missing one or two key dimensions.
  - `Too vague` (Score $< 40$): Insufficient detail (e.g., *"wifi bad"*, *"broken fan"*).
- **Non-Blocking User Experience**: The checker provides live advice and suggestions in an interactive banner but never restricts the student from submitting.

---

### 5.2 Duplicate Complaint Detection
- **Objective**: Prevent ticket redundancy and administrative backlog when multiple students report the same incident.
- **Algorithm**:
  1. Extracts complaint text from all non-rejected records in the SQLite database.
  2. Fits a scikit-learn `TfidfVectorizer` (with English stop words and sublinear term frequency scaling).
  3. Computes pairwise cosine similarity between the candidate submission vector $\vec{v}_{\text{new}}$ and all active database vectors $\vec{v}_i$:
  
  $$\text{Similarity}(\vec{v}_{\text{new}}, \vec{v}_i) = \frac{\vec{v}_{\text{new}} \cdot \vec{v}_i}{\|\vec{v}_{\text{new}}\| \|\vec{v}_i\|}$$
  
  4. If $\text{Similarity} \ge 0.35$, the issue is flagged as a likely duplicate.
- **Student Choice Modal**:
  - **Support Existing Complaint**: Immediately casts an upvote for the existing ticket, boosts its visibility in the community feed, and redirects the student to track the existing issue.
  - **Submit as New Complaint**: Allows the student to override the match and create an independent ticket if their issue is distinct.

---

### 5.3 Community Upvoting & Smart Priority Ranking
- **Objective**: Leverage collective campus feedback to prioritize high-impact issues without compromising safety or ML objective triage.
- **Anonymous Voter Token Architecture**:
  - Each browser generates a unique UUID `crypto.randomUUID()` stored in client `localStorage`.
  - The token is transmitted via the HTTP header `X-Voter-Token`.
  - The backend hashes the token using `SHA-256` before storing it in the `Votes` table with a `UNIQUE(complaint_id, voter_token_hash)` constraint.
  - **Result**: Exactly one vote per student per complaint with zero user accounts or privacy exposure.
- **Smart Priority Ranking Hierarchy**:
  - **Crucial Rule**: Upvotes **NEVER** promote a complaint across priority categories (e.g., 50 upvotes on a "Low" priority ticket will *never* elevate it to "High").
  - Complaints are divided into priority cohorts: $\mathcal{C}_{\text{High}}$, $\mathcal{C}_{\text{Medium}}$, $\mathcal{C}_{\text{Low}}$.
  - Within each cohort, complaints are ordered descending by upvotes and ascending by creation time:
  
  $$\text{Sort Key} = \big(-\text{upvotes\_count}, \text{created\_at}, \text{id}\big)$$
  
  - Global presentation concatenates sorted cohorts:
  
  $$\mathcal{L}_{\text{Community}} = \text{Sort}(\mathcal{C}_{\text{High}}) \mathbin{\Vert} \text{Sort}(\mathcal{C}_{\text{Medium}}) \mathbin{\Vert} \text{Sort}(\mathcal{C}_{\text{Low}})$$
  
  - **Safety Guarantee**: Emergency safety issues (`High`) are permanently anchored at the top of the feed, while student voting determines which issues within that tier receive immediate attention.
- **Voting Safeguards**:
  - Duplicate vote returns HTTP `409 Conflict`.
  - Voting on `Resolved` or `Rejected` tickets is locked and returns HTTP `400 Bad Request`.
  - Upvotes can be toggled on/off (unvote support).

---

# 6. Database Schema Design

The SQLite database (`fixup.db`) comprises three normalized tables:

```mermaid
erDiagram
    COMPLAINTS ||--o{ STATUS_HISTORY : "has audit trail"
    COMPLAINTS ||--o{ VOTES : "receives upvotes"

    COMPLAINTS {
        int id PK "Auto Increment"
        string complaint_id UK "FIX-YYYYMMDD-XXXX"
        text complaint_text "Original grievance"
        string predicted_category "ML predicted category"
        string predicted_priority "High | Medium | Low"
        string suggested_department "Routed department"
        string current_status "Submitted | Under Review | In Progress | Resolved | Rejected"
        timestamp created_at "ISO Timestamp"
        timestamp updated_at "ISO Timestamp"
    }

    STATUS_HISTORY {
        int id PK "Auto Increment"
        string complaint_id FK "References Complaints"
        string old_status "Previous status"
        string new_status "Updated status"
        text remarks "Audit notes"
        timestamp updated_at "Transition timestamp"
    }

    VOTES {
        int id PK "Auto Increment"
        string complaint_id FK "References Complaints"
        string voter_token_hash "SHA-256 hash of browser token"
        timestamp created_at "Timestamp of upvote"
    }
```

### Table Definitions:
1. **`Complaints`**: Stores the primary record of each submitted grievance, including raw text, ML predictions, assigned department, and current status.
2. **`StatusHistory`**: Maintains an append-only audit trail recording every administrative lifecycle transition with timestamps and remarks.
3. **`Votes`**: Enforces anonymous voting integrity via `UNIQUE(complaint_id, voter_token_hash)` and index `idx_votes_complaint_id`.

---

# 7. Complete API Specification

| Endpoint | Method | Input Parameters | Output Response | Description |
|---|---|---|---|---|
| `/api/health` | `GET` | None | `{"models_loaded": bool, "status": "healthy"}` | Health & model readiness check |
| `/api/predict` | `POST` | `{"complaint_text": str}` | `{"predicted_category": str, "predicted_priority": str, "suggested_department": str}` | Raw ML pipeline inference |
| `/api/complaints/check-clarity` | `POST` | `{"complaint_text": str}` | `{"clarity_status": str, "score": int, "suggestions": list, "detected_dimensions": dict}` | NLP completeness feedback |
| `/api/complaints/check-duplicates`| `POST` | `{"complaint_text": str, "threshold": float}` | `{"duplicates_found": bool, "similar_complaints": list}` | TF-IDF duplicate analysis |
| `/api/complaints` | `POST` | `{"complaint_text": str}` | `{"complaint_id": str, "predicted_category": str, "predicted_priority": str, "suggested_department": str, "current_status": "Submitted"}` | Create ticket & record status |
| `/api/complaints/<id>` | `GET` | Path variable: `id` | `{"complaint_id": str, "current_status": str, "status_history": list}` | Track ticket & view audit trail |
| `/api/complaints` | `GET` | Query params: `category`, `status` | Array of complaint summary objects | Public ledger history list |
| `/api/dashboard/summary` | `GET` | None | `{"total_complaints": int, "pending_complaints": int, "resolved_complaints": int, "category_wise_counts": dict, "priority_wise_counts": dict}` | Live aggregated analytics |
| `/api/community/complaints` | `GET` | Header: `X-Voter-Token` | `{"success": true, "complaints": list}` | Smart Priority ranked community feed |
| `/api/community/complaints/<id>/vote` | `POST` | Header: `X-Voter-Token` | `{"success": true, "upvotes_count": int, "has_voted": true}` | Cast anonymous upvote |
| `/api/community/complaints/<id>/vote` | `DELETE` | Header: `X-Voter-Token` | `{"success": true, "upvotes_count": int, "has_voted": false}` | Remove anonymous upvote |

---

# 8. User Interface & Frontend Design

The frontend is built with React 18, Tailwind CSS, and Lucide Icons following modern SaaS principles:

1. **Header & Navigation ([`Navbar.jsx`](file:///c:/Users/akshra/OneDrive/Dokumen/sem5/AI/AI%20project/frontend/src/components/Navbar.jsx))**:
   - Live AI Engine status heartbeat badge (polls `/api/health` every 30s).
   - Navigation links: **Dashboard**, **Submit Complaint**, **Community**, **Track Complaint**, **History**.
   - Fully responsive mobile drawer.
2. **Public Dashboard ([`Dashboard.jsx`](file:///c:/Users/akshra/OneDrive/Dokumen/sem5/AI/AI%20project/frontend/src/pages/Dashboard.jsx))**:
   - Hero banner with quick action CTAs.
   - Metric overview cards: Total Submitted, Pending Review, Resolved.
   - Category distribution visual progress bars.
   - Urgency tier cards (High, Medium, Low).
   - Recent complaints live table.
3. **Complaint Submission ([`SubmitComplaint.jsx`](file:///c:/Users/akshra/OneDrive/Dokumen/sem5/AI/AI%20project/frontend/src/pages/SubmitComplaint.jsx))**:
   - Debounced (450ms) AI Clarity Indicator with dynamic score badge and suggestions.
   - Pre-submission duplicate check modal displaying matched complaints, upvotes, and dual action buttons.
   - Post-submission **AI Prediction Result Card** with copyable tracking ID and direct tracking link.
4. **Community Voice ([`CommunityComplaints.jsx`](file:///c:/Users/akshra/OneDrive/Dokumen/sem5/AI/AI%20project/frontend/src/pages/CommunityComplaints.jsx))**:
   - Explainer banner on Smart Priority Ranking.
   - Priority filter tabs: `All Tiers`, `High Urgency`, `Medium Urgency`, `Low Urgency`.
   - Real-time search by keyword, room, department, or ID.
   - Optimistic upvoting with instant UI state updates and network rollback.
   - Locked vote state for `Resolved` and `Rejected` grievances.
5. **Complaint Tracker ([`TrackComplaint.jsx`](file:///c:/Users/akshra/OneDrive/Dokumen/sem5/AI/AI%20project/frontend/src/pages/TrackComplaint.jsx))**:
   - Search by ID with auto-fetch from URL query parameter (`/track?id=FIX-...`).
   - Vertical step-by-step audit trail timeline showing status transitions, remarks, and timestamps.
6. **Public Ledger ([`ComplaintHistory.jsx`](file:///c:/Users/akshra/OneDrive/Dokumen/sem5/AI/AI%20project/frontend/src/pages/ComplaintHistory.jsx))**:
   - Searchable, filterable public complaint table with category, priority, status dropdowns, and one-click reset.

---

# 9. Verification, Testing & Empirical Results

### 9.1 Unit Testing (`test_backend.py`)
- **Suite Size**: 8 unit tests.
- **Coverage**: ML prediction logic, complaint creation, ID generation collision resistance, status transitions, history logging, dashboard summary aggregation.
- **Result**: `8/8 PASSED (100%)` in 0.846s.

### 9.2 AI Intelligence & Ranking Testing (`test_phase5.py`)
- **Suite Size**: 10 unit tests.
- **Coverage**:
  - Clarity checker on vague and detailed complaints.
  - TF-IDF duplicate detector true positives and false positive prevention.
  - Voting insertion, duplicate prevention (`409`), and unvote deletion.
  - Rejection of votes on resolved/rejected issues (`400`).
  - **Empirical Smart Priority Ranking Validation**: High-priority complaint with **1 vote** was verified to stay strictly above Medium-priority complaint with **10 votes**.
- **Result**: `10/10 PASSED (100%)` in 1.954s.

### 9.3 Live End-to-End System Test (`verify_phase5_live.py`)
```
============================================================
FIXUP PHASE 5: LIVE END-TO-END VERIFICATION
============================================================
[PASS] Backend Health Check - Status: 200, Models: True
[PASS] AI Clarity Checker (Vague Input) - Status: Too vague, Score: 15, Suggestions: 4
[PASS] AI Clarity Checker (Detailed Input) - Status: Clear, Score: 100
[PASS] Duplicate Detection Engine - Has duplicates: True, Matches: 1
[PASS] Smart Priority Ranking Global Ordering - Priority sequence: High -> Medium, Total tickets: 9
[PASS] Community Voting Lifecycle & Status Protection - Active Vote (+1) -> 409 Prevented -> Unvote (-1) -> Resolved Blocked (400)
[PASS] Regression: Submit New Complaint - Created: FIX-20261129-3B11, Priority: Medium, Dept: Library Administration
[PASS] Regression: Track Complaint Details - ID: FIX-20261129-3B11, Status: Submitted, History steps: 1
[PASS] Regression: Dashboard Analytics Summary - Total complaints: 10, Pending: 9
[PASS] Frontend Server Availability - Home: 200, /community: 200
============================================================
ALL 10 VERIFICATION CHECKS PASSED WITH ZERO ERRORS!
============================================================
```

### 9.4 Frontend Production Build
```
vite v6.4.6 building for production...
✓ 1650 modules transformed.
dist/index.html                   1.08 kB │ gzip:  0.62 kB
dist/assets/index-B1bOVx1w.css   34.97 kB │ gzip:  6.44 kB
dist/assets/index-QdWdxmU_.js   306.13 kB │ gzip: 92.62 kB
✓ built in 5.84s (0 compilation or bundling errors)
```

---

# 10. Deployment & Version Control

- **GitHub Repository**: [https://github.com/sujalchouhan1401/FixUP.git](https://github.com/sujalchouhan1401/FixUP.git)
- **Deployment Configurations Included in Repo**:
  - `fixup_backend/Procfile`: `web: gunicorn app:app`
  - `fixup_backend/requirements.txt`: Includes production dependencies (`gunicorn`, `scikit-learn`, `flask`, `flask-cors`)
  - `frontend/vercel.json`: Single-Page Application (SPA) routing rewrites for Vercel
  - `frontend/public/_redirects`: Routing fallback for Netlify and Render Static Site
  - `render.yaml`: Multi-service Infrastructure-as-Code blueprint for 1-click Render deployment

---

# 11. Conclusion & Future Scope

### 11.1 Conclusion
FixUp provides a viable, production-ready solution to campus grievance management. By eliminating login friction, utilizing machine learning for automated triage, incorporating rule-based clarity guidance, detecting redundant tickets, and enabling community-driven priority ranking, the platform significantly lowers operational overhead for university administration while enhancing student satisfaction and incident response times.

### 11.2 Future Scope
1. **Multimodal Complaint Submission**: Enable students to upload photos/videos of physical damages (e.g. broken desks, plumbing leaks) and apply Computer Vision (ResNet / CNN) to classify damage severity.
2. **Automated WhatsApp / Email Alerts**: Push real-time status notifications to students upon status transitions via campus webhooks.
3. **Administrative SLA Management**: Trigger escalation alerts to higher administration if high-priority complaints remain unresolved past a defined SLA threshold (e.g., 24 hours).
4. **Offline Mobile PWA**: Progressive Web App capabilities for offline draft submission in poor-network hostel basements.
