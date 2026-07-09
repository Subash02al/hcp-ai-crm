# 🏥 HCP AI CRM

> **An AI-powered Customer Relationship Management system for Healthcare Professionals (HCPs)**

A full-stack application that enables pharmaceutical field representatives to manage HCP interactions using natural language. An AI agent (powered by **LangGraph + Groq LLM**) automatically extracts entities, logs interactions, schedules follow-ups, and suggests next actions — all from a simple chat interface.

---

## ✨ Key Features

| Feature | Description |
|---|---|
| 🤖 **AI Chat Agent** | Natural language interaction logging — just describe your visit and the AI extracts all structured fields |
| 🔍 **HCP Search** | Instantly find healthcare professionals by name, specialty, or location |
| 📝 **Smart Interaction Logging** | Auto-extracts interaction type, sentiment, drug mentions, clinical trials, and follow-up details |
| 📅 **Follow-up Scheduling** | Parses dates/times from natural language (e.g., "follow up next Tuesday at 2 PM") |
| ✏️ **Inline Editing** | Update existing interactions via chat ("add samples distributed: Lipitor 10mg") |
| 💡 **AI Suggested Follow-ups** | Generates contextual sentence starters to speed up follow-up notes |

---

## 🏗️ Tech Stack

### Backend
- **FastAPI** — Async REST API framework
- **LangGraph** — Stateful AI agent graph (router → tool nodes → response)
- **LangChain + Groq** — LLM integration (Llama 3.1 8B Instant)
- **SQLAlchemy** (async) — ORM with support for SQLite (dev) / PostgreSQL (prod)
- **Pydantic** — Request/response validation

### Frontend
- **React 18** — Component-based UI
- **Redux Toolkit** — Global state management
- **Vite** — Fast dev server and bundler
- **TailwindCSS** — Utility-first styling

---

## 📁 Project Structure

```
hcp-ai-crm/
├── backend/
│   ├── main.py              # FastAPI app — routes, CORS, lifespan
│   ├── agent.py             # LangGraph agent — router, tool nodes, graph
│   ├── models.py            # SQLAlchemy models (HCPProfile, InteractionLog)
│   ├── alter_db.py          # DB migration helper
│   ├── requirements.txt     # Python dependencies
│   ├── .env.example         # Environment variable template
│   └── .env                 # (create from .env.example — not committed)
│
├── frontend/
│   ├── src/
│   │   ├── App.jsx          # Root application component
│   │   ├── main.jsx         # React entry point
│   │   ├── index.css        # Global styles
│   │   ├── api/
│   │   │   └── apiClient.js # Axios API client
│   │   ├── components/
│   │   │   ├── Header.jsx        # App header / navbar
│   │   │   ├── Sidebar.jsx       # HCP list sidebar
│   │   │   ├── LogFormPanel.jsx   # Interaction form (left panel)
│   │   │   ├── ChatPanel.jsx      # AI chat assistant (right panel)
│   │   │   └── MessageBubble.jsx  # Chat message component
│   │   └── store/
│   │       ├── store.js      # Redux store configuration
│   │       ├── chatSlice.js  # Chat state slice
│   │       └── hcpSlice.js   # HCP state slice
│   ├── package.json
│   └── vite.config.js
│
├── docker-compose.yml       # PostgreSQL service (optional)
├── .env.example             # Root env template
├── .gitignore
└── README.md
```

---

## 🚀 Getting Started

### Prerequisites

| Tool | Version |
|------|---------|
| **Python** | 3.11+ |
| **Node.js** | 20.x+ |
| **npm** | 10.x+ |
| **Git** | Any recent |

You also need a **free Groq API key** — get one at [console.groq.com](https://console.groq.com/).

---

### 1️⃣ Clone the Repository

```bash
git clone https://github.com/Subash02al/hcp-ai-crm.git
cd hcp-ai-crm
```

### 2️⃣ Backend Setup

```bash
cd backend

# Create and activate a virtual environment
python -m venv .venv

# Windows
.\.venv\Scripts\activate
# macOS / Linux
# source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Configure environment variables
cp .env.example .env
# Edit .env and add your GROQ_API_KEY
```

**Start the backend server:**

```bash
uvicorn main:app --reload --port 8000
```

The API will be available at **http://localhost:8000**  
Swagger docs at **http://localhost:8000/docs**

### 3️⃣ Frontend Setup

```bash
cd ../frontend

# Install dependencies
npm install

# Start the dev server
npm run dev
```

The React app starts at **http://localhost:5173**

### 4️⃣ Verify Everything Works

1. Open **http://localhost:5173** in your browser
2. Select an HCP from the sidebar (demo profiles are pre-seeded)
3. Type a message in the AI chat panel, e.g.:
   > "I visited Dr. Sarah Chen today. We discussed Atorvastatin for her cardiac patients. She was very interested. I shared the clinical brochure and dropped samples of Lipitor 10mg."
4. The AI will extract all fields and populate the interaction form automatically

---

## 🔌 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/chat` | Send a message to the AI agent |
| `GET` | `/api/hcps` | Search HCPs (query param: `?q=`) |
| `GET` | `/api/hcps/{id}` | Get a single HCP profile |
| `GET` | `/api/interactions` | List interactions (query param: `?hcp_id=`) |
| `POST` | `/api/interactions` | Create a new interaction |
| `PUT` | `/api/interactions/{id}` | Update an existing interaction |
| `GET` | `/api/health` | Health check |

---

## 🧠 AI Agent Architecture

The LangGraph agent follows a **router → tool → respond** pattern:

```
START → router_node (LLM classifies intent)
         ├── search_hcp         → Find/create HCP profiles
         ├── extract_entities   → Extract drug & trial mentions
         ├── log_interaction    → Save new interaction to DB
         ├── edit_interaction   → Update existing interaction
         ├── schedule_followup  → Parse & set follow-up date/time
         └── chat               → General conversation
       → respond_node (finalize state patch)
       → END
```

The router uses **Llama 3.1 8B** (via Groq) to classify user intent and extract structured fields from natural language in a single LLM call.

---

## ⚙️ Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `GROQ_API_KEY` | Your Groq API key (required) | — |
| `DATABASE_URL` | Database connection string | `sqlite+aiosqlite:///./hcp_crm.db` |

---

## 🐳 Docker (Optional — PostgreSQL)

If you want to use PostgreSQL instead of SQLite:

```bash
docker compose up -d
```

Then update `DATABASE_URL` in `.env`:
```
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/hcp_crm
```

---

## 📜 License

MIT — free to use, modify, and distribute.

---

*Built with ❤️ using FastAPI, LangGraph, React, and Groq AI*
