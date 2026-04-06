"""
ClinAssist OpenEnv — app.py  (v2)
Fixes applied:
  #2  reset-before-step guard with clean HTTP 400
  #9  session isolation via session_id — no shared state between users
  #13 patients cached at startup, not re-read per request
  #14 /openenv-info returns spec fields including space_url
"""

import os, uuid, json

# ── Environment Variables ──────────────────────────────────────────────────────
# Required for deployment and LLM calls
HF_TOKEN     = os.environ.get("HF_TOKEN",       "")
API_BASE_URL = os.environ.get("API_BASE_URL",   "https://api.x.ai/v1")
MODEL_NAME   = os.environ.get("MODEL_NAME",     "grok-beta")
from fastapi import FastAPI, HTTPException, Header
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, HTMLResponse
from pydantic import BaseModel
from typing import Optional

from environment import ClinAssistEnv, Action, LAB_RANGES, get_lab_status, ReasoningEngine, ModelCompareResult

app = FastAPI(
    title="ClinAssist OpenEnv",
    description="Clinical EHR Assistant — AI agent environment",
    version="2.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Fix #13: cache patients at startup
_PATIENTS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "patients.json")
with open(_PATIENTS_PATH) as f:
    _PATIENTS_CACHE: list = json.load(f)

# Fix #9: per-session environment instances
_sessions: dict[str, dict[int, ClinAssistEnv]] = {}

def get_session_envs(session_id: str) -> dict[int, ClinAssistEnv]:
    if session_id not in _sessions:
        _sessions[session_id] = {
            1: ClinAssistEnv(task_id=1),
            2: ClinAssistEnv(task_id=2),
            3: ClinAssistEnv(task_id=3),
        }
    return _sessions[session_id]

def cleanup_old_sessions(max_sessions: int = 50):
    """Keep memory usage bounded."""
    if len(_sessions) > max_sessions:
        oldest = list(_sessions.keys())[0]
        del _sessions[oldest]

# ── Request Models ────────────────────────────────────────────────────────────

class ResetRequest(BaseModel):
    task_id:    int = 1
    patient_id: Optional[str] = None
    seed:       Optional[int] = None
    session_id: Optional[str] = None

class StepRequest(BaseModel):
    task_id:         int = 1
    suggested_tests: Optional[list[str]] = None
    critical_flags:  Optional[list[str]] = None
    clinical_note:   Optional[str]       = None
    session_id:      Optional[str]       = None

class NewPatientRequest(BaseModel):
    """Allow user to submit a custom patient (not hardcoded)."""
    symptoms:   list[str]
    age:        int
    pain_type:  str = "none"
    duration:   str = "unknown"
    history:    list[str] = []
    vitals_bp:  str = "120/80"
    vitals_hr:  int = 72
    vitals_temp: float = 98.6

# ── Endpoints ─────────────────────────────────────────────────────────────────

@app.get("/")
def root():
    return {"status":"ok","env":"ClinAssist OpenEnv","version":"2.0.0","tasks":[1,2,3]}

@app.get("/health")
def health():
    return {
        "status":          "healthy",
        "sessions_active": len(_sessions),
        "env_vars_set":    {
            "HF_TOKEN":     bool(HF_TOKEN),
            "API_BASE_URL":  bool(API_BASE_URL),
            "MODEL_NAME":    bool(MODEL_NAME),
        }
    }

@app.post("/reset")
async def reset(req: ResetRequest):
    if req.task_id not in [1,2,3]:
        raise HTTPException(400, f"Invalid task_id {req.task_id}. Use 1, 2, or 3.")
    sid = req.session_id or str(uuid.uuid4())
    cleanup_old_sessions()
    envs = get_session_envs(sid)
    obs  = await envs[req.task_id].reset(patient_id=req.patient_id, seed=req.seed)
    return {"session_id": sid, **obs.model_dump()}

@app.post("/step")
async def step(req: StepRequest):
    if req.task_id not in [1,2,3]:
        raise HTTPException(400, f"Invalid task_id {req.task_id}.")
    sid = req.session_id or ""
    if sid not in _sessions:
        # Fix #2: clean error instead of AssertionError crash
        raise HTTPException(400, "No active session. Call /reset first.")
    envs = get_session_envs(sid)
    env  = envs[req.task_id]
    # Fix #2: guard reset-before-step
    if env._current_patient is None:
        raise HTTPException(400, "Environment not reset. Call /reset first.")
    action = Action(
        suggested_tests=req.suggested_tests,
        critical_flags=req.critical_flags,
        clinical_note=req.clinical_note,
    )
    obs, reward, done, info = await env.step(action)
    return {
        "session_id":  sid,
        "observation": obs.model_dump(),
        "reward":      reward.model_dump(),
        "done":        done,
        "info":        info,
    }

@app.get("/state")
async def state(task_id: int = 1, session_id: str = ""):
    if task_id not in [1,2,3]:
        raise HTTPException(400, f"Invalid task_id {task_id}.")
    if not session_id or session_id not in _sessions:
        return {"task_id":task_id,"session":"none","message":"No active session"}
    return await _sessions[session_id][task_id].state()

@app.post("/session/reset")
def reset_session(session_id: str):
    """Fix #6: reset scores without restarting server."""
    if session_id in _sessions:
        for env in _sessions[session_id].values():
            env.reset_session()
    return {"status":"reset","session_id":session_id}

@app.get("/patients")
def list_patients():
    # Fix #13: return cached data
    return {"total":len(_PATIENTS_CACHE),"patients":_PATIENTS_CACHE}

@app.post("/patients/custom")
def add_custom_patient(req: NewPatientRequest):
    """
    Accept a custom patient input from the user (not hardcoded).
    Returns a temporary patient dict the frontend can use with /reset.
    NOTE: difficulty is hidden from frontend — only stored internally.
    """
    import hashlib
    pid = "CUSTOM-" + hashlib.md5(
        f"{req.symptoms}{req.age}{req.duration}".encode()
    ).hexdigest()[:6].upper()

    patient = {
        "id": pid,
        "input": {
            "symptoms": req.symptoms,
            "age": req.age,
            "pain_type": req.pain_type,
            "duration": req.duration,
            "history": req.history,
            "vitals": {"bp": req.vitals_bp, "hr": req.vitals_hr, "temp": req.vitals_temp}
        },
        "expected_tests": [],   # no ground truth for custom — grader gives best-effort
        "critical_flags": [],
        "difficulty": "unknown",   # hidden from frontend
        "note": "Custom patient submitted by user."
    }
    # Inject into all active session environments
    for envs in _sessions.values():
        for env in envs.values():
            if not any(p["id"] == pid for p in env._patients):
                env._patients.append(patient)
    # Also add to cache for this session
    if not any(p["id"] == pid for p in _PATIENTS_CACHE):
        _PATIENTS_CACHE.append(patient)

    return {"patient_id": pid, "patient": patient}

@app.get("/tasks")
def list_tasks():
    return {"tasks":[
        {"id":1,"name":"Lab Test Suggestion","description":"Suggest minimum necessary lab tests given patient context. Penalizes over-testing."},
        {"id":2,"name":"Critical Value Flagging","description":"Identify dangerously abnormal lab values. Scored via F1."},
        {"id":3,"name":"Clinical Note Generation","description":"Write a structured clinical note. Accepts PDF/text upload."},
    ]}

# ── Multi-model comparison endpoint ──────────────────────────────────────────

class CompareRequest(BaseModel):
    task_id:    int = 1
    patient_id: str
    seed:       int = 42
    models: list[dict]  # [{"name": "grok-beta", "api_key": "...", "base_url": "..."}]

class CompareActionRequest(BaseModel):
    """Frontend submits pre-computed actions from multiple models."""
    task_id:    int = 1
    session_id: str
    models: list[dict]  # [{"name":..., "suggested_tests":..., "critical_flags":..., "clinical_note":...}]

@app.post("/compare")
def compare_models(req: CompareActionRequest):
    """
    Grade multiple model actions on the same patient and return comparison.
    Frontend runs each model, sends all actions here — we grade + reason each.
    """
    if req.task_id not in [1,2,3]:
        raise HTTPException(400, f"Invalid task_id {req.task_id}.")
    if req.session_id not in _sessions:
        raise HTTPException(400, "No active session. Call /reset first.")

    env = _sessions[req.session_id][req.task_id]
    if env._current_patient is None:
        raise HTTPException(400, "Environment not reset. Call /reset first.")

    pd = env._current_patient
    reasoner = ReasoningEngine()
    results  = []

    for m in req.models:
        name   = m.get("name", "unknown")
        action = Action(
            suggested_tests=m.get("suggested_tests"),
            critical_flags=m.get("critical_flags"),
            clinical_note=m.get("clinical_note"),
        )

        # Grade without side effects — clone grader call only
        if req.task_id == 1:
            reward    = env._graders[1].grade(action.suggested_tests or [], pd["expected_tests"])
            reasoning = reasoner.explain(pd["input"], action.suggested_tests or [], pd["expected_tests"])
        elif req.task_id == 2:
            reward    = env._graders[2].grade(action.critical_flags or [], env._frozen_labs or {})
            reasoning = reasoner.explain_flags(
                env._frozen_labs or {}, action.critical_flags or [],
                list(env._graders[2].derive_flags(env._frozen_labs or {}))
            )
        else:
            patient_obj = env._build_patient(pd)
            reward      = env._graders[3].grade(action.clinical_note or "", patient_obj, pd["expected_tests"])
            reasoning   = []

        results.append({
            "model":     name,
            "score":     reward.score,
            "breakdown": reward.breakdown,
            "feedback":  reward.feedback,
            "reasoning": reasoning,
            "action":    {
                "suggested_tests": action.suggested_tests,
                "critical_flags":  action.critical_flags,
                "clinical_note":   action.clinical_note,
            }
        })

    # Sort by score descending
    results.sort(key=lambda x: x["score"], reverse=True)

    return {
        "task_id":    req.task_id,
        "patient_id": pd["id"],
        "expected_tests": pd["expected_tests"],
        "comparison": results,
        "winner":     results[0]["model"] if results else None,
    }


# ── Dashboard endpoint — full session analytics ───────────────────────────────

@app.get("/dashboard")
def dashboard(session_id: str = ""):
    """Return full session performance data for the dashboard panel."""
    if not session_id or session_id not in _sessions:
        return {"session_id": session_id, "tasks": {}, "overall": {}, "memory": {}}

    tasks_data = {}
    all_scores = []

    for task_id, env in _sessions[session_id].items():
        scores  = env._session_scores
        history = env._session_history
        if scores:
            tasks_data[task_id] = {
                "name":    env.TASK_NAMES[task_id],
                "scores":  scores,
                "mean":    round(sum(scores)/len(scores), 3),
                "best":    round(max(scores), 3),
                "worst":   round(min(scores), 3),
                "episodes": len(scores),
                "history": history,
                "trend":   scores[-5:],   # last 5 for sparkline
            }
            all_scores.extend(scores)

    overall = {
        "total_episodes": len(all_scores),
        "mean_score":     round(sum(all_scores)/len(all_scores), 3) if all_scores else 0.0,
        "best_score":     round(max(all_scores), 3) if all_scores else 0.0,
    }

    # Memory insights
    env1   = _sessions[session_id][1]
    memory = env1._memory._mem

    return {
        "session_id": session_id,
        "tasks":      tasks_data,
        "overall":    overall,
        "memory_size": len(memory),
    }


# ── Lab ranges reference ──────────────────────────────────────────────────────

@app.get("/lab-ranges")
def lab_ranges():
    """Return normal ranges for all tracked lab parameters."""
    return LAB_RANGES


# Fix #14: openenv spec endpoint
@app.get("/openenv-info")
def openenv_info():
    import yaml
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "openenv.yaml")
    with open(path) as f:
        return yaml.safe_load(f)

# ── Frontend serving ──────────────────────────────────────────────────────────
_FRONTEND = os.path.dirname(os.path.abspath(__file__))
frontend_static = os.path.join(_FRONTEND, "static")

# Serve React build files if they exist
if os.path.exists(frontend_static):
    app.mount("/static", StaticFiles(directory=frontend_static), name="static")
    
    # Serve React app at root
    @app.get("/", response_class=HTMLResponse)
    def serve_react_app():
        index_path = os.path.join(frontend_static, "index.html")
        if os.path.exists(index_path):
            with open(index_path, encoding='utf-8') as f:
                return HTMLResponse(content=f.read(), status_code=200)
        return HTMLResponse("<h1>Frontend not found</h1>", status_code=404)

# Serve backend UI (original index.html) at /ui
@app.get("/ui", response_class=HTMLResponse)
def ui():
    idx = os.path.join(_FRONTEND, "index.html")
    if os.path.exists(idx):
        with open(idx, encoding='utf-8') as f:
            return HTMLResponse(content=f.read(), status_code=200)
    return HTMLResponse("<h1>Backend UI not found. Make sure index.html exists in the files folder.</h1>", status_code=404)