"""
FastAPI Application — HCP AI CRM Backend

Endpoints:
  POST /api/chat              → LangGraph agent
  GET  /api/hcps              → Search HCPs
  GET  /api/hcps/{id}         → Get single HCP
  GET  /api/interactions      → List interactions (filtered by hcp_id)
  POST /api/interactions      → Create interaction
  PUT  /api/interactions/{id} → Update interaction
"""
import os
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Optional, List
from sqlalchemy import select, or_
from sqlalchemy.orm import selectinload
import uuid

from models import init_db, AsyncSessionLocal, HCPProfile, InteractionLog
from agent import agent_graph


# ── Lifespan (startup/shutdown) ───────────────────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    print("[OK] Database initialized")
    yield


# ── App ───────────────────────────────────────────────────────────────────────
app = FastAPI(
    title="HCP AI CRM API",
    description="AI-powered Healthcare Professional CRM for pharma field reps",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Pydantic Schemas ──────────────────────────────────────────────────────────
class ChatRequest(BaseModel):
    message:       str
    session_id:    Optional[str] = None
    current_state: Optional[dict] = Field(default_factory=dict)

class ChatResponse(BaseModel):
    message:     str
    state_patch: dict = Field(default_factory=dict)
    session_id:  str

class HCPOut(BaseModel):
    id:        str
    name:      str
    specialty: Optional[str] = None
    location:  Optional[str] = None
    npi:       Optional[str] = None
    email:     Optional[str] = None

class InteractionIn(BaseModel):
    hcp_id:           str
    interaction_type: Optional[str] = None
    summary:          Optional[str] = None
    drug_mentions:    List[str] = []
    trial_mentions:   List[str] = []
    sentiment:        Optional[str] = None
    follow_up_date:   Optional[str] = None
    follow_up_time:   Optional[str] = None
    follow_up_notes:  Optional[str] = None
    next_action:      Optional[str] = None
    
    # New simplified interaction fields
    date:             Optional[str] = None
    time:             Optional[str] = None
    attendees:        Optional[str] = None
    materials_shared: List[str] = []
    samples_distributed: List[str] = []
    outcomes:         Optional[str] = None
    follow_up_actions: Optional[str] = None
    ai_suggested_followups: List[str] = []

class InteractionOut(InteractionIn):
    id:         str
    created_at: str
    updated_at: str


# ── /api/chat ─────────────────────────────────────────────────────────────────
@app.post("/api/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    current = request.current_state or {}

    # Build initial agent state
    initial_state = {
        "messages":           [],
        "user_message":       request.message,
        "ai_response":        "",
        "hcp_id":             current.get("hcp_id"),
        "hcp_name":           current.get("hcp_name"),
        "interaction_fields": current,
        "drug_mentions":      [],
        "trial_mentions":     [],
        "follow_up_date":     None,
        "follow_up_time":     None,
        "follow_up_notes":    None,
        "tool_to_call":       None,
        "tool_result":        None,
        "saved_interaction_id": None,
        "interaction_edited": False,
        "state_patch":        {},
    }

    try:
        result = await agent_graph.ainvoke(initial_state)
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Agent error: {str(e)}")

    return ChatResponse(
        message=result.get("ai_response", "I processed your request."),
        state_patch=result.get("state_patch", {}),
        session_id=request.session_id or str(uuid.uuid4()),
    )


# ── /api/hcps ─────────────────────────────────────────────────────────────────
@app.get("/api/hcps", response_model=List[HCPOut])
async def search_hcps(q: Optional[str] = Query(None)):
    async with AsyncSessionLocal() as session:
        query = select(HCPProfile)
        if q:
            query = query.where(
                or_(
                    HCPProfile.name.ilike(f"%{q}%"),
                    HCPProfile.specialty.ilike(f"%{q}%"),
                    HCPProfile.location.ilike(f"%{q}%"),
                )
            )
        result = await session.execute(query.limit(20))
        hcps = result.scalars().all()
    return [HCPOut(id=h.id, name=h.name, specialty=h.specialty, location=h.location, npi=h.npi, email=h.email) for h in hcps]


@app.get("/api/hcps/{hcp_id}", response_model=HCPOut)
async def get_hcp(hcp_id: str):
    async with AsyncSessionLocal() as session:
        hcp = await session.get(HCPProfile, hcp_id)
    if not hcp:
        raise HTTPException(status_code=404, detail="HCP not found")
    return HCPOut(id=hcp.id, name=hcp.name, specialty=hcp.specialty, location=hcp.location, npi=hcp.npi, email=hcp.email)


# ── /api/interactions ─────────────────────────────────────────────────────────
@app.get("/api/interactions", response_model=List[InteractionOut])
async def list_interactions(hcp_id: Optional[str] = Query(None)):
    async with AsyncSessionLocal() as session:
        query = select(InteractionLog)
        if hcp_id:
            query = query.where(InteractionLog.hcp_id == hcp_id)
        query = query.order_by(InteractionLog.created_at.desc()).limit(50)
        result = await session.execute(query)
        logs = result.scalars().all()
    return [
        InteractionOut(
            id=l.id, hcp_id=l.hcp_id,
            interaction_type=l.interaction_type,
            summary=l.summary,
            drug_mentions=l.drug_mentions or [],
            trial_mentions=l.trial_mentions or [],
            sentiment=l.sentiment,
            follow_up_date=l.follow_up_date,
            follow_up_time=l.follow_up_time,
            follow_up_notes=l.follow_up_notes,
            next_action=l.next_action,
            created_at=l.created_at.isoformat(),
            updated_at=l.updated_at.isoformat(),
        ) for l in logs
    ]


@app.post("/api/interactions", response_model=InteractionOut, status_code=201)
async def create_interaction(data: InteractionIn):
    async with AsyncSessionLocal() as session:
        hcp = await session.get(HCPProfile, data.hcp_id)
        if not hcp:
            raise HTTPException(status_code=404, detail="HCP not found")

        log = InteractionLog(
            id               = str(uuid.uuid4()),
            hcp_id           = data.hcp_id,
            interaction_type = data.interaction_type,
            summary          = data.summary,
            drug_mentions    = data.drug_mentions,
            trial_mentions   = data.trial_mentions,
            sentiment        = data.sentiment,
            follow_up_date   = data.follow_up_date,
            follow_up_time   = data.follow_up_time,
            follow_up_notes  = data.follow_up_notes,
            next_action      = data.next_action,
        )
        session.add(log)
        await session.commit()

    return InteractionOut(
        id=log.id, hcp_id=log.hcp_id,
        interaction_type=log.interaction_type,
        summary=log.summary,
        drug_mentions=log.drug_mentions or [],
        trial_mentions=log.trial_mentions or [],
        sentiment=log.sentiment,
        follow_up_date=log.follow_up_date,
        follow_up_time=log.follow_up_time,
        follow_up_notes=log.follow_up_notes,
        next_action=log.next_action,
        created_at=log.created_at.isoformat(),
        updated_at=log.updated_at.isoformat(),
    )


@app.put("/api/interactions/{interaction_id}", response_model=InteractionOut)
async def update_interaction(interaction_id: str, data: InteractionIn):
    async with AsyncSessionLocal() as session:
        log = await session.get(InteractionLog, interaction_id)
        if not log:
            raise HTTPException(status_code=404, detail="Interaction not found")

        log.interaction_type = data.interaction_type or log.interaction_type
        log.summary          = data.summary or log.summary
        log.drug_mentions    = data.drug_mentions or log.drug_mentions
        log.trial_mentions   = data.trial_mentions or log.trial_mentions
        log.sentiment        = data.sentiment or log.sentiment
        log.follow_up_date   = data.follow_up_date or log.follow_up_date
        log.follow_up_time   = data.follow_up_time or log.follow_up_time
        log.follow_up_notes  = data.follow_up_notes or log.follow_up_notes
        log.next_action      = data.next_action or log.next_action

        await session.commit()

    return InteractionOut(
        id=log.id, hcp_id=log.hcp_id,
        interaction_type=log.interaction_type,
        summary=log.summary,
        drug_mentions=log.drug_mentions or [],
        trial_mentions=log.trial_mentions or [],
        sentiment=log.sentiment,
        follow_up_date=log.follow_up_date,
        follow_up_time=log.follow_up_time,
        follow_up_notes=log.follow_up_notes,
        next_action=log.next_action,
        created_at=log.created_at.isoformat(),
        updated_at=log.updated_at.isoformat(),
    )


# ── Health check ──────────────────────────────────────────────────────────────
@app.get("/api/health")
async def health():
    return {"status": "ok", "service": "HCP AI CRM", "version": "1.0.0"}

# Triggering reload

