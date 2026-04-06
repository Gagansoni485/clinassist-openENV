<div align="center">

# 🏥 ClinAssist OpenEnv

### *AI-Powered Clinical Decision Support Environment*

[![OpenEnv](https://img.shields.io/badge/OpenEnv-Compliant-00d4aa?style=for-the-badge)](https://openenv.dev)
[![Docker](https://img.shields.io/badge/Docker-Ready-2496ED?style=for-the-badge&logo=docker&logoColor=white)](https://www.docker.com/)
[![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Python](https://img.shields.io/badge/Python-3.11+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![License](https://img.shields.io/badge/License-MIT-yellow?style=for-the-badge)](LICENSE)

**Train AI agents to automate clinical workflows that consume 2-3 hours of physician time daily**

[🚀 Quick Start](#-quick-start) • [📖 Full Docs](files/README.md) • [🎯 Tasks](#-the-three-tasks) • [🏆 Baseline](#-baseline-scores) • [🐳 Docker](#-docker-quick-start)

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

| Task | Difficulty | Description | Scoring |
|------|-----------|-------------|---------|
| **1. Lab Test Suggestion** | 🟢 Easy | Suggest minimum necessary lab tests. Penalizes over-testing. | Precision-based with penalty |
| **2. Critical Value Flagging** | 🟡 Medium | Identify dangerously abnormal lab values requiring immediate attention. | F1 score |
| **3. Clinical Note Generation** | 🔴 Hard | Generate structured clinical note with 4 required sections. | Rubric-based (completeness, safety, coverage) |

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

Create `files/.env`:

```bash
OPENAI_API_KEY=your-groq-or-openai-key
API_BASE_URL=https://api.groq.com/openai/v1
MODEL_NAME=llama-3.3-70b-versatile
```

### 3️⃣ Start Backend

```bash
cd files
python -m uvicorn app:app --host 0.0.0.0 --port 7860 --reload
```

### 4️⃣ Open UI

Navigate to: **http://localhost:7860/ui**

### 5️⃣ Run Baseline

```bash
cd files
python inference.py
```

---

## 🐳 Docker Quick Start

```bash
cd files
docker build -t clinassist .
docker run -p 7860:7860 \
  -e OPENAI_API_KEY=your-key \
  -e API_BASE_URL=https://api.groq.com/openai/v1 \
  -e MODEL_NAME=llama-3.3-70b-versatile \
  clinassist
```

Then open: **http://localhost:7860/ui**

---

## 🏆 Baseline Scores

Run the baseline inference script to evaluate your model:

```bash
cd files
python inference.py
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

## 📁 Project Structure

```
clinassist-openENV/
├── files/                    # Core OpenEnv environment
│   ├── environment.py        # Environment logic + 3 graders
│   ├── app.py                # FastAPI server (async/await)
│   ├── inference.py          # Baseline script with structured logging
│   ├── patients.json         # 20 synthetic patient cases
│   ├── index.html            # Interactive UI
│   ├── openenv.yaml          # OpenEnv metadata
│   ├── Dockerfile            # Container config
│   ├── requirements.txt      # Python dependencies
│   └── README.md             # Full documentation
│
└── clinassist/clinassist/    # React frontend (optional)
    ├── src/                  # React components
    ├── package.json          # Node dependencies
    └── ...
```

---

## 🎨 Features

### 🧠 Intelligent Memory System
- Learns from past mistakes across episodes
- Provides hints based on symptom patterns and age groups
- Persists to disk for long-term learning

### 🔍 Clinical Reasoning Engine
- Explains why each test is (or isn't) indicated
- Rule-based, deterministic reasoning (no LLM needed)
- Provides confidence scores for each suggestion

### 📊 Rich Feedback
- Detailed score breakdowns for every action
- Identifies missed tests, unnecessary tests, and correct choices
- Explains critical value thresholds with clinical context

### 🎯 Deterministic Grading
- Same input always produces same score
- Seeded random generation for reproducibility
- Clear success/failure criteria

---

## 🔧 API Endpoints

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
| GET  | `/ui` | Interactive UI |
| GET  | `/docs` | API documentation |

---

## 📖 Full Documentation

For complete documentation including:
- Detailed observation/action space definitions
- Reward function formulas
- Task-specific grading criteria
- Advanced usage examples
- Deployment guides

See: **[files/README.md](files/README.md)**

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

[Report Bug](https://github.com/Gagansoni485/clinassist-openENV/issues) • [Request Feature](https://github.com/Gagansoni485/clinassist-openENV/issues)

</div>
