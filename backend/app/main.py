"""JudicialFlow API with JWT-protected, user-scoped case operations."""
import os
from uuid import uuid4

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from .schemas import CaseCreate, OptimizeRequest, ExplainRequest
from .engine import (
    fuzzy_priority, priority_band, explain_score, optimize_schedule,
    baseline_orders, schedule_cost,
)
from . import store
from .auth import router as auth_router, get_current_user

load_dotenv()

app = FastAPI(
    title="Judicial Case Prioritization API",
    version="1.1.0",
    description="Research prototype for transparent case scheduling support.",
)
origins = [
    x.strip()
    for x in os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",")
    if x.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(auth_router)

DEMO = [
    {"title":"Civil Property Dispute","case_type":"Civil","age_days":1200,"severity":6.5,"complexity":7,"public_interest":4,"vulnerability":3,"hearing_minutes":90,"status":"Pending"},
    {"title":"Senior Citizen Maintenance","case_type":"Family","age_days":600,"severity":7,"complexity":4,"public_interest":5,"vulnerability":9,"hearing_minutes":45,"status":"Pending"},
    {"title":"Commercial Contract Matter","case_type":"Commercial","age_days":240,"severity":5,"complexity":8,"public_interest":3,"vulnerability":2,"hearing_minutes":120,"status":"Under Review"},
    {"title":"Public Safety Petition","case_type":"Public Interest","age_days":90,"severity":9,"complexity":5,"public_interest":10,"vulnerability":6,"hearing_minutes":60,"status":"Pending"},
    {"title":"Tenant Eviction Dispute","case_type":"Civil","age_days":850,"severity":6,"complexity":4,"public_interest":3,"vulnerability":7,"hearing_minutes":60,"status":"Scheduled"},
]

def enrich(raw):
    case = dict(raw)
    case.setdefault("id", str(uuid4()))
    case["priority_score"] = fuzzy_priority(case)
    case["priority_band"] = priority_band(case["priority_score"])
    case["explanation"] = explain_score(case, case["priority_score"])
    return case

def seed_user_demo(user_id: str):
    """Create private demo cases only for a new user's own workspace."""
    if not store.get_all(user_id):
        for demo_case in DEMO:
            store.save(enrich(demo_case), user_id)

@app.get("/api/health")
def health():
    return {
        "status": "ok",
        "service": "Judicial Case Prioritization API",
        "database": "MongoDB configured" if store.collection() is not None else "in-memory demo mode",
        "ai": "OpenAI configured" if os.getenv("OPENAI_API_KEY") else "rule-based fallback",
    }

@app.get("/api/cases")
def list_cases(user=Depends(get_current_user)):
    seed_user_demo(user["id"])
    return store.get_all(user["id"])

@app.post("/api/cases", status_code=201)
def create_case(payload: CaseCreate, user=Depends(get_current_user)):
    return store.save(enrich(payload.model_dump()), user["id"])

@app.get("/api/cases/{case_id}")
def get_case(case_id: str, user=Depends(get_current_user)):
    case = store.get_one(case_id, user["id"])
    if not case:
        raise HTTPException(status_code=404, detail="Case not found")
    return case

@app.put("/api/cases/{case_id}")
def update_case(case_id: str, payload: CaseCreate, user=Depends(get_current_user)):
    existing = store.get_one(case_id, user["id"])
    if not existing:
        raise HTTPException(status_code=404, detail="Case not found")
    updated = enrich(payload.model_dump())
    updated["id"] = case_id
    return store.save(updated, user["id"])

@app.delete("/api/cases/{case_id}")
def remove_case(case_id: str, user=Depends(get_current_user)):
    if not store.delete(case_id, user["id"]):
        raise HTTPException(status_code=404, detail="Case not found")
    return {"deleted": True, "id": case_id}

@app.post("/api/optimize")
def optimize(payload: OptimizeRequest, user=Depends(get_current_user)):
    # Never trust case data submitted by the browser; optimize only this user's records.
    cases = store.get_all(user["id"])
    if not cases:
        raise HTTPException(status_code=400, detail="Add at least one case before optimizing")
    normalized = []
    for case in cases:
        item = dict(case)
        item["priority_score"] = float(item.get("priority_score", fuzzy_priority(item)))
        normalized.append(item)
    order, history = optimize_schedule(
        normalized, payload.population_size, payload.generations, payload.mutation_rate
    )
    baselines = baseline_orders(normalized)
    return {
        "algorithm": "Fuzzy scoring + Genetic Algorithm",
        "schedule": [
            {**normalized[index], "schedule_position": position + 1}
            for position, index in enumerate(order)
        ],
        "metrics": {
            "ga_weighted_delay": round(schedule_cost(order, normalized), 2),
            "baselines": {
                name: round(schedule_cost(indices, normalized), 2)
                for name, indices in baselines.items()
            },
            "generations": payload.generations,
            "population_size": payload.population_size,
        },
        "convergence": history,
        "disclaimer": "Research prototype using demo scoring assumptions. Not legal advice and not validated for real court scheduling.",
    }

@app.post("/api/ai/explain")
def ai_explain(payload: ExplainRequest, user=Depends(get_current_user)):
    case = store.get_one(payload.case_id, user["id"])
    if not case:
        raise HTTPException(status_code=404, detail="Case not found")
    key = os.getenv("OPENAI_API_KEY", "").strip()
    if payload.use_ai and key:
        try:
            from openai import OpenAI
            client = OpenAI(api_key=key)
            response = client.chat.completions.create(
                model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
                temperature=0.2,
                max_tokens=220,
                messages=[
                    {
                        "role": "system",
                        "content": "You are an explanatory assistant for a research prototype that prioritizes court hearing schedules. Never predict or recommend a legal outcome. Explain only the supplied numerical factors, mention uncertainty, and say a human court official must review scheduling decisions.",
                    },
                    {
                        "role": "user",
                        "content": (
                            "Explain this scheduling priority in plain language. "
                            f"Case type: {case.get('case_type')}; age days: {case.get('age_days')}; "
                            f"severity: {case.get('severity')}/10; complexity: {case.get('complexity')}/10; "
                            f"public interest: {case.get('public_interest')}/10; "
                            f"vulnerability: {case.get('vulnerability')}/10; "
                            f"score: {case.get('priority_score')}/100; band: {case.get('priority_band')}. "
                            "Do not infer facts not provided."
                        ),
                    },
                ],
            )
            return {"case_id": case["id"], "mode": "AI", "explanation": response.choices[0].message.content}
        except Exception:
            pass
    return {
        "case_id": case["id"],
        "mode": "Rule-based fallback",
        "explanation": case.get("explanation", explain_score(case, case.get("priority_score", 0))),
    }
