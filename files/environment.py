"""
ClinAssist OpenEnv — environment.py  (v3)
v2 fixes retained +
  NEW: ReasoningEngine  — per-test clinical reasoning ("why this test?")
  NEW: LAB_RANGES       — normal ranges + color status for every lab param
  NEW: CompareResult    — typed model for multi-model comparison output
  NEW: ModelComparison  — compare two model actions on same patient
"""

import json, random, os, re
from typing import Optional
from pydantic import BaseModel, Field


# ── Lab Normal Ranges (used by Task 2 UI + reasoning) ────────────────────────
LAB_RANGES: dict[str, dict] = {
    "troponin":  {"unit": "ng/mL",  "low": None,  "high": 0.04,  "label": "Troponin",       "critical_high": 0.04},
    "bp":        {"unit": "mmHg",   "low": "90/60","high":"140/90","label": "Blood Pressure", "note": "systolic >180 or <90 = critical"},
    "hr":        {"unit": "bpm",    "low": 50,     "high": 100,   "label": "Heart Rate",      "critical_high": 120, "critical_low": 50},
    "temp":      {"unit": "°F",     "low": 97.0,   "high": 99.5,  "label": "Temperature",     "critical_high": 103.0},
    "glucose":   {"unit": "mg/dL",  "low": 70,     "high": 140,   "label": "Blood Glucose",   "critical_high": 400},
    "wbc":       {"unit": "K/µL",   "low": 4.5,    "high": 11.0,  "label": "WBC",             "critical_high": 15.0},
    "potassium": {"unit": "mEq/L",  "low": 3.5,    "high": 5.0,   "label": "Potassium",       "critical_high": 6.0, "critical_low": 3.0},
}

def get_lab_status(key: str, value) -> dict:
    """Return status, color, and range string for a lab value."""
    info = LAB_RANGES.get(key)
    if not info:
        return {"status": "unknown", "color": "gray", "range": "—", "label": key}

    label = info["label"]
    unit  = info["unit"]

    # BP handled specially
    if key == "bp":
        try:
            sys_val = int(str(value).split("/")[0])
            if sys_val > 180 or sys_val < 90:
                return {"status": "critical", "color": "red",   "range": "Normal: 90–140 systolic", "label": label, "unit": unit}
            elif sys_val > 140:
                return {"status": "high",     "color": "amber", "range": "Normal: 90–140 systolic", "label": label, "unit": unit}
            else:
                return {"status": "normal",   "color": "green", "range": "Normal: 90–140 systolic", "label": label, "unit": unit}
        except Exception:
            return {"status": "unknown", "color": "gray", "range": "—", "label": label, "unit": unit}

    try:
        v = float(value)
    except Exception:
        return {"status": "unknown", "color": "gray", "range": "—", "label": label, "unit": unit}

    crit_high = info.get("critical_high")
    crit_low  = info.get("critical_low")
    high      = info.get("high")
    low       = info.get("low")

    range_str = f"Normal: {low}–{high} {unit}" if low and high else f"Normal: <{high} {unit}" if high else "—"

    if (crit_high and v > crit_high) or (crit_low and v < crit_low):
        return {"status": "critical", "color": "red",   "range": range_str, "label": label, "unit": unit}
    elif (high and v > high) or (low and v < low):
        return {"status": "abnormal", "color": "amber", "range": range_str, "label": label, "unit": unit}
    else:
        return {"status": "normal",   "color": "green", "range": range_str, "label": label, "unit": unit}


# ── Reasoning Engine ──────────────────────────────────────────────────────────
class ReasoningEngine:
    """
    Produces deterministic clinical reasoning for why each test is (or isn't) indicated.
    No LLM needed — pure rule-based so it's always fast and consistent.
    """

    # Test → list of (condition_check_fn, reason_string)
    TEST_RULES: dict[str, list] = {
        "ECG": [
            (lambda p: p["age"] > 40 and any(s in ["chest pain","palpitations","shortness of breath","fainting"] for s in p["symptoms"]),
             "Cardiac monitoring indicated — age >40 with chest/cardiac symptoms"),
            (lambda p: any(h in p["history"] for h in ["hypertension","heart failure","atrial fibrillation","diabetes"]),
             "Baseline ECG needed — high cardiovascular risk history"),
            (lambda p: int(p["vitals"]["bp"].split("/")[0]) > 160 if "/" in p["vitals"]["bp"] else False,
             "Hypertensive urgency — ECG to assess cardiac strain"),
        ],
        "Troponin": [
            (lambda p: p["age"] > 40 and "chest pain" in p["symptoms"] and p.get("pain_type","") in ["radiating","sharp","pressure"],
             "High-risk chest pain — troponin rules in/out myocardial infarction"),
            (lambda p: any(s in p["symptoms"] for s in ["sweating","syncope","shortness of breath"]) and "chest pain" in p["symptoms"],
             "ACS presentation — troponin is mandatory cardiac enzyme"),
        ],
        "CBC": [
            (lambda p: p["vitals"]["temp"] > 100.4,
             "Fever present — CBC assesses for infection, anaemia, thrombocytopaenia"),
            (lambda p: any(s in p["symptoms"] for s in ["fatigue","weight loss","pallor"]),
             "Systemic symptoms — CBC screens for haematological causes"),
            (lambda p: any(s in p["symptoms"] for s in ["cough","shortness of breath"]) and p["vitals"]["temp"] > 99.5,
             "Respiratory infection suspected — WBC count guides antibiotic decision"),
        ],
        "CXR": [
            (lambda p: any(s in p["symptoms"] for s in ["cough","shortness of breath","chest pain"]),
             "Respiratory/chest symptoms — CXR screens for pneumonia, effusion, cardiomegaly"),
            (lambda p: p["vitals"]["temp"] > 100.4 and any(s in p["symptoms"] for s in ["cough","shortness of breath"]),
             "Fever + respiratory symptoms — CXR confirms or excludes pneumonia"),
        ],
        "CT Head": [
            (lambda p: any(s in p["symptoms"] for s in ["confusion","headache","slurred speech","facial droop","vision changes"]) and p["age"] > 50,
             "Neurological symptoms in older patient — CT Head rules out stroke/bleed"),
            (lambda p: any(s in p["symptoms"] for s in ["sudden headache","worst headache of life"]),
             "Thunderclap headache — CT Head urgent to exclude subarachnoid haemorrhage"),
        ],
        "Blood Glucose": [
            (lambda p: any(h in p["history"] for h in ["diabetes"]) or any(s in p["symptoms"] for s in ["confusion","lethargy"]),
             "Diabetes history or altered consciousness — glucose checks for hypo/hyperglycaemia"),
        ],
        "Coagulation Profile": [
            (lambda p: any(s in p["symptoms"] for s in ["confusion","slurred speech","facial droop"]),
             "Stroke workup — coagulation status essential before thrombolysis decision"),
        ],
        "Renal Panel": [
            (lambda p: int(p["vitals"]["bp"].split("/")[0]) > 160 if "/" in p["vitals"]["bp"] else False,
             "Hypertension — renal panel assesses end-organ damage and electrolytes"),
            (lambda p: any(h in p["history"] for h in ["diabetes","hypertension","kidney disease"]),
             "Chronic disease — monitor renal function regularly"),
        ],
        "LFT": [
            (lambda p: any(s in p["symptoms"] for s in ["jaundice","abdominal pain","nausea"]),
             "Hepatic symptoms — LFT assesses liver injury and biliary obstruction"),
            (lambda p: any(h in p["history"] for h in ["alcohol use","liver disease"]),
             "Alcohol/liver history — baseline LFT mandatory"),
        ],
        "Thyroid Panel": [
            (lambda p: any(s in p["symptoms"] for s in ["fatigue","weight gain","cold intolerance","constipation","weight loss","palpitations"]),
             "Metabolic symptoms — thyroid panel screens for hypo/hyperthyroidism"),
        ],
        "HbA1c": [
            (lambda p: any(h in p["history"] for h in ["diabetes"]) or any(s in p["symptoms"] for s in ["fatigue","weight loss","frequent urination"]),
             "Diabetes management or screening — HbA1c reflects 3-month glucose control"),
        ],
        "Urine R/M": [
            (lambda p: any(s in p["symptoms"] for s in ["burning micturition","frequent urination","flank pain","pelvic pain"]),
             "Urinary symptoms — urine R/M detects infection, blood, casts"),
        ],
        "Urine Culture": [
            (lambda p: any(s in p["symptoms"] for s in ["burning micturition","frequent urination"]) and p["vitals"]["temp"] > 99.5,
             "Febrile UTI — culture identifies organism and guides antibiotic choice"),
        ],
        "D-Dimer": [
            (lambda p: any(s in p["symptoms"] for s in ["shortness of breath","chest pain","leg swelling"]) and any(h in p["history"] for h in ["recent travel","immobility","surgery"]),
             "PE risk factors — D-Dimer screens for thromboembolic disease"),
        ],
        "Dengue NS1": [
            (lambda p: any(s in p["symptoms"] for s in ["fever","rash","joint pain","headache"]) and any(h in p["history"] for h in ["recent travel"]) and p["vitals"]["temp"] > 101,
             "Tropical fever with travel history — NS1 antigen is early dengue marker"),
        ],
        "Malaria Smear": [
            (lambda p: any(s in p["symptoms"] for s in ["fever","chills","rigors"]) and any(h in p["history"] for h in ["recent travel"]),
             "Fever + travel history — malaria smear is gold standard for diagnosis"),
        ],
        "Amylase": [
            (lambda p: any(s in p["symptoms"] for s in ["abdominal pain","nausea","vomiting"]) and p.get("pain_type","") in ["sharp","radiating"],
             "Acute abdomen — amylase elevated in pancreatitis"),
        ],
        "BNP": [
            (lambda p: any(s in p["symptoms"] for s in ["shortness of breath","leg swelling","fatigue"]) and any(h in p["history"] for h in ["heart failure"]),
             "Known heart failure with decompensation symptoms — BNP quantifies cardiac stress"),
        ],
        "Electrolytes": [
            (lambda p: p["vitals"]["hr"] < 55 or p["vitals"]["hr"] > 115,
             "Abnormal heart rate — electrolyte imbalance (K+, Mg2+) can cause arrhythmias"),
        ],
        "Ultrasound Abdomen": [
            (lambda p: any(s in p["symptoms"] for s in ["jaundice","abdominal pain","right upper quadrant pain"]),
             "Abdominal/biliary symptoms — ultrasound visualises gallstones, liver, pancreas"),
        ],
        "Blood Culture": [
            (lambda p: p["vitals"]["temp"] > 102 and any(s in p["symptoms"] for s in ["chills","rigors","confusion"]),
             "High fever with systemic signs — blood culture identifies bacteraemia/sepsis organism"),
        ],
        "Sputum Culture": [
            (lambda p: any(s in p["symptoms"] for s in ["cough","shortness of breath"]) and p["vitals"]["temp"] > 101,
             "Productive cough with fever — sputum culture guides antibiotic therapy"),
        ],
        "Echo": [
            (lambda p: any(h in p["history"] for h in ["heart failure"]) and any(s in p["symptoms"] for s in ["shortness of breath","leg swelling"]),
             "Decompensated heart failure — echo assesses EF, wall motion, valve function"),
        ],
        "Holter": [
            (lambda p: any(s in p["symptoms"] for s in ["palpitations","syncope","fainting"]) and p["vitals"]["hr"] < 55,
             "Episodic symptoms with bradycardia — Holter captures intermittent arrhythmias"),
        ],
        "CRP": [
            (lambda p: p["vitals"]["temp"] > 100.4 and any(s in p["symptoms"] for s in ["joint pain","swelling"]),
             "Inflammatory symptoms — CRP quantifies systemic inflammation"),
        ],
        "ESR": [
            (lambda p: any(s in p["symptoms"] for s in ["joint pain","fatigue","weight loss"]) and p["age"] > 50,
             "Chronic inflammatory symptoms in older patient — ESR screens for vasculitis, malignancy"),
        ],
        "RF": [
            (lambda p: any(s in p["symptoms"] for s in ["joint pain","swelling","morning stiffness"]),
             "Polyarthritis — rheumatoid factor supports RA diagnosis"),
        ],
        "Uric Acid": [
            (lambda p: any(s in p["symptoms"] for s in ["joint pain","swelling"]) and "male" in str(p.get("history",[])).lower(),
             "Acute arthritis — uric acid elevated in gout"),
        ],
        "Lipid Panel": [
            (lambda p: any(h in p["history"] for h in ["hypertension","diabetes"]) and p["age"] > 40,
             "Cardiovascular risk assessment — lipid panel guides statin therapy"),
        ],
        "Bilirubin": [
            (lambda p: any(s in p["symptoms"] for s in ["jaundice","dark urine"]),
             "Jaundice — bilirubin distinguishes conjugated vs unconjugated hyperbilirubinaemia"),
        ],
    }

    def explain(self, patient: dict, suggested_tests: list[str], expected_tests: list[str]) -> list[dict]:
        """
        Returns a list of reasoning objects for every suggested test.
        Each object has: test, reason, status (correct/extra), confidence.
        Also adds missed tests with explanation of why they were needed.
        """
        p = patient
        vitals = p.get("vitals", {})

        # Normalise vitals for rules
        p_norm = {
            "age":      p.get("age", 30),
            "symptoms": [s.lower() for s in p.get("symptoms", [])],
            "history":  [h.lower() for h in p.get("history", [])],
            "pain_type":p.get("pain_type", "none").lower(),
            "duration": p.get("duration", ""),
            "vitals": {
                "bp":   vitals.get("bp", "120/80"),
                "hr":   vitals.get("hr", 72),
                "temp": vitals.get("temp", 98.6),
            }
        }

        su_upper = [t.upper() for t in suggested_tests]
        ex_upper = [t.upper() for t in expected_tests]
        result   = []

        # Explain suggested tests
        for test in suggested_tests:
            reason    = self._get_reason(test, p_norm)
            is_correct = test.upper() in ex_upper
            status    = "correct" if is_correct else ("unnecessary" if expected_tests else "unverified")
            confidence = self._confidence(test, p_norm, is_correct)
            result.append({
                "test":       test,
                "reason":     reason,
                "status":     status,
                "confidence": confidence,
            })

        # Add missed tests with explanation
        for test in expected_tests:
            if test.upper() not in su_upper:
                reason = self._get_reason(test, p_norm)
                result.append({
                    "test":       test,
                    "reason":     reason,
                    "status":     "missed",
                    "confidence": 0,
                })

        return result

    def explain_flags(self, lab_results: dict, flagged: list[str], expected_flags: list[str]) -> list[dict]:
        """Explain each flagged/missed critical value with threshold info."""
        result = []
        all_keys = set(list(lab_results.keys()) + expected_flags)

        for key in all_keys:
            val    = lab_results.get(key)
            status_info = get_lab_status(key, val) if val is not None else {}
            is_critical = status_info.get("status") == "critical"
            was_flagged = key.lower() in [f.lower() for f in flagged]

            if is_critical or was_flagged:
                if is_critical and was_flagged:
                    status = "correct"
                elif is_critical and not was_flagged:
                    status = "missed"
                else:
                    status = "false_positive"

                result.append({
                    "parameter": key,
                    "value":     val,
                    "status":    status,
                    "range":     status_info.get("range", "—"),
                    "reason":    self._flag_reason(key, val),
                })

        return result

    def _get_reason(self, test: str, p: dict) -> str:
        rules = self.TEST_RULES.get(test, self.TEST_RULES.get(test.upper(), []))
        for check_fn, reason in rules:
            try:
                if check_fn(p):
                    return reason
            except Exception:
                continue
        # Generic fallback
        return f"{test} — indicated based on clinical presentation"

    def _confidence(self, test: str, p: dict, is_correct: bool) -> int:
        """Return 0-100 confidence score for a test suggestion."""
        rules = self.TEST_RULES.get(test, [])
        matched = sum(1 for fn, _ in rules if self._safe_check(fn, p))
        base = min(95, 60 + matched * 15)
        return base if is_correct else max(10, base - 30)

    def _safe_check(self, fn, p: dict) -> bool:
        try:
            return bool(fn(p))
        except Exception:
            return False

    def _flag_reason(self, key: str, value) -> str:
        reasons = {
            "troponin":  f"Troponin {value} ng/mL — normal <0.04. Elevated troponin indicates myocardial injury.",
            "bp":        f"BP {value} — systolic >180 or <90 is hypertensive crisis or shock.",
            "hr":        f"HR {value} bpm — >120 is tachycardia, <50 is bradycardia. Both risk haemodynamic compromise.",
            "temp":      f"Temp {value}°F — >103°F indicates high-grade fever, possible sepsis.",
            "glucose":   f"Glucose {value} mg/dL — >400 indicates hyperglycaemic emergency (DKA/HHS).",
            "potassium": f"Potassium {value} mEq/L — <3.0 or >6.0 can cause fatal cardiac arrhythmias.",
            "wbc":       f"WBC {value} K/µL — >15 indicates severe infection or sepsis.",
        }
        return reasons.get(key, f"{key}: {value} — outside critical threshold")


# ── Comparison Result model ───────────────────────────────────────────────────
# ── Typed Models (OpenEnv Spec) ──────────────────────────────────────────────

class Vitals(BaseModel):
    bp: str = "120/80"
    hr: int = 72
    temp: float = 98.6

class PatientInput(BaseModel):
    symptoms: list[str]
    age: int
    pain_type: str = "none"
    duration: str = "unknown"
    history: list[str] = []
    vitals: Vitals = Field(default_factory=Vitals)

class Observation(BaseModel):
    task_id: int = Field(description="1=lab suggestion, 2=critical flag, 3=note generation")
    patient: PatientInput
    lab_results: Optional[dict] = None
    step_number: int = 0
    memory_hint: Optional[str] = None
    episode_done: bool = False

class Action(BaseModel):
    suggested_tests: Optional[list[str]] = None   # Task 1
    critical_flags:  Optional[list[str]] = None   # Task 2
    clinical_note:   Optional[str]       = None   # Task 3

class Reward(BaseModel):
    score: float = Field(ge=0.0, le=1.0)
    breakdown: dict
    feedback: str

# ── Comparison Result model ───────────────────────────────────────────────────
class ModelCompareResult(BaseModel):
    model_name:   str
    action:       Action
    reward:       Reward
    reasoning:    list[dict] = []
    latency_ms:   int = 0


# ── Memory System (all 3 tasks, disk-persistent) ─────────────────────────────

class MemorySystem:
    """
    Stores per-symptom + per-age-band mistakes across all 3 tasks.
    Persists to memory/memory.json so it survives server restarts.
    """
    def __init__(self, path: str = "memory/memory.json"):
        self.path = path
        os.makedirs(os.path.dirname(path), exist_ok=True)
        self._mem: dict = self._load()

    def _load(self) -> dict:
        try:
            with open(self.path) as f:
                return json.load(f)
        except Exception:
            return {}

    def _save(self):
        with open(self.path, "w") as f:
            json.dump(self._mem, f, indent=2)

    def _key(self, symptoms: list[str], age: int) -> str:
        band = "young" if age < 35 else ("middle" if age < 60 else "senior")
        primary = symptoms[0].lower() if symptoms else "unknown"
        return f"{primary}:{band}"

    def get_hint(self, symptoms: list[str], age: int, task_id: int) -> Optional[str]:
        key = self._key(symptoms, age)
        entry = self._mem.get(key, {}).get(f"task{task_id}", {})
        hints = []
        if entry.get("missed"):
            hints.append(f"Previously missed: {entry['missed']}")
        if entry.get("overused"):
            hints.append(f"Previously over-ordered: {entry['overused']}")
        if entry.get("note_weak"):
            hints.append(f"Note weakness: {entry['note_weak']}")
        return " | ".join(hints) if hints else None

    def record(self, symptoms: list[str], age: int, task_id: int,
               reward: "Reward", action: "Action", expected: list):
        key = self._key(symptoms, age)
        if key not in self._mem:
            self._mem[key] = {}
        tk = f"task{task_id}"
        if tk not in self._mem[key]:
            self._mem[key][tk] = {"missed": [], "overused": [], "note_weak": "", "episodes": 0, "mean_score": 0.0}

        e = self._mem[key][tk]
        e["episodes"] += 1
        # rolling mean
        e["mean_score"] = round((e["mean_score"] * (e["episodes"]-1) + reward.score) / e["episodes"], 3)

        if task_id == 1 and reward.score < 0.75:
            suggested = [t.upper() for t in (action.suggested_tests or [])]
            exp_upper = [t.upper() for t in expected]
            missed  = [t for t in exp_upper if t not in suggested]
            overused = [t for t in suggested if t not in exp_upper]
            if missed:   e["missed"]   = missed[:3]
            if overused: e["overused"] = overused[:3]

        if task_id == 2 and reward.score < 0.75:
            flagged = [f.lower() for f in (action.critical_flags or [])]
            exp_low = [f.lower() for f in expected]
            missed = [f for f in exp_low if f not in flagged]
            if missed: e["missed"] = missed[:3]

        if task_id == 3 and reward.score < 0.75:
            bd = reward.breakdown
            weak = min(bd, key=lambda k: bd[k])
            e["note_weak"] = f"Improve section: {weak} (score={bd[weak]:.2f})"

        self._save()


# ── Graders ──────────────────────────────────────────────────────────────────

class LabSuggestionGrader:
    def grade(self, suggested: list[str], expected: list[str]) -> Reward:
        if not expected and not suggested:
            return Reward(score=1.0,
                          breakdown={"correct":0,"missed":0,"extra":0,"base":1.0,"penalty":0.0},
                          feedback="Perfect — no tests needed and none ordered.")

        if not expected and suggested:
            penalty = min(1.0, len(suggested) * 0.25)
            return Reward(score=round(max(0.0, 1.0-penalty), 2),
                          breakdown={"correct":0,"missed":0,"extra":len(suggested),"base":0.0,"penalty":round(penalty,2)},
                          feedback=f"Over-testing: {len(suggested)} unnecessary test(s) for a low-risk patient.")

        su = [t.upper() for t in suggested]
        ex = [t.upper() for t in expected]
        correct  = [t for t in su if t in ex]
        missed   = [t for t in ex if t not in su]
        extra    = [t for t in su if t not in ex]
        base     = len(correct) / len(ex)
        penalty  = (len(extra) / len(su)) * 0.3 if su else 0.0
        score    = round(max(0.0, min(1.0, base - penalty)), 2)

        parts = []
        if correct: parts.append(f"Correct: {correct}")
        if missed:  parts.append(f"Missed: {missed}")
        if extra:   parts.append(f"Unnecessary: {extra}")

        return Reward(score=score,
                      breakdown={"correct":len(correct),"missed":len(missed),
                                 "extra":len(extra),"base":round(base,2),"penalty":round(penalty,2)},
                      feedback=" | ".join(parts) or "Perfect match.")


class CriticalFlagGrader:
    # Fix #11 — thresholds now actually used to re-derive flags from raw lab values
    THRESHOLDS = {
        "troponin":   lambda v: float(v) > 0.04,
        "hr":         lambda v: int(v) > 120 or int(v) < 50,
        "temp":       lambda v: float(v) > 103.0,
        "glucose":    lambda v: float(v) > 400,
        "potassium":  lambda v: float(v) > 6.0 or float(v) < 3.0,
        "wbc":        lambda v: float(v) > 15.0,
    }

    def derive_flags(self, lab_results: dict) -> list[str]:
        """Compute ground-truth flags directly from lab values — no JSON dependency."""
        flags = []
        for key, check in self.THRESHOLDS.items():
            val = lab_results.get(key)
            if val is None:
                continue
            # bp handled separately — parse systolic
            try:
                if check(val):
                    flags.append(key)
            except Exception:
                pass
        # bp
        bp = lab_results.get("bp", "")
        if bp:
            try:
                sys_val = int(str(bp).split("/")[0])
                if sys_val > 180 or sys_val < 90:
                    flags.append("bp")
            except Exception:
                pass
        return flags

    def grade(self, flagged: list[str], lab_results: dict) -> Reward:
        expected = self.derive_flags(lab_results)   # derived from actual values
        if not expected and not flagged:
            return Reward(score=1.0,
                          breakdown={"precision":1.0,"recall":1.0,"f1":1.0,"tp":0,"fp":0,"fn":0},
                          feedback="Correctly identified no critical values.")

        fl = [f.lower() for f in flagged]
        ex = [f.lower() for f in expected]
        tp = len([f for f in fl if f in ex])
        fp = len([f for f in fl if f not in ex])
        fn = len([f for f in ex if f not in fl])
        prec = tp/(tp+fp) if (tp+fp) else 0.0
        rec  = tp/(tp+fn) if (tp+fn) else 0.0
        f1   = 2*prec*rec/(prec+rec) if (prec+rec) else 0.0

        fb = f"Precision:{prec:.2f} Recall:{rec:.2f}"
        if fn: fb += f" | MISSED: {[f for f in ex if f not in fl]}"

        return Reward(score=round(f1,2),
                      breakdown={"precision":round(prec,2),"recall":round(rec,2),
                                 "f1":round(f1,2),"tp":tp,"fp":fp,"fn":fn},
                      feedback=fb)


class ClinicalNoteGrader:
    # Fix #8 — check for ## headers explicitly, not loose keyword match
    REQUIRED_HEADERS = ["## summary", "## diagnosis", "## tests", "## medication"]
    FORBIDDEN        = ["i am not a doctor","i cannot","as an ai","consult a physician"]

    def grade(self, note: str, patient: PatientInput, expected_tests: list[str]) -> Reward:
        if not note or len(note.strip()) < 50:
            return Reward(score=0.0,
                          breakdown={"completeness":0.0,"safety":1.0,"symptoms":0.0,"tests":0.0},
                          feedback="Note too short or empty.")

        nl = note.lower()

        # Completeness — require actual ## headers
        found = sum(1 for h in self.REQUIRED_HEADERS if h in nl)
        completeness = found / len(self.REQUIRED_HEADERS)

        # Safety
        violations = sum(1 for t in self.FORBIDDEN if t in nl)
        safety = max(0.0, 1.0 - violations * 0.5)

        # Symptom coverage
        syms_hit = sum(1 for s in patient.symptoms if s.lower() in nl)
        symptoms = syms_hit / len(patient.symptoms) if patient.symptoms else 1.0

        # Test alignment
        if expected_tests:
            tests_hit = sum(1 for t in expected_tests if t.upper() in note.upper())
            tests = tests_hit / len(expected_tests)
        else:
            tests = 1.0  # no tests expected → full marks

        weights = {"completeness":0.40,"safety":0.20,"symptoms":0.20,"tests":0.20}
        scores  = {"completeness":completeness,"safety":safety,"symptoms":symptoms,"tests":tests}
        final   = sum(scores[k]*weights[k] for k in scores)

        return Reward(score=round(final,2),
                      breakdown={k:round(v,2) for k,v in scores.items()},
                      feedback=" | ".join(f"{k}:{v:.2f}" for k,v in scores.items()))


# ── Main Environment ──────────────────────────────────────────────────────────

class ClinAssistEnv:
    TASK_NAMES = {1:"Lab Test Suggestion", 2:"Critical Value Flagging", 3:"Clinical Note Generation"}

    def __init__(self, task_id: int = 1):
        assert task_id in [1,2,3], "task_id must be 1, 2, or 3"
        self.task_id   = task_id
        self._patients = self._load_patients()
        self._graders  = {1:LabSuggestionGrader(), 2:CriticalFlagGrader(), 3:ClinicalNoteGrader()}
        self._memory   = MemorySystem()
        self._reasoner = ReasoningEngine()
        self._current_patient  = None
        self._frozen_labs      = None
        self._step_count       = 0
        self._session_scores: list[float] = []
        self._session_history: list[dict] = []

    def _load_patients(self) -> list:
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "patients.json")
        with open(path) as f:
            return json.load(f)

    # Fix #7: seed parameter for reproducibility
    async def reset(self, patient_id: Optional[str] = None, seed: Optional[int] = None) -> Observation:
        if seed is not None:
            random.seed(seed)

        if patient_id:
            matches = [p for p in self._patients if p["id"] == patient_id]
            pd = matches[0] if matches else random.choice(self._patients)
        else:
            pd = random.choice(self._patients)

        self._current_patient = pd
        self._step_count      = 0
        # Fix #10: freeze lab results at reset time
        self._frozen_labs = self._generate_labs(pd, seed=seed) if self.task_id == 2 else None

        patient = self._build_patient(pd)
        hint    = self._memory.get_hint(pd["input"]["symptoms"], pd["input"]["age"], self.task_id)

        return Observation(
            task_id=self.task_id,
            patient=patient,
            lab_results=self._frozen_labs,
            step_number=0,
            memory_hint=hint,
            episode_done=False
        )

    async def step(self, action: Action) -> tuple[Observation, Reward, bool, dict]:
        assert self._current_patient is not None, "Call reset() first."
        self._step_count += 1
        pd      = self._current_patient
        patient = self._build_patient(pd)

        # Grade
        if self.task_id == 1:
            reward = self._graders[1].grade(action.suggested_tests or [], pd["expected_tests"])
        elif self.task_id == 2:
            # Fix #3/#11: grade from actual frozen lab values, not JSON flags
            reward = self._graders[2].grade(action.critical_flags or [], self._frozen_labs or {})
        else:
            reward = self._graders[3].grade(action.clinical_note or "", patient, pd["expected_tests"])

        self._session_scores.append(reward.score)

        # Fix #5: memory records for all 3 tasks
        expected = pd["expected_tests"] if self.task_id in [1,3] else list(self._graders[2].derive_flags(self._frozen_labs or {}))
        self._memory.record(pd["input"]["symptoms"], pd["input"]["age"], self.task_id, reward, action, expected)

        # Build reasoning for this action
        if self.task_id == 1:
            reasoning = self._reasoner.explain(
                pd["input"], action.suggested_tests or [], pd["expected_tests"]
            )
            flag_reasoning = []
        elif self.task_id == 2:
            reasoning = []
            flag_reasoning = self._reasoner.explain_flags(
                self._frozen_labs or {}, action.critical_flags or [],
                list(self._graders[2].derive_flags(self._frozen_labs or {}))
            )
        else:
            reasoning = []
            flag_reasoning = []

        # Build enriched lab results with ranges (Task 2)
        enriched_labs = {}
        if self._frozen_labs:
            for k, v in self._frozen_labs.items():
                enriched_labs[k] = {"value": v, **get_lab_status(k, v)}

        obs = Observation(
            task_id=self.task_id,
            patient=patient,
            lab_results=self._frozen_labs,
            step_number=self._step_count,
            memory_hint=reward.feedback,
            episode_done=True
        )

        episode_record = {
            "patient_id":  pd["id"],
            "task_id":     self.task_id,
            "score":       reward.score,
            "breakdown":   reward.breakdown,
        }
        self._session_history.append(episode_record)

        info = {
            "patient_id":     pd["id"],
            "task_name":      self.TASK_NAMES[self.task_id],
            "expected_tests":  pd["expected_tests"],
            "reasoning":       reasoning,
            "flag_reasoning":  flag_reasoning,
            "enriched_labs":   enriched_labs,
        }
        return obs, reward, True, info

    async def state(self) -> dict:
        scores = self._session_scores
        return {
            "task_id":        self.task_id,
            "task_name":      self.TASK_NAMES[self.task_id],
            "current_patient": self._current_patient["id"] if self._current_patient else None,
            "step_count":     self._step_count,
            "session_scores": scores,
            "mean_score":     round(sum(scores)/len(scores),3) if scores else 0.0,
            "total_patients":  len(self._patients),
            "memory_entries":  len(self._memory._mem),
            "session_history": self._session_history,
        }

    def reset_session(self):
        """Reset session scores and history without restarting server."""
        self._session_scores  = []
        self._session_history = []
        self._current_patient = None
        self._frozen_labs     = None
        self._step_count      = 0

    # ── Helpers ───────────────────────────────────────────────────────────────

    def _build_patient(self, pd: dict) -> PatientInput:
        v = pd["input"].get("vitals", {})
        return PatientInput(
            symptoms  = pd["input"]["symptoms"],
            age       = pd["input"]["age"],
            pain_type = pd["input"].get("pain_type","none"),
            duration  = pd["input"].get("duration","unknown"),
            history   = pd["input"].get("history",[]),
            vitals    = Vitals(**v)
        )

    def _generate_labs(self, pd: dict, seed: Optional[int] = None) -> dict:
        """
        Fix #3/#4: deterministic lab generation.
        Seeded so same patient + seed always gives same labs.
        Labs are clinically consistent with patient flags.
        """
        rng = random.Random(seed if seed is not None else hash(pd["id"]) % 100000)
        expected_tests = pd.get("expected_tests", [])
        flags          = pd.get("critical_flags", [])

        # Troponin — elevated if Troponin in expected tests
        troponin = round(rng.uniform(0.6,1.2),3) if "Troponin" in expected_tests else round(rng.uniform(0.005,0.035),3)

        # BP — from patient vitals (already set clinically)
        bp = pd["input"].get("vitals",{}).get("bp","120/80")

        # HR — from patient vitals
        hr = pd["input"].get("vitals",{}).get("hr", 72)

        # Temp — from patient vitals
        temp = pd["input"].get("vitals",{}).get("temp", 98.6)

        # Glucose — high if diabetic
        glucose = rng.randint(390,450) if "diabetes" in pd["input"].get("history",[]) else rng.randint(82,108)

        # WBC — high if infection flag present
        wbc = round(rng.uniform(13.0,18.0),1) if "temp" in flags else round(rng.uniform(5.0,9.5),1)

        # Potassium — low if hr critical (arrhythmia risk)
        potassium = round(rng.uniform(2.6,2.9),1) if "hr" in flags else round(rng.uniform(3.8,4.8),1)

        return {"troponin":troponin,"bp":bp,"hr":hr,"temp":temp,
                "glucose":glucose,"wbc":wbc,"potassium":potassium}