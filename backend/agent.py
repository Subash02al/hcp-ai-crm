"""
LangGraph-powered HCP CRM AI Agent.

Graph:
  START → router_node → [search_hcp | extract_entities | log_interaction | edit_interaction | schedule_followup] → respond_node → END

State carries: messages, hcp_id, hcp_name, extracted fields, tool results.
"""
import os
import json
import uuid
import re
from datetime import datetime, timezone, timedelta
from typing import Optional, Annotated, Any
from dotenv import load_dotenv

from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from langchain_groq import ChatGroq
from langgraph.graph import StateGraph, END
from langgraph.graph.message import add_messages

from sqlalchemy import select, or_
from models import AsyncSessionLocal, HCPProfile, InteractionLog

load_dotenv()

# ── LLM (lazy singleton) ──────────────────────────────────────────────────────
_llm_instance = None

def _get_llm():
    global _llm_instance
    if _llm_instance is None:
        api_key = os.getenv("GROQ_API_KEY")
        if not api_key:
            raise EnvironmentError(
                "GROQ_API_KEY is not set. Please add it to backend/.env"
            )
        _llm_instance = ChatGroq(
            model="llama-3.1-8b-instant",
            groq_api_key=api_key,
            temperature=0.2,
            max_tokens=2048,
        )
    return _llm_instance

# ── State Schema ──────────────────────────────────────────────────────────────
from typing import TypedDict, List

class AgentState(TypedDict):
    # Chat
    messages: Annotated[List[Any], add_messages]
    user_message: str
    ai_response: str

    # HCP context
    hcp_id:   Optional[str]
    hcp_name: Optional[str]

    # Extracted interaction fields
    interaction_fields: Optional[dict]
    drug_mentions:      Optional[List[str]]
    trial_mentions:     Optional[List[str]]
    follow_up_date:     Optional[str]
    follow_up_time:     Optional[str]
    ai_suggested_followups: Optional[List[str]]

    # Tool dispatch
    tool_to_call:       Optional[str]
    tool_result:        Optional[dict]

    # Saved interaction
    saved_interaction_id: Optional[str]
    interaction_edited:   bool

    # State patch for the frontend
    state_patch: dict


SYSTEM_PROMPT = """You are an AI-First CRM Agent for pharmaceutical field representatives managing Healthcare Professional (HCP) interactions.

Your capabilities:
1. search_hcp    – Find an HCP by name in the database
2. extract_entities – Pull drug names and trial mentions from conversation
3. log_interaction  – Save a new interaction to the CRM database
4. edit_interaction – Modify an existing logged interaction
5. schedule_followup – Parse and set a follow-up date/reminder

Given the user's message, respond with a JSON object:
{
  "intent": "<one of: search_hcp | extract_entities | log_interaction | edit_interaction | schedule_followup | chat>",
  "hcp_name": "<extracted doctor name or null>",
  "interaction_fields": {
    "interaction_type": "<Detail Visit | Follow-up | Sample Drop | CME Event | Phone Call | Email | null>",
    "summary": "<concise summary of the interaction>",
    "sentiment": "<Positive | Neutral | Skeptical | Interested | Busy | null>",
    "next_action": "<Send Brochure | Schedule CME | Drop Samples | Follow-up Call | Email Recap | No Action | null>",
    "date": "<YYYY-MM-DD or null (defaults to today if not provided)>",
    "time": "<24-hour format HH:MM (e.g. 14:30) or null (defaults to now)>",
    "attendees": "<names of attendees, attended persons, or who was there (or null)>",
    "outcomes": "<results, outcomes, or key takeaways or null>",
    "materials_shared": ["<list of brochures, decks, or materials shared>"],
    "samples_distributed": ["<list of samples given>"],
    "follow_up_actions": "<specific actions to take post-visit or null>"
  },
  "drug_mentions": ["<list of drug/compound names>"],
  "trial_mentions": ["<list of clinical trial names>"],
  "follow_up_date": "<ISO date string YYYY-MM-DD or null>",
  "follow_up_time": "<24-hour format HH:MM or null>",
  "follow_up_notes": "<notes for follow-up or null>",
  "ai_suggested_followups": ["<EXACTLY 2 sentence templates ending in a space, e.g. 'We discussed about ', 'The doctor asked to follow up about '>"],
  "edit_target_id": "<interaction ID to edit, or null>",
  "response_message": "<friendly, professional confirmation message to the rep in markdown>"
}

CRITICAL: You MUST respond ONLY with the raw JSON object. Do NOT wrap it in markdown block quotes (```json). Do NOT add any conversational text before or after (like "Here is the JSON"). Output ONLY the valid JSON brackets.

Today's date is: {today}
Current time is: {time}
Current HCP context: {hcp_context}

Rules:
- CRITICAL: If the user does not explicitly mention a field (like time, date, sentiment, interaction_type), you MUST output `null` for that field. Do NOT guess or provide defaults.
- Map "attended persons" or "who was there" to `attendees`. Map words like "result" to `outcomes`. Map words like "brochures" or "deck" to `materials_shared`.
- If the user provides discussion points (e.g. "We discussed about cancer"), map this to the `summary` field and set intent to `edit_interaction`.
- `ai_suggested_followups` MUST BE EXACTLY 2 ITEMS. They should be sentence starters ending with a space so the user can click them and finish typing (e.g. "We discussed about ", "Next steps are to "). DO NOT use blanks like "___". DO NOT provide the answers.
- If date/time are implied as 'now' or 'today', use the exact current date and time provided in the prompt. Otherwise, output `null`.
- Time MUST be in 24-hour HH:MM format (e.g. "14:30", not "02:30 PM").
- Always extract drug names into drug_mentions and clinical trials into trial_mentions.
- For relative dates like "next Tuesday", compute the exact date.
- If the user says "change", "update", "correct", or "add" (e.g., adding missing fields to an existing interaction), set intent to edit_interaction.
- Respond in markdown in response_message — be concise and confirm extracted data. Do NOT include the ai_suggested_followups in the response_message.
"""


def _today_str():
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")

def _time_str():
    return datetime.now(timezone.utc).strftime("%I:%M %p")

def _next_weekday(weekday_name: str) -> str:
    """Return the next occurrence of a weekday as YYYY-MM-DD string."""
    days = {"monday":0,"tuesday":1,"wednesday":2,"thursday":3,"friday":4,"saturday":5,"sunday":6}
    today = datetime.now(timezone.utc)
    target = days.get(weekday_name.lower(), 0)
    diff = (target - today.weekday() + 7) % 7 or 7
    return (today + timedelta(days=diff)).strftime("%Y-%m-%d")


# ── NODE: Router (LLM decides intent) ────────────────────────────────────────
def router_node(state: AgentState) -> AgentState:
    hcp_ctx = f"id={state.get('hcp_id')}, name={state.get('hcp_name')}" if state.get('hcp_id') else "None"
    prompt = SYSTEM_PROMPT.replace("{today}", _today_str()).replace("{time}", _time_str()).replace("{hcp_context}", hcp_ctx)

    messages = [
        SystemMessage(content=prompt),
        HumanMessage(content=state["user_message"]),
    ]

    response = _get_llm().invoke(messages)
    raw = response.content.strip()

    # Strip markdown code fences if present
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]
    raw = raw.strip()

    # If the model still hallucinates text around the JSON, extract the JSON block
    match = re.search(r'(\{.*\})', raw, re.DOTALL)
    if match:
        raw = match.group(1).strip()

    # Strip trailing commas that break json.loads
    raw = re.sub(r',\s*}', '}', raw)
    raw = re.sub(r',\s*]', ']', raw)

    try:
        parsed = json.loads(raw)
    except Exception:
        # Fallback: treat as plain chat
        parsed = {
            "intent": "chat",
            "response_message": raw,
            "drug_mentions": [],
            "trial_mentions": [],
            "interaction_fields": {},
        }

    int_fields = parsed.get("interaction_fields", {})
    if "materials_shared" in parsed and "materials_shared" not in int_fields:
        int_fields["materials_shared"] = parsed["materials_shared"]
    if "samples_distributed" in parsed and "samples_distributed" not in int_fields:
        int_fields["samples_distributed"] = parsed["samples_distributed"]

    # Resolve relative dates
    follow_up_date = parsed.get("follow_up_date")
    if follow_up_date and isinstance(follow_up_date, str) and follow_up_date != "null":
        if any(d in follow_up_date.lower() for d in ["monday","tuesday","wednesday","thursday","friday","saturday","sunday"]):
            # Extract weekday word
            for day in ["monday","tuesday","wednesday","thursday","friday","saturday","sunday"]:
                if day in follow_up_date.lower():
                    follow_up_date = _next_weekday(day)
                    break
    elif follow_up_date == "null":
        follow_up_date = None

    # Merge frontend state with AI extracted fields
    merged_fields = {**(state.get("interaction_fields") or {})}
    for k, v in int_fields.items():
        if v is not None and v != "" and v != [] and v != "null":
            merged_fields[k] = v

    follow_up_time = parsed.get("follow_up_time")
    if follow_up_time == "null":
        follow_up_time = None
        
    follow_up_notes = parsed.get("follow_up_notes")
    if follow_up_notes == "null":
        follow_up_notes = None

    return {
        **state,
        "tool_to_call":       parsed.get("intent", "chat"),
        "hcp_name":           parsed.get("hcp_name") if parsed.get("hcp_name") != "null" else state.get("hcp_name"),
        "interaction_fields": merged_fields,
        "drug_mentions":      parsed.get("drug_mentions", []) if parsed.get("drug_mentions") != "null" else [],
        "trial_mentions":     parsed.get("trial_mentions", []) if parsed.get("trial_mentions") != "null" else [],
        "follow_up_date":     follow_up_date,
        "follow_up_time":     follow_up_time,
        "follow_up_notes":    follow_up_notes,
        "ai_suggested_followups": parsed.get("ai_suggested_followups", [])[:2] if parsed.get("ai_suggested_followups") != "null" else [],
        "ai_response":        parsed.get("response_message", "") if parsed.get("response_message") != "null" else "",
        "state_patch":        {},
    }


# ── NODE: Search HCP ──────────────────────────────────────────────────────────
async def search_hcp_node(state: AgentState) -> AgentState:
    name = state.get("hcp_name", "")
    if not name:
        return {**state, "tool_result": {"error": "No HCP name to search"}}

    clean_name = name.replace("Dr.", "").replace("Dr ", "").strip()

    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(HCPProfile).where(
                or_(
                    HCPProfile.name.ilike(f"%{clean_name}%"),
                )
            ).limit(5)
        )
        hcps = result.scalars().all()

        if not hcps:
            # Auto-create if not found!
            new_hcp = HCPProfile(id=str(uuid.uuid4()), name=f"Dr. {clean_name}")
            session.add(new_hcp)
            await session.commit()
            
            patch = {
                "hcp": {"id": new_hcp.id, "name": new_hcp.name, "specialty": None, "location": None},
                "interaction_fields": {**(state.get("interaction_fields") or {}), "hcp_id": new_hcp.id, "hcp_name": new_hcp.name},
            }
            
            return {
                **state,
                "hcp_id": new_hcp.id,
                "hcp_name": new_hcp.name,
                "tool_result": {"found": False, "created": True, "hcp": new_hcp.id},
                "ai_response": state["ai_response"] + f"\n\n⚠️ No profile found for **{name}**. I automatically created a new profile for **{new_hcp.name}** and linked it to this draft.",
                "state_patch": patch,
            }

        hcp = hcps[0]  # Best match
        
        # Look up the latest interaction to pre-fill the form
        result = await session.execute(
            select(InteractionLog)
            .where(InteractionLog.hcp_id == hcp.id)
            .order_by(InteractionLog.created_at.desc())
            .limit(1)
        )
        latest_interaction = result.scalars().first()

        patch = {
            "hcp": {"id": hcp.id, "name": hcp.name, "specialty": hcp.specialty, "location": hcp.location},
            "interaction_fields": {**(state.get("interaction_fields") or {}), "hcp_id": hcp.id, "hcp_name": hcp.name},
        }

        if latest_interaction:
            patch["interaction_fields"].update({
                "interaction_type": latest_interaction.interaction_type,
                "summary": latest_interaction.summary,
                "sentiment": latest_interaction.sentiment,
                "next_action": latest_interaction.next_action,
                "date": latest_interaction.date,
                "time": latest_interaction.time,
                "attendees": latest_interaction.attendees,
                "materials_shared": latest_interaction.materials_shared,
                "samples_distributed": latest_interaction.samples_distributed,
                "outcomes": latest_interaction.outcomes,
                "follow_up_actions": latest_interaction.follow_up_actions,
                "follow_up_date": latest_interaction.follow_up_date,
                "follow_up_time": latest_interaction.follow_up_time,
                "follow_up_notes": latest_interaction.follow_up_notes,
            })
            patch["saved_interaction_id"] = latest_interaction.id

    return {
        **state,
        "hcp_id":      hcp.id,
        "hcp_name":    hcp.name,
        "tool_result": {"found": True, "hcp": hcp.id},
        "state_patch": patch,
    }


# ── NODE: Extract Medical Entities ────────────────────────────────────────────
def extract_entities_node(state: AgentState) -> AgentState:
    """Entities were already extracted by the router LLM — just build the patch."""
    patch = {}
    if state.get("drug_mentions"):
        patch["drug_mentions"] = state["drug_mentions"]
    if state.get("trial_mentions"):
        patch["trial_mentions"] = state["trial_mentions"]

    return {**state, "state_patch": {**state.get("state_patch", {}), **patch}}


# ── HELPER: Resolve HCP ID by Name ───────────────────────────────────────────
async def _resolve_hcp(state: AgentState) -> tuple[Optional[str], Optional[str], Optional[dict]]:
    """Resolves HCP context. If hcp_id is missing, looks up by name."""
    hcp_id = state.get("hcp_id")
    hcp_name = state.get("hcp_name")

    if hcp_id:
        return hcp_id, hcp_name, None

    if not hcp_name:
        return None, None, None

    clean_name = hcp_name.replace("Dr.", "").replace("Dr ", "").strip()
    if not clean_name:
        return None, None, None

    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(HCPProfile).where(
                or_(
                    HCPProfile.name.ilike(f"%{clean_name}%"),
                )
            ).limit(1)
        )
        hcp = result.scalars().first()

    if hcp:
        patch = {
            "hcp": {"id": hcp.id, "name": hcp.name, "specialty": hcp.specialty, "location": hcp.location},
            "interaction_fields": {**(state.get("interaction_fields") or {}), "hcp_id": hcp.id, "hcp_name": hcp.name},
        }
        return hcp.id, hcp.name, patch

    return None, None, None


async def log_interaction_node(state: AgentState) -> AgentState:
    hcp_id, hcp_name, hcp_patch = await _resolve_hcp(state)
    
    # Auto-create HCP if it doesn't exist but we extracted a name
    if not hcp_id and state.get("hcp_name"):
        clean_name = state.get("hcp_name").replace("Dr.", "").replace("Dr ", "").strip()
        if clean_name:
            async with AsyncSessionLocal() as session:
                new_hcp = HCPProfile(id=str(uuid.uuid4()), name=f"Dr. {clean_name}")
                session.add(new_hcp)
                await session.commit()
                hcp_id = new_hcp.id
                hcp_name = new_hcp.name
                hcp_patch = {
                    "hcp": {"id": hcp_id, "name": hcp_name, "specialty": None, "location": None},
                    "interaction_fields": {**(state.get("interaction_fields") or {}), "hcp_id": hcp_id, "hcp_name": hcp_name},
                }

    if not hcp_id:
        return {
            **state,
            "ai_response": state["ai_response"] + f"\n\n❌ Cannot log — HCP not identified. Please mention the doctor's name.",
        }

    patch = state.get("state_patch", {})
    if hcp_patch:
        patch = {**patch, **hcp_patch}
        if "interaction_fields" in patch and "interaction_fields" in hcp_patch:
            patch["interaction_fields"] = {**patch["interaction_fields"], **hcp_patch["interaction_fields"]}

    fields = state.get("interaction_fields") or {}
    
    # Defaults
    date_val = fields.get("date")
    if not date_val: date_val = _today_str()
    time_val = fields.get("time")
    if not time_val: time_val = _time_str()

    interaction = InteractionLog(
        id               = str(uuid.uuid4()),
        hcp_id           = hcp_id,
        interaction_type = fields.get("interaction_type") or "Detail Visit",
        summary          = fields.get("summary") or state["user_message"],
        drug_mentions    = state.get("drug_mentions", []),
        trial_mentions   = state.get("trial_mentions", []),
        sentiment        = fields.get("sentiment") or "Interested",
        follow_up_date   = state.get("follow_up_date"),
        follow_up_time   = state.get("follow_up_time"),
        follow_up_notes  = state.get("follow_up_notes"),
        next_action      = fields.get("next_action") or "No Action",
        date             = date_val,
        time             = time_val,
        attendees        = fields.get("attendees"),
        materials_shared = fields.get("materials_shared", []),
        samples_distributed = fields.get("samples_distributed", []),
        outcomes         = fields.get("outcomes"),
        follow_up_actions = fields.get("follow_up_actions"),
        ai_suggested_followups = state.get("ai_suggested_followups", []),
    )

    async with AsyncSessionLocal() as session:
        session.add(interaction)
        await session.commit()

    patch = {
        **patch,
        "saved_interaction_id": interaction.id,
        "interaction_fields": {
            **fields,
            "hcp_id":         hcp_id,
            "hcp_name":       hcp_name,
            "follow_up_date": state.get("follow_up_date"),
            "follow_up_time": state.get("follow_up_time"),
            "follow_up_notes": state.get("follow_up_notes"),
            "date": date_val,
            "time": time_val,
            "ai_suggested_followups": state.get("ai_suggested_followups", []),
        },
        "drug_mentions":  state.get("drug_mentions", []),
        "trial_mentions": state.get("trial_mentions", []),
        "ai_suggested_followups": state.get("ai_suggested_followups", []),
    }

    return {
        **state,
        "hcp_id":               hcp_id,
        "hcp_name":             hcp_name,
        "saved_interaction_id": interaction.id,
        "state_patch":          patch,
        "tool_result":          {"saved": True, "id": interaction.id},
    }


# ── NODE: Edit Interaction ────────────────────────────────────────────────────
async def edit_interaction_node(state: AgentState) -> AgentState:
    hcp_id, hcp_name, hcp_patch = await _resolve_hcp(state)
    if not hcp_id:
        return {**state, "ai_response": state["ai_response"] + "\n\n❌ Cannot edit — HCP not identified."}

    patch = state.get("state_patch", {})
    if hcp_patch:
        patch = {**patch, **hcp_patch}
        if "interaction_fields" in patch and "interaction_fields" in hcp_patch:
            patch["interaction_fields"] = {**patch["interaction_fields"], **hcp_patch["interaction_fields"]}

    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(InteractionLog)
            .where(InteractionLog.hcp_id == hcp_id)
            .order_by(InteractionLog.created_at.desc())
            .limit(1)
        )
        interaction = result.scalars().first()

        if not interaction:
            return {**state, "ai_response": state["ai_response"] + "\n\n❌ No existing interaction found to edit."}

        fields = state.get("interaction_fields") or {}
        if fields.get("interaction_type"):  interaction.interaction_type = fields["interaction_type"]
        if fields.get("summary"):
            existing = interaction.summary or ""
            if fields["summary"] not in existing:
                interaction.summary = f"{existing}, {fields['summary']}" if existing else fields["summary"]
        if fields.get("sentiment"):         interaction.sentiment        = fields["sentiment"]
        if fields.get("next_action"):       interaction.next_action      = fields["next_action"]
        if state.get("follow_up_date"):     interaction.follow_up_date   = state["follow_up_date"]
        if state.get("follow_up_time"):     interaction.follow_up_time   = state["follow_up_time"]
        if state.get("follow_up_notes"):
            existing = interaction.follow_up_notes or ""
            val = state["follow_up_notes"]
            if val not in existing:
                interaction.follow_up_notes = f"{existing}, {val}" if existing else val
        
        if state.get("drug_mentions"):      
            existing = interaction.drug_mentions or []
            val = state["drug_mentions"]
            if isinstance(val, str): val = [val]
            interaction.drug_mentions = list(set(existing + val))
        if state.get("trial_mentions"):     
            existing = interaction.trial_mentions or []
            val = state["trial_mentions"]
            if isinstance(val, str): val = [val]
            interaction.trial_mentions = list(set(existing + val))
        
        if fields.get("date"):              interaction.date             = fields["date"]
        if fields.get("time"):              interaction.time             = fields["time"]
        if fields.get("attendees"):         interaction.attendees        = fields["attendees"]
        if fields.get("outcomes"):
            existing = interaction.outcomes or ""
            val = fields["outcomes"]
            if val not in existing:
                interaction.outcomes = f"{existing}, {val}" if existing else val
        if fields.get("follow_up_actions"):
            existing = interaction.follow_up_actions or ""
            val = fields["follow_up_actions"]
            if val not in existing:
                interaction.follow_up_actions = f"{existing}, {val}" if existing else val
        
        if fields.get("materials_shared"):  
            existing = interaction.materials_shared or []
            val = fields["materials_shared"]
            if isinstance(val, str): val = [val]
            interaction.materials_shared = list(set(existing + val))
        if fields.get("samples_distributed"): 
            existing = interaction.samples_distributed or []
            val = fields["samples_distributed"]
            if isinstance(val, str): val = [val]
            interaction.samples_distributed = list(set(existing + val))
        if state.get("ai_suggested_followups"): 
            interaction.ai_suggested_followups = state["ai_suggested_followups"]

        await session.commit()

    patch = {
        **patch,
        "interaction_edited": True,
        "interaction_fields": {
            **fields,
            "hcp_id":         hcp_id,
            "hcp_name":       hcp_name,
            "follow_up_date": state.get("follow_up_date"),
            "follow_up_time": state.get("follow_up_time"),
        },
    }

    return {
        **state,
        "hcp_id":             hcp_id,
        "hcp_name":           hcp_name,
        "interaction_edited": True,
        "state_patch":        patch,
        "tool_result":        {"edited": True, "id": interaction.id},
    }


# ── NODE: Schedule Follow-up ──────────────────────────────────────────────────
async def schedule_followup_node(state: AgentState) -> AgentState:
    hcp_id, hcp_name, hcp_patch = await _resolve_hcp(state)
    date = state.get("follow_up_date")
    time_val = state.get("follow_up_time")
    notes = state.get("follow_up_notes", "")

    patch = state.get("state_patch", {})
    if hcp_patch:
        patch = {**patch, **hcp_patch}
        if "interaction_fields" in patch and "interaction_fields" in hcp_patch:
            patch["interaction_fields"] = {**patch["interaction_fields"], **hcp_patch["interaction_fields"]}

    patch = {
        **patch,
        "interaction_fields": {
            **(patch.get("interaction_fields") or state.get("interaction_fields") or {}),
            "follow_up_date": date,
            "follow_up_time": time_val,
            "follow_up_notes": notes,
        },
    }

    return {
        **state,
        "hcp_id":      hcp_id or state.get("hcp_id"),
        "hcp_name":    hcp_name or state.get("hcp_name"),
        "state_patch": patch,
        "tool_result": {"scheduled": True, "date": date},
    }


# ── NODE: Respond ─────────────────────────────────────────────────────────────
def respond_node(state: AgentState) -> AgentState:
    """Finalize state_patch and pass back the AI message."""
    patch = state.get("state_patch", {})

    # Ensure HCP data in patch if we have it
    if state.get("hcp_id") and "hcp" not in patch:
        patch["hcp"] = {
            "id": state["hcp_id"],
            "name": state.get("hcp_name"),
            "specialty": None,
            "location": None,
        }

    return {**state, "state_patch": patch}


# ── ROUTING LOGIC ─────────────────────────────────────────────────────────────
def route_intent(state: AgentState) -> str:
    intent = state.get("tool_to_call", "chat")
    ROUTE_MAP = {
        "search_hcp":       "search_hcp",
        "extract_entities": "extract_entities",
        "log_interaction":  "log_interaction",
        "edit_interaction": "edit_interaction",
        "schedule_followup":"schedule_followup",
    }
    return ROUTE_MAP.get(intent, "respond")


# ── BUILD GRAPH ───────────────────────────────────────────────────────────────
def build_graph():
    graph = StateGraph(AgentState)

    graph.add_node("router",           router_node)
    graph.add_node("search_hcp",       search_hcp_node)
    graph.add_node("extract_entities", extract_entities_node)
    graph.add_node("log_interaction",  log_interaction_node)
    graph.add_node("edit_interaction", edit_interaction_node)
    graph.add_node("schedule_followup",schedule_followup_node)
    graph.add_node("respond",          respond_node)

    graph.set_entry_point("router")

    graph.add_conditional_edges(
        "router",
        route_intent,
        {
            "search_hcp":        "search_hcp",
            "extract_entities":  "extract_entities",
            "log_interaction":   "log_interaction",
            "edit_interaction":  "edit_interaction",
            "schedule_followup": "schedule_followup",
            "respond":           "respond",
        },
    )

    # All tool nodes route to respond then END
    for node in ["search_hcp", "extract_entities", "log_interaction", "edit_interaction", "schedule_followup"]:
        graph.add_edge(node, "respond")

    graph.add_edge("respond", END)

    return graph.compile()


agent_graph = build_graph()
