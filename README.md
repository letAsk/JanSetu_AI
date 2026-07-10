# JanSetu AI 🇮🇳

**An AI-powered civic grievance management platform** that connects citizens with municipal authorities. Citizens register complaints (with photos and location), and an ML pipeline automatically classifies, prioritizes, verifies, and routes them to the right department — with automatic escalation when complaints go unattended.

---

##  Features

- **Citizen complaint registration** — submit complaints with photo evidence, geolocation (map picker), and multilingual text
- **AI text classification** — TF-IDF + Naive Bayes / Logistic Regression models categorize complaints into the correct civic department
- **AI image verification** — YOLOv8 object detection validates that uploaded photos match the reported issue
- **Sentiment analysis** — gauges urgency/severity from complaint text
- **Priority engine** — combines sentiment, category, and content signals to rank complaints
- **Smart assignment** — automatically routes complaints to workers/department officers
- **Auto-escalation** — background service scans for stale complaints and escalates them up the chain
- **Multilingual support** — language detection, translation, and Indic transliteration (via `deep-translator`, `langdetect`, `indic-transliteration`)
- **Role-based dashboards** — separate portals for Citizens, Workers, Department Officers, Admins, and a public Governance dashboard
- **Public complaint tracking** — track complaint status by ID without logging in
- **Notifications** — in-app notification bell + email alerts (SMTP)
- **PDF reports** — export dashboards/reports via jsPDF

## 🛠️ Tech Stack

| Layer | Technology |
|---|---|
| Frontend | React 18, Vite 5, Tailwind CSS 4, React Router 6 |
| UI/UX | Framer Motion, GSAP, Recharts, Leaflet (maps), jsPDF |
| Backend | Python 3.11, Flask, Flask-CORS |
| Database | MongoDB (Atlas or local) via PyMongo |
| Auth | JWT (PyJWT) |
| ML — Text | scikit-learn (TF-IDF, MultinomialNB, LogisticRegression) |
| ML — Vision | YOLOv8 (Ultralytics), PyTorch, OpenCV |
| Language | deep-translator, langdetect, indic-transliteration |
| Email | SMTP (Gmail app passwords) |

## 📁 Project Structure

```
JanSetu/
├── backend/
│   ├── app.py                  # Flask entry point (port 5000)
│   ├── config.py               # App config (Mongo URI, secret key, uploads)
│   ├── requirements.txt
│   ├── .env.example            # Environment variable template
│   ├── database/               # MongoDB connection (Atlas → local fallback)
│   ├── models/                 # Trained ML models (.pkl, .pt)
│   ├── routes/                 # API blueprints
│   │   ├── auth_routes.py          # /api/auth
│   │   ├── complaint_routes.py     # /api/complaint
│   │   ├── worker_routes.py        # /api/worker
│   │   ├── admin_routes.py         # /api/admin
│   │   ├── dept_officer_routes.py  # /api/dept-officer
│   │   └── notification_routes.py  # /api/notifications
│   ├── services/               # Business logic + AI services
│   │   ├── text_ai_service.py       # Complaint categorization
│   │   ├── sentiment_service.py     # Sentiment analysis
│   │   ├── image_ai_service.py      # YOLOv8 image verification
│   │   ├── verification_service.py  # Resolution verification
│   │   ├── priority_engine.py       # Complaint prioritization
│   │   ├── smart_assignment.py      # Auto-routing to workers
│   │   ├── escalation_service.py    # Background escalation scanner
│   │   ├── department_mapper.py     # Category → department mapping
│   │   ├── normalization_service.py # Language normalization
│   │   ├── email_service.py         # SMTP email alerts
│   │   └── notification_service.py  # In-app notifications
│   ├── uploads/                # Uploaded complaint images
│   └── utils/                  # Helpers (ID generation, etc.)
└── frontend/
    ├── src/
    │   ├── pages/              # Route-level views
    │   │   ├── Home / About / Services
    │   │   ├── Login / Register / OfficialAuth
    │   │   ├── RegisterComplaint / ComplaintDetails / PublicTracking
    │   │   ├── UserDashboard / WorkerDashboard
    │   │   ├── AdminDashboard / DeptOfficerDashboard
    │   │   └── GovernanceDashboard
    │   ├── components/         # Reusable UI (ComplaintForm, StatusTracker, …)
    │   └── services/api.js     # Axios API client
    ├── vite.config.js
    └── tailwind.config.js
```

## 🚀 Getting Started

### Prerequisites

- **Python 3.11+**
- **Node.js 18+**
- **MongoDB** — a local instance (`mongodb://localhost:27017/`) or a MongoDB Atlas cluster

### 1. Backend Setup

```bash
cd JanSetu/backend

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env with your own values (see Environment Variables below)

# Run the server
python app.py
```

The API starts at **http://127.0.0.1:5000**. On startup it:
1. Loads the text, sentiment, and YOLOv8 models
2. Connects to MongoDB — tries Atlas (`MONGO_URI`) first, then falls back to local MongoDB
3. Starts the background escalation scanner

### 2. Frontend Setup

```bash
cd JanSetu/frontend

npm install
npm run dev
```

The app starts at **http://localhost:5173** (Vite default).

### Environment Variables (`backend/.env`)

| Variable | Description | Default |
|---|---|---|
| `SECRET_KEY` | Flask/JWT signing secret | *(insecure dev default)* |
| `MONGO_URI` | MongoDB connection string | `mongodb://localhost:27017/` |
| `EMAIL_SENDER` | Gmail address for outgoing notifications | — |
| `EMAIL_PASSWORD` | Gmail **app password** (Google Account → Security → App Passwords) | — |
| `SMTP_SERVER` | SMTP host | `smtp.gmail.com` |
| `SMTP_PORT` | SMTP port | `587` |

## 🔌 API Overview

| Prefix | Purpose |
|---|---|
| `/api/auth` | Registration, login, JWT issuance |
| `/api/complaint` | Create, list, track, and update complaints |
| `/api/worker` | Worker task management and resolution uploads |
| `/api/admin` | Admin oversight, analytics, user management |
| `/api/dept-officer` | Department-level complaint management |
| `/api/notifications` | In-app notifications |
| `/uploads/<filename>` | Serves uploaded complaint images |
| `/` | Health check — returns `Jansetu AI Backend Running` |

## 👥 User Roles

| Role | Portal | Capabilities |
|---|---|---|
| **Citizen** | User Dashboard | Register/track complaints, upload evidence, receive updates |
| **Worker** | Worker Dashboard | View assigned tasks, upload resolution proof |
| **Department Officer** | Dept Officer Dashboard | Manage department queue, verify resolutions |
| **Admin** | Admin Dashboard | Full oversight, analytics, escalation management |
| **Public** | Governance Dashboard / Public Tracking | Transparency stats, track any complaint by ID |

## 🤖 AI Pipeline

```
Complaint submitted
       │
       ▼
Language detection & normalization  (langdetect + deep-translator)
       │
       ▼
Text classification → department    (TF-IDF + NB/LogReg)
       │
       ▼
Image verification                  (YOLOv8 object detection)
       │
       ▼
Sentiment → priority score          (priority_engine)
       │
       ▼
Smart assignment → worker/officer   (smart_assignment)
       │
       ▼
Escalation scanner (background)     (escalates stale complaints)
```

## 📝 Notes

- The Flask dev server (`debug=True`) is for development only — use a production WSGI server (e.g. gunicorn/waitress) for deployment.
- Trained model files live in `backend/models/` (`complaint_model.pkl`, `sentiment_model.pkl`, `vectorizer.pkl`, `best.pt`).
- `backend/scripts/clear_database.py` and `reset_db.py` are destructive utilities — use with care.
- Allowed image upload types: `png`, `jpg`, `jpeg`.
