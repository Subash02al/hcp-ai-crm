# 🏥 HCP AI CRM — Log Interaction Screen

> **AI-First CRM for Healthcare Professionals (HCP) — Built with LangGraph, Groq LLM, FastAPI & React**

This project implements the **"Log Interaction Screen"** of an AI-first CRM system designed for pharmaceutical field representatives. Users can log HCP interactions through either a **structured form** or a **conversational AI chat interface**. The AI agent (powered by **LangGraph + Groq**) understands natural language, extracts structured data, and manages the full interaction lifecycle.

---

## 🏗️ Tech Stack

| Layer | Technology |
|-------|------------|
| **Frontend** | React 18, Redux Toolkit, Vite, TailwindCSS, Google Inter font |
| **Backend** | Python, FastAPI |
| **AI Agent** | LangGraph (stateful agent graph) |
| **LLM** | Groq — `gemma2-9b-it` / `llama-3.1-8b-instant` |
| **Database** | PostgreSQL (production) / SQLite (development) |
| **ORM** | SQLAlchemy (async) |

---

## 🧠 LangGraph AI Agent — Architecture & Tools

The LangGraph agent acts as the **central intelligence layer** of the CRM. It receives natural language messages from the field rep, classifies the intent, extracts structured data using the LLM, and dispatches to the appropriate tool node. The result is then sent back to the frontend as a state patch that auto-fills the interaction form.

### Agent Graph Flow

```
START → router_node (LLM classifies intent & extracts entities)
         │
         ├── 🔍 search_hcp         → Find or create HCP profiles
         ├── 🧬 extract_entities   → Extract drug names & clinical trials
         ├── 📝 log_interaction    → Save a new interaction to the database
         ├── ✏️ edit_interaction   → Modify an existing logged interaction
         ├── 📅 schedule_followup  → Parse & set follow-up date/time
         └── 💬 chat               → General conversation
         │
         → respond_node (finalize state patch for frontend)
         → END
```

### The 5 LangGraph Tools

#### 1. 🔍 Search HCP (`search_hcp`)
- **Purpose:** Finds an HCP profile by name in the database using fuzzy matching.
- **How it works:** When the user mentions a doctor's name (e.g., "I met Dr. Patel"), the LLM extracts the name, and this tool queries the `hcp_profiles` table using `ILIKE` search. If no match is found, it **auto-creates** a new HCP profile and links it to the current session.
- **Returns:** HCP profile data (id, name, specialty, location) + latest interaction history for form pre-fill.

#### 2. 📝 Log Interaction (`log_interaction`)
- **Purpose:** Captures and saves a complete interaction record to the database.
- **How it works:** The LLM parses the user's natural language message and extracts structured fields:
  - **Interaction type** (Detail Visit, Follow-up, Sample Drop, CME Event, Phone Call, Email)
  - **Summary** — concise description of the conversation
  - **Sentiment** (Positive, Neutral, Skeptical, Interested, Busy)
  - **Drug mentions** — extracted pharmaceutical names (e.g., Atorvastatin, Lipitor)
  - **Clinical trial mentions** — extracted trial names
  - **Materials shared** — brochures, decks shared during the visit
  - **Samples distributed** — product samples given
  - **Attendees, outcomes, next actions**
  - **Date & time** — parsed from natural language or defaults to current timestamp
- **Example:** User says *"Visited Dr. Chen today, discussed Atorvastatin, she was interested, shared the cardiac brochure"* → the tool extracts all fields and saves a new `InteractionLog` row.

#### 3. ✏️ Edit Interaction (`edit_interaction`)
- **Purpose:** Modifies an existing logged interaction without creating a duplicate.
- **How it works:** When the user says "change", "update", "correct", or "add" something, the LLM sets the intent to `edit_interaction`. The tool fetches the most recent interaction for the current HCP and applies only the changed fields. 
- **Smart merging rules:**
  - `summary` — new text is appended (comma-separated), not overwritten
  - `drug_mentions` / `trial_mentions` — new items are merged with existing lists (deduplicated)
  - `materials_shared` / `samples_distributed` — merged with deduplication
  - Other fields (sentiment, type, date, time) — overwritten with the new value
- **Example:** User says *"Also add that I distributed Lipitor 10mg samples"* → the tool appends `Lipitor 10mg` to the existing interaction's `samples_distributed` list.

#### 4. 🧬 Extract Entities (`extract_entities`)
- **Purpose:** Identifies and extracts medical entities (drug names and clinical trial names) from conversation text.
- **How it works:** The LLM scans the user message and pulls out:
  - **Drug/compound names** → stored in `drug_mentions` (e.g., Atorvastatin, Metformin, Lipitor)
  - **Clinical trial names** → stored in `trial_mentions` (e.g., ODYSSEY Outcomes, FOURIER Trial)
- These extracted entities are sent back as a state patch to the frontend, populating the form fields automatically.
- **Example:** User says *"We talked about the FOURIER trial results for Repatha"* → extracts `["Repatha"]` as drug mentions and `["FOURIER"]` as trial mentions.

#### 5. 📅 Schedule Follow-up (`schedule_followup`)
- **Purpose:** Parses follow-up scheduling information from natural language and sets reminders.
- **How it works:** The LLM extracts:
  - **Follow-up date** — supports absolute dates ("July 15") and relative dates ("next Tuesday", "in 3 days")
  - **Follow-up time** — in 24-hour format (e.g., "14:30")
  - **Follow-up notes** — context for the reminder
- Relative date computation is handled server-side (e.g., "next Wednesday" → calculates the exact `YYYY-MM-DD`).
- **Example:** User says *"Schedule a follow-up with Dr. Chen next Tuesday at 2 PM to discuss trial results"* → sets `follow_up_date: "2026-07-15"`, `follow_up_time: "14:00"`, `follow_up_notes: "discuss trial results"`.

---

## 📁 Project Structure

```
hcp-ai-crm/
├── backend/
│   ├── main.py              # FastAPI app — API routes, CORS, lifespan
│   ├── agent.py             # LangGraph agent — router node, 5 tool nodes, graph
│   ├── models.py            # SQLAlchemy models (HCPProfile, InteractionLog)
│   ├── alter_db.py          # Database migration helper
│   ├── requirements.txt     # Python dependencies
│   └── .env.example         # Environment variable template
│
├── frontend/
│   ├── src/
│   │   ├── App.jsx          # Root application component
│   │   ├── main.jsx         # React entry point with Redux Provider
│   │   ├── index.css        # Global styles (Google Inter font)
│   │   ├── api/
│   │   │   └── apiClient.js # Axios HTTP client for backend API
│   │   ├── components/
│   │   │   ├── Header.jsx        # App header / navigation bar
│   │   │   ├── Sidebar.jsx       # HCP list panel
│   │   │   ├── LogFormPanel.jsx   # Structured interaction form (left)
│   │   │   ├── ChatPanel.jsx      # AI chat interface (right)
│   │   │   └── MessageBubble.jsx  # Chat message bubble component
│   │   └── store/
│   │       ├── store.js      # Redux store configuration
│   │       ├── chatSlice.js  # Chat messages state
│   │       └── hcpSlice.js   # HCP & interaction state
│   ├── package.json
│   └── vite.config.js
│
├── docker-compose.yml       # PostgreSQL database service
├── .gitignore
└── README.md
```

---

## 🚀 How to Run

### Prerequisites

| Tool | Version |
|------|---------|
| **Python** | 3.11+ |
| **Node.js** | 20.x+ |
| **npm** | 10.x+ |
| **Git** | Any recent |

Get a free **Groq API key** at [console.groq.com](https://console.groq.com/).

### Step 1 — Clone the Repository

```bash
git clone https://github.com/Subash02al/hcp-ai-crm.git
cd hcp-ai-crm
```

### Step 2 — Start the Backend

```bash
cd backend

# Create virtual environment
python -m venv .venv

# Activate it (Windows)
.\.venv\Scripts\activate
# On macOS/Linux: source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Set up environment variables
cp .env.example .env
# Open .env and paste your GROQ_API_KEY

# Run the server
uvicorn main:app --reload --port 8000
```

Backend runs at → **http://localhost:8000**  
Swagger API docs → **http://localhost:8000/docs**

### Step 3 — Start the Frontend

```bash
cd ../frontend

# Install dependencies
npm install

# Run the dev server
npm run dev
```

Frontend runs at → **http://localhost:5173**

### Step 4 — Use the Application

1. Open **http://localhost:5173** in your browser.
2. Select an HCP from the sidebar (demo profiles are pre-seeded on first startup).
3. Use the **AI Chat Panel** (right side) to log interactions in natural language, e.g.:
   > *"I visited Dr. Sarah Chen today. We discussed Atorvastatin for cardiac patients. She was very interested. I shared the clinical brochure and dropped samples of Lipitor 10mg."*
4. The AI extracts all fields and auto-fills the **Interaction Form** (left side).
5. You can also directly fill the structured form and submit.

---

## 🔌 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/chat` | Send a message to the LangGraph AI agent |
| `GET` | `/api/hcps?q=` | Search HCP profiles by name/specialty/location |
| `GET` | `/api/hcps/{id}` | Get a single HCP profile |
| `GET` | `/api/interactions?hcp_id=` | List interactions for an HCP |
| `POST` | `/api/interactions` | Create a new interaction |
| `PUT` | `/api/interactions/{id}` | Update an existing interaction |
| `GET` | `/api/health` | Health check |

---

## ⚙️ Environment Variables

Create a `.env` file in the `backend/` directory:

```env
GROQ_API_KEY=your_groq_api_key_here
DATABASE_URL=sqlite+aiosqlite:///./hcp_crm.db
```

For PostgreSQL (production), run `docker compose up -d` and use:
```env
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/hcp_crm
```

---

## 📜 License

MIT

---

*Built with FastAPI, LangGraph, React, Redux, and Groq AI*
