#!/usr/bin/env python3
"""
ClinAssist OpenEnv — inference.py
Baseline inference script for automated evaluation.

MANDATORY FORMAT: Emits [START], [STEP], [END] structured stdout logs
exactly as required by the Scaler OpenEnv hackathon evaluation system.

Usage:
    export OPENAI_API_KEY=xai-...           # Grok key (or any OpenAI-compat key)
    export API_BASE_URL=https://api.x.ai/v1
    export MODEL_NAME=grok-beta
    export HF_TOKEN=hf_...                  # Hugging Face token
    python inference.py
"""

import os
import json
import time
import random
import asyncio
import requests
from openai import OpenAI
from pathlib import Path

# ── Load .env file automatically ──────────────────────────────────────────────
def load_env_file():
    """Load environment variables from .env file if it exists."""
    env_path = Path(__file__).parent / ".env"
    if env_path.exists():
        with open(env_path) as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    key, value = line.split("=", 1)
                    key = key.strip()
                    value = value.strip()
                    if key and value and key not in os.environ:
                        os.environ[key] = value

load_env_file()

# ── Config ────────────────────────────────────────────────────────────────────
API_KEY      = os.environ.get("OPENAI_API_KEY", "")
API_BASE_URL = os.environ.get("API_BASE_URL",   "https://api.x.ai/v1")
MODEL_NAME   = os.environ.get("MODEL_NAME",     "grok-beta")
HF_TOKEN     = os.environ.get("HF_TOKEN",       "")

# Environment base URL — defaults to localhost for Docker/local runs
ENV_BASE_URL = os.environ.get("ENV_BASE_URL", "http://localhost:7860")

# Scoring constants
SUCCESS_SCORE_THRESHOLD = 0.7   # score >= this is considered a success
MAX_EPISODES_PER_TASK   = 5     # fixed patient sequence
SEED                    = 42    # reproducibility seed

# Fixed patient sequence — same every run → reproducible scores
PATIENT_SEQUENCE = ["P001", "P002", "P003", "P007", "P013"]

TASK_NAMES = {
    1: "Lab Test Suggestion",
    2: "Critical Value Flagging",
    3: "Clinical Note Generation",
}

if not API_KEY:
    print("ERROR: OPENAI_API_KEY not set.")
    print("\nPlease set your API key in one of these ways:")
    print("\n1. Edit files/.env file (RECOMMENDED):")
    print("   OPENAI_API_KEY=your-key-here")
    print("   API_BASE_URL=https://api.groq.com/openai/v1")
    print("   MODEL_NAME=llama-3.3-70b-versatile")
    print("\n2. Set environment variables (Windows PowerShell):")
    print("   $env:OPENAI_API_KEY='your-key-here'")
    print("   $env:API_BASE_URL='https://api.groq.com/openai/v1'")
    print("   $env:MODEL_NAME='llama-3.3-70b-versatile'")
    print("\n3. Set environment variables (Windows CMD):")
    print("   set OPENAI_API_KEY=your-key-here")
    print("   set API_BASE_URL=https://api.groq.com/openai/v1")
    print("   set MODEL_NAME=llama-3.3-70b-versatile")
    exit(1)

client = OpenAI(api_key=API_KEY, base_url=API_BASE_URL)

# ── Structured logger (mandatory format) ─────────────────────────────────────

def log_start(task_id: int, task_name: str, episode: int, patient_id: str):
    """Emit [START] log line — parsed by automated evaluator."""
    # Replace spaces with hyphens for task name
    task_name_clean = task_name.replace(" ", "-")
    print(f"[START] task={task_name_clean} env=ClinAssist model={MODEL_NAME}", flush=True)


def log_step(task_id: int, episode: int, step_number: int,
             action: dict, score: float, feedback: str, done: bool):
    """Emit [STEP] log line — parsed by automated evaluator."""
    score_clamped = max(0.0, min(1.0, float(score)))  # clamp to [0,1]
    action_str = str(action).replace('\n', ' ')  # single line
    error_str = "null"  # no error in normal flow
    done_str = "true" if done else "false"
    print(f"[STEP] step={step_number} action={action_str} reward={score_clamped:.2f} done={done_str} error={error_str}", flush=True)


def log_end(task_id: int, task_name: str, episode: int, patient_id: str,
            final_score: float, success: bool, elapsed_ms: float):
    """Emit [END] log line — parsed by automated evaluator."""
    score_clamped = max(0.0, min(1.0, float(final_score)))
    success_str = "true" if success else "false"
    # For multi-step, we'd track rewards list, but ClinAssist is single-step per episode
    print(f"[END] success={success_str} steps=1 score={score_clamped:.2f} rewards={score_clamped:.2f}", flush=True)


def log_error(task_id: int, episode: int, error: str):
    """Emit [STEP] error log — keeps evaluator from hanging."""
    error_str = str(error).replace('\n', ' ')
    print(f"[STEP] step=0 action={{}} reward=0.00 done=true error={error_str}", flush=True)


# ── Environment HTTP client ───────────────────────────────────────────────────

def env_reset(task_id: int, patient_id: str, session_id: str | None = None) -> dict:
    body = {"task_id": task_id, "patient_id": patient_id, "seed": SEED}
    if session_id:
        body["session_id"] = session_id
    r = requests.post(f"{ENV_BASE_URL}/reset", json=body, timeout=30)
    r.raise_for_status()
    return r.json()


def env_step(task_id: int, session_id: str, action: dict) -> dict:
    body = {"task_id": task_id, "session_id": session_id, **action}
    r = requests.post(f"{ENV_BASE_URL}/step", json=body, timeout=30)
    r.raise_for_status()
    return r.json()


def env_state(task_id: int, session_id: str) -> dict:
    r = requests.get(f"{ENV_BASE_URL}/state",
                     params={"task_id": task_id, "session_id": session_id},
                     timeout=10)
    r.raise_for_status()
    return r.json()


# ── LLM caller ────────────────────────────────────────────────────────────────

def call_llm(messages: list[dict], max_tokens: int = 500, temp: float = 0.1) -> str:
    """Single LLM caller. Uses conversation history for multi-turn awareness."""
    try:
        resp = client.chat.completions.create(
            model=MODEL_NAME,
            messages=messages,
            temperature=temp,
            max_tokens=max_tokens,
        )
        return resp.choices[0].message.content.strip()
    except Exception as e:
        return f"__LLM_ERROR__: {e}"


def parse_json_array(text: str) -> list:
    text = text.strip()
    try:
        r = json.loads(text)
        if isinstance(r, list):
            return r
    except Exception:
        pass
    try:
        s, e = text.find("["), text.rfind("]") + 1
        if s >= 0 and e > s:
            return json.loads(text[s:e])
    except Exception:
        pass
    return []


# ── Patient + lab formatters ──────────────────────────────────────────────────

def fmt_patient(obs: dict) -> str:
    p = obs.get("patient", {})
    v = p.get("vitals", {})
    lines = [
        f"Age: {p.get('age','?')} years",
        f"Symptoms: {', '.join(p.get('symptoms', []))}",
        f"Pain type: {p.get('pain_type','none')}",
        f"Duration/Context: {p.get('duration','unknown')}",
        f"Medical history: {', '.join(p.get('history',[])) or 'None'}",
        f"Vitals — BP: {v.get('bp','?')} | HR: {v.get('hr','?')} bpm | Temp: {v.get('temp','?')}°F",
    ]
    hint = obs.get("memory_hint")
    if hint:
        lines.append(f"\n[Memory hint from prior episodes]: {hint}")
    return "\n".join(lines)


def fmt_labs(obs: dict) -> str:
    labs = obs.get("lab_results") or {}
    return "\n".join(f"  {k}: {v}" for k, v in labs.items()) or "None"


# ── System prompts ────────────────────────────────────────────────────────────

SYSTEM_T1 = """You are a clinical decision support assistant.
Decide which lab tests to order for this patient.

RULES:
- Suggest ONLY medically necessary tests
- Young healthy patients with benign presentations often need NO tests → return []
- Over-testing is penalized — do not order unnecessary tests
- Return ONLY a valid JSON array using exact test names
- No explanation. No markdown. Just the JSON array.

AVAILABLE TESTS:
ECG, Troponin, CBC, CXR, CT Head, Renal Panel, LFT, Thyroid Panel, HbA1c,
Lipid Panel, Blood Culture, Urine R/M, Urine Culture, D-Dimer, Echo, Amylase,
Coagulation Profile, Blood Glucose, BNP, Holter, Dengue NS1, Malaria Smear,
ESR, CRP, RF, Uric Acid, Electrolytes, Sputum Culture, Bilirubin, Ultrasound Abdomen

EXAMPLES:
- 22yo burning chest pain after eating → []
- 58yo radiating chest pain + sweating + hypertension → ["ECG","Troponin","CBC","CXR"]
- 19yo runny nose, 2 days → []"""

SYSTEM_T2 = """You are reviewing lab results for critically abnormal values.
CRITICAL THRESHOLDS:
- troponin > 0.04 ng/mL
- bp: systolic > 180 OR systolic < 90
- hr > 120 OR hr < 50 bpm
- temp > 103.0°F
- glucose > 400 mg/dL
- potassium > 6.0 OR < 3.0 mEq/L
- wbc > 15.0 K/µL

Return ONLY a JSON array of parameter names that are critical. No explanation."""

SYSTEM_T3 = """You are a senior clinical assistant.
Write a structured clinical note with EXACTLY these 4 headers in order:
## Summary
## Diagnosis
## Tests
## Medication Plan
Rules: include all 4 headers, mention patient symptoms, keep medications safe, be concise."""

VALID_TESTS = {
    "ECG","TROPONIN","CBC","CXR","CT HEAD","RENAL PANEL","LFT","THYROID PANEL",
    "HBA1C","LIPID PANEL","BLOOD CULTURE","URINE R/M","URINE CULTURE","D-DIMER",
    "ECHO","AMYLASE","COAGULATION PROFILE","BLOOD GLUCOSE","BNP","HOLTER",
    "DENGUE NS1","MALARIA SMEAR","ESR","CRP","RF","URIC ACID","ELECTROLYTES",
    "SPUTUM CULTURE","BILIRUBIN","ULTRASOUND ABDOMEN"
}


# ── Agent functions (with conversation history) ───────────────────────────────

def agent_task1(obs: dict, history: list[dict]) -> tuple[dict, list[dict]]:
    """Task 1: suggest lab tests. Returns (action_dict, updated_history)."""
    patient_text = fmt_patient(obs)
    user_msg = f"Patient:\n{patient_text}\n\nWhat lab tests should be ordered? Return ONLY a JSON array."

    history.append({"role": "user", "content": user_msg})
    messages = [{"role": "system", "content": SYSTEM_T1}] + history[-6:]  # last 3 turns

    out   = call_llm(messages, max_tokens=200, temp=0.1)
    history.append({"role": "assistant", "content": out})

    if out.startswith("__LLM_ERROR__"):
        return {"suggested_tests": []}, history

    tests = [t for t in parse_json_array(out) if isinstance(t, str) and t.upper() in VALID_TESTS]
    return {"suggested_tests": tests}, history


def agent_task2(obs: dict, history: list[dict]) -> tuple[dict, list[dict]]:
    """Task 2: flag critical values. Returns (action_dict, updated_history)."""
    patient_text = fmt_patient(obs)
    labs_text    = fmt_labs(obs)
    user_msg = (f"Patient:\n{patient_text}\n\nLab Results:\n{labs_text}\n\n"
                f"Check each value against thresholds. Return ONLY a JSON array of critical param names.")

    history.append({"role": "user", "content": user_msg})
    messages = [{"role": "system", "content": SYSTEM_T2}] + history[-6:]

    out   = call_llm(messages, max_tokens=150, temp=0.0)
    history.append({"role": "assistant", "content": out})

    if out.startswith("__LLM_ERROR__"):
        return {"critical_flags": []}, history

    lab_keys = set(k.lower() for k in (obs.get("lab_results") or {}).keys())
    flags    = [f.lower() for f in parse_json_array(out) if isinstance(f, str) and f.lower() in lab_keys]
    return {"critical_flags": flags}, history


def agent_task3(obs: dict, history: list[dict]) -> tuple[dict, list[dict]]:
    """Task 3: generate clinical note. Returns (action_dict, updated_history)."""
    patient_text = fmt_patient(obs)
    user_msg = (f"Patient:\n{patient_text}\n\n"
                f"Write a complete clinical note with all 4 required sections:\n"
                f"## Summary\n## Diagnosis\n## Tests\n## Medication Plan")

    history.append({"role": "user", "content": user_msg})
    messages = [{"role": "system", "content": SYSTEM_T3}] + history[-4:]

    out = call_llm(messages, max_tokens=800, temp=0.2)
    history.append({"role": "assistant", "content": out})

    if out.startswith("__LLM_ERROR__") or len(out.strip()) < 80:
        p = obs.get("patient", {})
        out = (
            f"## Summary\n{p.get('age','?')}-year-old presenting with "
            f"{', '.join(p.get('symptoms',[]))}. Vitals: BP {p.get('vitals',{}).get('bp','?')}, "
            f"HR {p.get('vitals',{}).get('hr','?')}, Temp {p.get('vitals',{}).get('temp','?')}°F.\n\n"
            f"## Diagnosis\nWorking diagnosis based on clinical presentation.\n\n"
            f"## Tests\nInvestigations as clinically indicated.\n\n"
            f"## Medication Plan\nSymptomatic management. Follow-up in 24-48 hours."
        )

    return {"clinical_note": out}, history


AGENTS = {1: agent_task1, 2: agent_task2, 3: agent_task3}


# ── Async runner ──────────────────────────────────────────────────────────────

async def run_task(task_id: int) -> dict:
    """Run one full task (5 episodes) and return results dict."""
    agent       = AGENTS[task_id]
    task_name   = TASK_NAMES[task_id]
    scores      = []
    random.seed(SEED + task_id * 100)

    for ep_idx, patient_id in enumerate(PATIENT_SEQUENCE):
        episode   = ep_idx + 1
        ep_start  = time.time()
        session_id = None

        log_start(task_id, task_name, episode, patient_id)

        try:
            # Reset environment
            obs_raw    = env_reset(task_id, patient_id)
            session_id = obs_raw.get("session_id", "")

            # Conversation history — persists within an episode
            history: list[dict] = []

            step_number = 1
            done        = False

            while not done:
                # Agent decides action
                action_dict, history = agent(obs_raw, history)

                # Step environment
                step_result = env_step(task_id, session_id, action_dict)
                reward      = step_result.get("reward", {})
                score       = max(0.0, min(1.0, float(reward.get("score", 0.0))))
                feedback    = reward.get("feedback", "")
                done        = step_result.get("done", True)

                log_step(
                    task_id=task_id,
                    episode=episode,
                    step_number=step_number,
                    action=action_dict,
                    score=score,
                    feedback=feedback,
                    done=done,
                )

                step_number += 1
                scores.append(score)

                # Rate limit buffer
                await asyncio.sleep(0.4)

                if done:
                    break

        except Exception as e:
            score    = 0.0
            feedback = str(e)
            log_error(task_id, episode, str(e))
            scores.append(0.0)

        elapsed_ms = (time.time() - ep_start) * 1000
        final_score = max(0.0, min(1.0, score))
        log_end(
            task_id=task_id,
            task_name=task_name,
            episode=episode,
            patient_id=patient_id,
            final_score=final_score,
            success=final_score >= SUCCESS_SCORE_THRESHOLD,
            elapsed_ms=elapsed_ms,
        )

        # Small delay between episodes
        await asyncio.sleep(0.3)

    mean = sum(scores) / len(scores) if scores else 0.0
    return {
        "name":    task_name,
        "scores":  [round(s, 4) for s in scores],
        "mean":    round(mean, 4),
        "min":     round(min(scores), 4) if scores else 0.0,
        "max":     round(max(scores), 4) if scores else 0.0,
        "success_rate": round(sum(1 for s in scores if s >= SUCCESS_SCORE_THRESHOLD) / len(scores), 3) if scores else 0.0,
    }


async def run_baseline() -> dict:
    """Run all 3 tasks sequentially and return full results."""
    print(f"# ClinAssist OpenEnv — Baseline Inference", flush=True)
    print(f"# model={MODEL_NAME} | base_url={API_BASE_URL} | seed={SEED}", flush=True)
    print(f"# env={ENV_BASE_URL} | patients={PATIENT_SEQUENCE}", flush=True)

    # Verify environment is reachable
    try:
        r = requests.get(f"{ENV_BASE_URL}/health", timeout=10)
        r.raise_for_status()
        print(f"# Environment health: {r.json()}", flush=True)
    except Exception as e:
        print(f"# WARNING: Could not reach environment at {ENV_BASE_URL}: {e}", flush=True)
        print(f"# Continuing with local environment fallback...", flush=True)

    results = {}
    for task_id in [1, 2, 3]:
        task_result           = await run_task(task_id)
        results[f"task_{task_id}"] = task_result

    all_scores              = [s for r in results.values() for s in r["scores"]]
    results["overall_mean"] = round(sum(all_scores) / len(all_scores), 4) if all_scores else 0.0
    results["model"]        = MODEL_NAME
    results["seed"]         = SEED

    # Save to file
    with open("baseline_results.json", "w") as f:
        json.dump(results, f, indent=2)

    # Human-readable summary
    print("\n" + "=" * 60, flush=True)
    print("BASELINE RESULTS SUMMARY", flush=True)
    print("=" * 60, flush=True)
    for tid in [1, 2, 3]:
        r = results[f"task_{tid}"]
        print(f"Task {tid} | {r['name']}", flush=True)
        print(f"  mean={r['mean']}  min={r['min']}  max={r['max']}  success_rate={r['success_rate']}", flush=True)
        print(f"  scores={r['scores']}", flush=True)
    print(f"\nOverall mean: {results['overall_mean']}", flush=True)
    print("=" * 60, flush=True)
    print("Saved → baseline_results.json", flush=True)

    return results


# ── Local fallback (runs without HTTP server) ─────────────────────────────────

def run_baseline_local() -> dict:
    """
    Fallback mode: runs directly against local environment.py without HTTP.
    Used when ENV_BASE_URL is unreachable.
    """
    from environment import ClinAssistEnv, Action

    random.seed(SEED)
    results = {}

    print("# Running in LOCAL mode (direct environment import)", flush=True)

    for task_id in [1, 2, 3]:
        env       = ClinAssistEnv(task_id=task_id)
        task_name = TASK_NAMES[task_id]
        scores    = []
        agent     = AGENTS[task_id]

        for ep_idx, pid in enumerate(PATIENT_SEQUENCE):
            episode  = ep_idx + 1
            ep_start = time.time()

            log_start(task_id, task_name, episode, pid)

            ep_seed = SEED + task_id * 100 + ep_idx
            obs     = env.reset(patient_id=pid, seed=ep_seed)
            obs_d   = obs.model_dump()
            history: list[dict] = []

            try:
                action_dict, history = agent(obs_d, history)
                action_obj           = Action(**{k: v for k, v in action_dict.items() if v is not None})
                _, reward, done, _   = env.step(action_obj)

                score    = max(0.0, min(1.0, float(reward.score)))
                feedback = reward.feedback

            except Exception as e:
                score    = 0.0
                feedback = str(e)
                done     = True
                log_error(task_id, episode, str(e))

            scores.append(score)
            log_step(task_id, episode, 1, action_dict, score, feedback, done)

            elapsed_ms = (time.time() - ep_start) * 1000
            log_end(task_id, task_name, episode, pid, score,
                    score >= SUCCESS_SCORE_THRESHOLD, elapsed_ms)

            time.sleep(0.4)

        mean                        = sum(scores) / len(scores)
        results[f"task_{task_id}"]  = {
            "name":         task_name,
            "scores":       [round(s, 4) for s in scores],
            "mean":         round(mean, 4),
            "min":          round(min(scores), 4),
            "max":          round(max(scores), 4),
            "success_rate": round(sum(1 for s in scores if s >= SUCCESS_SCORE_THRESHOLD) / len(scores), 3),
        }

    all_scores              = [s for r in results.values() for s in r["scores"]]
    results["overall_mean"] = round(sum(all_scores) / len(all_scores), 4)
    results["model"]        = MODEL_NAME
    results["seed"]         = SEED

    with open("baseline_results.json", "w") as f:
        json.dump(results, f, indent=2)

    print(f"\nOverall mean: {results['overall_mean']}", flush=True)
    print("Saved → baseline_results.json", flush=True)
    return results


# ── Entry point ───────────────────────────────────────────────────────────────

if __name__ == "__main__":
    # Try HTTP mode first (against running server), fall back to local
    try:
        r = requests.get(f"{ENV_BASE_URL}/health", timeout=5)
        r.raise_for_status()
        # Server is running — use async HTTP mode
        asyncio.run(run_baseline())
    except Exception:
        # Server not running — use local import mode
        print("# Server not reachable, switching to local mode", flush=True)
        run_baseline_local()