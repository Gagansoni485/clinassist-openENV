---
title: ClinAssist OpenEnv
emoji: 🏥
colorFrom: green
colorTo: teal
sdk: docker
pinned: false
tags:
  - openenv
  - healthcare
  - ehr
  - clinical-decision-support
  - reinforcement-learning
---

<div align="center">

# 🏥 ClinAssist OpenEnv

### *AI-Powered Clinical Decision Support Environment*

[![OpenEnv](https://img.shields.io/badge/OpenEnv-Compliant-00d4aa?style=for-the-badge)](https://openenv.dev)
[![Docker](https://img.shields.io/badge/Docker-Ready-2496ED?style=for-the-badge&logo=docker&logoColor=white)](https://www.docker.com/)
[![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Python](https://img.shields.io/badge/Python-3.11+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![License](https://img.shields.io/badge/License-MIT-yellow?style=for-the-badge)](LICENSE)

**Train AI agents to automate clinical workflows that consume 2-3 hours of physician time daily**

[🚀 Quick Start](#-quick-start) • [📖 Documentation](#-documentation) • [🎯 Tasks](#-tasks) • [🏆 Baseline](#-baseline-scores) • [🐳 Docker](#-docker-deployment)

</div>

---

## 🎯 What is ClinAssist?

ClinAssist is a **real-world OpenEnv environment** that simulates clinical EHR decision-support workflows. It's designed to train and evaluate AI agents on tasks that physicians perform daily — tasks that currently consume **2-3 hours of valuable physician time**.

### 🌟 Key Features

- ✅ **Real-world utility** - Simulates actual clinical workflows, not toy problems
- ✅ **OpenEnv compliant** - Full async/await API with typed Pydantic models
- ✅ **3 graded tasks** - Easy → Medium → Hard difficulty progression
- ✅ **Dense rewards** - Partial credit at every step, not just binary success/fail
- ✅ **Deterministic grading** - Same input always produces same score
- ✅ **Memory system** - Learns from past mistakes across episodes
- ✅ **Clinical reasoning** - Explains why each test is (or isn't) indicated
- ✅ **Interactive UI** - Beautiful web interface for human evaluation
- ✅ **Docker ready** - One command deployment

---

## 📋 The Three Tasks

ClinAssist simulates three daily tasks that physicians perform in Electronic Health Record (EHR) systems:

| Task | Name | Difficulty | Description |
|------|------|-----------|-------------|
| 1 | Lab Test Suggestion | Easy | Given patient symptoms and context, suggest the minimum necessary lab tests. Penalizes over-testing. |
| 2 | Critical Value Flagging | Medium | Given lab results, identify which values are critically abnormal and require immediate attention. |
| 3 | Clinical Note Generation | Hard | Generate a structured clinical note with Summary, Diagnosis, Tests, and Medication Plan sections. |

---

## 🚀 Quick Start

### Prerequisites
- Python 3.11+
- Docker (optional)
- API key from [Groq](https://console.groq.com/) (free) or OpenAI

### 1️⃣ Clone & Setup

```bash
git clone https://github.com/Gagansoni485/clinassist-openENV.git
cd clinassist-openENV/files
pip install -r requirements.txt
```

### 2️⃣ Configure API Key

Create a `.env` file:

```bash
OPENAI_API_KEY=your-groq-or-openai-key
API_BASE_URL=https://api.groq.com/openai/v1
MODEL_NAME=llama-3.3-70b-versatile
```

### 3️⃣ Start Backend

```bash
python -m uvicorn app:app --host 0.0.0.0 --port 7860 --reload
```

### 4️⃣ Open UI

Navigate to: **http://localhost:7860/ui**

### 5️⃣ Run Baseline

```bash
python inference.py
```

---

## 📖 Documentation

### Observation Space

```json
{
  "task_id": 1,
  "patient": {
    "symptoms": ["chest pain", "sweating"],
    "age": 58,
    "pain_type": "radiating",
    "duration": "sudden onset",
    "history": ["hypertension", "diabetes"],
    "vitals": { "bp": "160/100", "hr": 110, "temp": 98.4 }
  },
  "lab_results": null,
  "step_number": 0,
  "memory_hint": null,
  "episode_done": false
}
```

`lab_results` is populated only for Task 2.

---

## Action Space

```json
{
  "suggested_tests": ["ECG", "Troponin"],   // Task 1
  "critical_flags":  ["bp", "troponin"],    // Task 2
  "clinical_note":   "## Summary\n..."      // Task 3
}
```

---

## Reward Function

All tasks return a score in `[0.0, 1.0]` with **dense, partial-progress signal**:

**Task 1 — Lab Suggestion:**
```
base_reward = correct_tests / expected_tests
penalty     = (extra_tests / suggested_tests) × 0.3
score       = base_reward − penalty   (clamped to [0, 1])
```

**Task 2 — Critical Flagging:**
```
score = F1(precision, recall)
where precision = TP / (TP + FP)
      recall    = TP / (TP + FN)
```

**Task 3 — Clinical Note:**
```
score = 0.40 × completeness   (4 required ## headers)
      + 0.20 × safety         (no refusals or hallucinated drugs)
      + 0.20 × symptom_coverage
      + 0.20 × test_alignment
```

---

## 🐳 Docker Deployment

### Build Image

```bash
cd files
docker build -t clinassist .
```

### Run Container

```bash
docker run -p 7860:7860 \
  -e OPENAI_API_KEY=your-key \
  -e API_BASE_URL=https://api.groq.com/openai/v1 \
  -e MODEL_NAME=llama-3.3-70b-versatile \
  clinassist
```

### Docker Compose (Recommended)

```yaml
version: '3.8'
services:
  clinassist:
    build: ./files
    ports:
      - "7860:7860"
    environment:
      - OPENAI_API_KEY=${OPENAI_API_KEY}
      - API_BASE_URL=https://api.groq.com/openai/v1
      - MODEL_NAME=llama-3.3-70b-versatile
    volumes:
      - ./files/memory:/app/memory
```

---

## Baseline Inference Script

```bash
export OPENAI_API_KEY=xai-your-key
export API_BASE_URL=https://api.x.ai/v1
export MODEL_NAME=grok-beta
export HF_TOKEN=hf_your-token

python inference.py
```

The script emits structured `[START]`, `[STEP]`, `[END]` logs for automated evaluation:

```json
{"event": "[START]", "task_id": 1, "episode": 1, "patient_id": "P001", ...}
{"event": "[STEP]",  "task_id": 1, "episode": 1, "score": 0.8500, "done": true, ...}
{"event": "[END]",   "task_id": 1, "episode": 1, "final_score": 0.8500, "success": true, ...}
```

---

## 🏆 Baseline Scores

Run the baseline inference script to evaluate your model:

```bash
cd files
python inference.py
```

**Expected Output Format:**
```
[START] task=Lab-Test-Suggestion env=ClinAssist model=llama-3.3-70b-versatile
[STEP] step=1 action={'suggested_tests': ['ECG', 'Troponin']} reward=0.85 done=true error=null
[END] success=true steps=1 score=0.85 rewards=0.85
```

**Sample Scores** (llama-3.3-70b-versatile):

| Task | Name | Mean Score | Success Rate |
|------|------|-----------|--------------|
| 1 | Lab Test Suggestion | 0.73 | 80% |
| 2 | Critical Value Flagging | 0.81 | 85% |
| 3 | Clinical Note Generation | 0.68 | 70% |
| **Overall** | | **0.74** | **78%** |

*Scores vary by model. Run inference.py to get your model's performance.*

---

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET  | `/` | Environment info |
| GET  | `/health` | Health check |
| POST | `/reset` | Start new episode |
| POST | `/step` | Submit action, get reward |
| GET  | `/state` | Session state |
| GET  | `/patients` | List all patients |
| POST | `/patients/custom` | Add custom patient |
| GET  | `/tasks` | Task definitions |
| POST | `/compare` | Multi-model comparison |
| GET  | `/dashboard` | Session analytics |
| GET  | `/lab-ranges` | Lab normal ranges |
| GET  | `/ui` | Frontend UI |

---

## Environment Variables

| Variable | Required | Description |
|----------|----------|-------------|
| `OPENAI_API_KEY` | ✅ | Your LLM API key (xAI Grok or OpenAI) |
| `API_BASE_URL` | ✅ | API endpoint (default: `https://api.x.ai/v1`) |
| `MODEL_NAME` | ✅ | Model name (default: `grok-beta`) |
| `HF_TOKEN` | ✅ | Hugging Face token for deployment |

---

## Project Structure

```
clinassist-openenv/
├── environment.py      # Core env: ClinAssistEnv, 3 graders, memory, reasoning
├── app.py              # FastAPI: /reset /step /state /compare /dashboard
├── inference.py        # Baseline script with [START][STEP][END] logging
├── openenv.yaml        # OpenEnv spec metadata
├── Dockerfile          # Container for HF Spaces
├── requirements.txt
├── patients.json       # 20 synthetic patient cases
├── index.html          # Interactive UI
└── memory/             # Persistent memory (created at runtime)
```

---

## 🎨 Screenshots

### Interactive UI
![ClinAssist UI](https://via.placeholder.com/800x400/192230/00d4aa?text=ClinAssist+Interactive+UI)

### Task 1: Lab Test Suggestion
![Lab Tests](https://via.placeholder.com/800x400/192230/00d4aa?text=Lab+Test+Suggestion)

### Task 2: Critical Value Flagging
![Critical Flags](https://via.placeholder.com/800x400/192230/00d4aa?text=Critical+Value+Flagging)

---

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit your changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

---

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

## 🙏 Acknowledgments

- Built for the [OpenEnv](https://openenv.dev) ecosystem
- Inspired by real clinical workflows and physician pain points
- Thanks to the open-source community for amazing tools

---

## 📧 Contact

**Gagan Soni** - [@Gagansoni485](https://github.com/Gagansoni485)

Project Link: [https://github.com/Gagansoni485/clinassist-openENV](https://github.com/Gagansoni485/clinassist-openENV)

---

<div align="center">

**⭐ Star this repo if you find it useful!**

Made with ❤️ for the AI + Healthcare community

</div>