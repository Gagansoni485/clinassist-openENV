import { useState, useEffect, useRef } from "react";
import { motion, useInView, AnimatePresence } from "framer-motion";

const NAV_LINKS = [
  { label: "Overview", href: "#overview" },
  { label: "Tasks", href: "#tasks" },
  { label: "API", href: "#api" },
  { label: "Scores", href: "#scores" },
  { label: "Setup", href: "#setup" },
];

function Navbar() {
  const [scrolled, setScrolled] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);

  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 40);
    window.addEventListener("scroll", onScroll);
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  return (
    <motion.nav
      initial={{ y: -60, opacity: 0 }}
      animate={{ y: 0, opacity: 1 }}
      transition={{ duration: 0.6, ease: "easeOut" }}
      className={`fixed top-0 left-0 right-0 z-50 transition-all duration-500 ${
        scrolled ? "py-3 glass-card border-b border-white/5" : "py-5 bg-transparent"
      }`}
    >
      <div className="max-w-6xl mx-auto px-6 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-teal-500 to-cyan-500 flex items-center justify-center text-white font-bold text-sm shadow-lg">
            CA
          </div>
          <span className="font-semibold text-white tracking-tight">ClinAssist</span>
          <span className="text-xs px-2 py-0.5 rounded-full bg-teal-500/20 text-teal-300 border border-teal-500/30 font-mono">
            OpenEnv
          </span>
        </div>

        <div className="hidden md:flex items-center gap-8">
          {NAV_LINKS.map((link) => (
            <a
              key={link.label}
              href={link.href}
              className="text-sm text-white/60 hover:text-white transition-colors duration-200"
            >
              {link.label}
            </a>
          ))}
        </div>

        <div className="hidden md:flex items-center gap-3">
          <a
            href="https://github.com"
            target="_blank"
            rel="noopener noreferrer"
            className="flex items-center gap-2 px-4 py-2 rounded-lg border border-white/10 text-sm text-white/70 hover:text-white hover:border-teal-500/50 hover:bg-teal-500/10 transition-all duration-200"
          >
            <svg className="w-4 h-4" fill="currentColor" viewBox="0 0 24 24">
              <path d="M12 0C5.374 0 0 5.373 0 12c0 5.302 3.438 9.8 8.207 11.387.599.111.793-.261.793-.577v-2.234c-3.338.726-4.033-1.416-4.033-1.416-.546-1.387-1.333-1.756-1.333-1.756-1.089-.745.083-.729.083-.729 1.205.084 1.839 1.237 1.839 1.237 1.07 1.834 2.807 1.304 3.492.997.107-.775.418-1.305.762-1.604-2.665-.305-5.467-1.334-5.467-5.931 0-1.311.469-2.381 1.236-3.221-.124-.303-.535-1.524.117-3.176 0 0 1.008-.322 3.301 1.23A11.509 11.509 0 0 1 12 5.803c1.02.005 2.047.138 3.006.404 2.291-1.552 3.297-1.23 3.297-1.23.653 1.653.242 2.874.118 3.176.77.84 1.235 1.911 1.235 3.221 0 4.609-2.807 5.624-5.479 5.921.43.372.823 1.102.823 2.222v3.293c0 .319.192.694.801.576C20.566 21.797 24 17.3 24 12c0-6.627-5.373-12-12-12z"/>
            </svg>
            GitHub
          </a>
          <a
            href="https://huggingface.co"
            target="_blank"
            rel="noopener noreferrer"
            className="px-4 py-2 rounded-lg bg-gradient-to-r from-teal-600 to-cyan-600 text-sm text-white font-medium hover:from-teal-500 hover:to-cyan-500 transition-all duration-200 shadow-lg shadow-teal-500/25"
          >
            HF Space
          </a>
        </div>

        <button
          className="md:hidden text-white/70 hover:text-white p-2"
          onClick={() => setMobileOpen(!mobileOpen)}
        >
          <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            {mobileOpen
              ? <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
              : <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 6h16M4 12h16M4 18h16" />
            }
          </svg>
        </button>
      </div>

      <AnimatePresence>
        {mobileOpen && (
          <motion.div
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: "auto" }}
            exit={{ opacity: 0, height: 0 }}
            className="md:hidden glass-card border-t border-white/5 px-6 py-4 flex flex-col gap-4"
          >
            {NAV_LINKS.map((link) => (
              <a
                key={link.label}
                href={link.href}
                className="text-sm text-white/60 hover:text-white transition-colors"
                onClick={() => setMobileOpen(false)}
              >
                {link.label}
              </a>
            ))}
          </motion.div>
        )}
      </AnimatePresence>
    </motion.nav>
  );
}

function AnimatedCounter({ target, duration = 2 }: { target: number; duration?: number }) {
  const [count, setCount] = useState(0);
  const ref = useRef<HTMLSpanElement>(null);
  const inView = useInView(ref, { once: true });

  useEffect(() => {
    if (!inView) return;
    const steps = 60;
    const increment = target / steps;
    let current = 0;
    const timer = setInterval(() => {
      current += increment;
      if (current >= target) {
        setCount(target);
        clearInterval(timer);
      } else {
        setCount(Math.floor(current));
      }
    }, (duration * 1000) / steps);
    return () => clearInterval(timer);
  }, [inView, target, duration]);

  return <span ref={ref}>{count}</span>;
}

function CodeBlock({ code, lang = "json" }: { code: string; lang?: string }) {
  const [copied, setCopied] = useState(false);

  const handleCopy = () => {
    navigator.clipboard.writeText(code);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <div className="relative code-block rounded-xl overflow-hidden">
      <div className="flex items-center justify-between px-4 py-2 border-b border-teal-500/15 bg-black/20">
        <div className="flex items-center gap-2">
          <div className="w-3 h-3 rounded-full bg-red-500/70" />
          <div className="w-3 h-3 rounded-full bg-yellow-500/70" />
          <div className="w-3 h-3 rounded-full bg-teal-500/70" />
        </div>
        <span className="text-xs text-white/30 font-mono">{lang}</span>
        <button
          onClick={handleCopy}
          className="text-xs text-white/40 hover:text-white/80 transition-colors flex items-center gap-1"
        >
          {copied ? (
            <>
              <svg className="w-3 h-3" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
              </svg>
              Copied
            </>
          ) : (
            <>
              <svg className="w-3 h-3" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8 16H6a2 2 0 01-2-2V6a2 2 0 012-2h8a2 2 0 012 2v2m-6 12h8a2 2 0 002-2v-8a2 2 0 00-2-2h-8a2 2 0 00-2 2v8a2 2 0 002 2z" />
              </svg>
              Copy
            </>
          )}
        </button>
      </div>
      <pre className="p-4 text-sm overflow-x-auto text-teal-300/90 leading-relaxed">
        <code>{code}</code>
      </pre>
    </div>
  );
}

function SectionHeader({ tag, title, subtitle }: { tag: string; title: string; subtitle?: string }) {
  const ref = useRef<HTMLDivElement>(null);
  const inView = useInView(ref, { once: true, margin: "-80px" });

  return (
    <motion.div
      ref={ref}
      initial={{ opacity: 0, y: 30 }}
      animate={inView ? { opacity: 1, y: 0 } : {}}
      transition={{ duration: 0.6 }}
      className="text-center mb-16"
    >
      <span className="inline-block text-xs font-mono px-3 py-1 rounded-full bg-teal-500/15 text-teal-300 border border-teal-500/25 mb-4 uppercase tracking-widest">
        {tag}
      </span>
      <h2 className="text-3xl md:text-4xl font-bold text-white mb-4">{title}</h2>
      {subtitle && (
        <p className="text-white/50 max-w-2xl mx-auto text-lg leading-relaxed">{subtitle}</p>
      )}
    </motion.div>
  );
}

const OBSERVATION_JSON = `{
  "task_id": 1,
  "patient": {
    "symptoms": ["chest pain"],
    "age": 55,
    "pain_type": "radiating",
    "duration": "sudden onset",
    "history": ["hypertension", "diabetes"],
    "vitals": {
      "bp": "160/100",
      "hr": 110,
      "temp": 98.4
    }
  },
  "lab_results": null,
  "step_number": 0,
  "feedback": null,
  "episode_done": false
}`;

const ACTION_JSON = `{
  "suggested_tests": ["ECG", "Troponin"],
  "critical_flags": ["bp", "hr"],
  "clinical_note": "## Summary\\n..."
}`;

const PYTHON_CODE = `import requests

# Reset environment
obs = requests.post(
    "http://localhost:7860/reset",
    json={"task_id": 1}
).json()

# Submit action
result = requests.post(
    "http://localhost:7860/step",
    json={
        "task_id": 1,
        "suggested_tests": ["ECG", "Troponin"]
    }
).json()

print(result["reward"]["score"])  # 0.75`;

const BASH_SETUP = `git clone https://github.com/yourusername/clinassist-openenv
cd clinassist-openenv

pip install -r requirements.txt
uvicorn app:app --port 7860`;

const DOCKER_CODE = `docker build -t clinassist .
docker run -p 7860:7860 clinassist`;

const TASKS = [
  {
    id: 1,
    name: "Lab Test Suggestion",
    difficulty: "Easy",
    difficultyColor: "text-emerald-400 bg-emerald-500/15 border-emerald-500/30",
    icon: "🧪",
    description: "Given patient symptoms and context, suggest the minimum necessary diagnostic tests to avoid over-testing.",
    grader: "Deterministic (precision/penalty)",
    formula: "score = (correct / expected) - (extra / suggested) × 0.3",
    range: "0.0 – 1.0",
    color: "from-emerald-600/20 to-emerald-900/10",
    borderColor: "border-emerald-500/20",
    glowColor: "group-hover:shadow-emerald-500/10",
  },
  {
    id: 2,
    name: "Critical Value Flagging",
    difficulty: "Medium",
    difficultyColor: "text-amber-400 bg-amber-500/15 border-amber-500/30",
    icon: "🚨",
    description: "Identify which lab results require immediate physician attention to prevent patient harm.",
    grader: "Deterministic (F1 score)",
    formula: "score = F1(precision, recall) = 2·P·R / (P + R)",
    range: "0.0 – 1.0",
    color: "from-amber-600/20 to-amber-900/10",
    borderColor: "border-amber-500/20",
    glowColor: "group-hover:shadow-amber-500/10",
  },
  {
    id: 3,
    name: "Clinical Note Generation",
    difficulty: "Hard",
    difficultyColor: "text-rose-400 bg-rose-500/15 border-rose-500/30",
    icon: "📋",
    description: "Produce a structured clinical note with diagnosis, medication plan, and follow-up recommendations.",
    grader: "Rubric-based multi-criterion",
    formula: "0.4×completeness + 0.2×safety + 0.2×symptoms + 0.2×tests",
    range: "0.0 – 1.0",
    color: "from-rose-600/20 to-rose-900/10",
    borderColor: "border-rose-500/20",
    glowColor: "group-hover:shadow-rose-500/10",
  },
];

const API_ENDPOINTS = [
  { method: "POST", path: "/reset", desc: "Start new episode", color: "text-teal-400 bg-teal-500/15" },
  { method: "POST", path: "/step", desc: "Submit action", color: "text-teal-400 bg-teal-500/15" },
  { method: "GET", path: "/state", desc: "Get current environment state", color: "text-cyan-400 bg-cyan-500/15" },
  { method: "GET", path: "/patients", desc: "List all patient cases", color: "text-cyan-400 bg-cyan-500/15" },
  { method: "GET", path: "/tasks", desc: "Task definitions & graders", color: "text-cyan-400 bg-cyan-500/15" },
  { method: "GET", path: "/health", desc: "Server health check", color: "text-emerald-400 bg-emerald-500/15" },
];

const BASELINE_SCORES = [
  { task: "Lab Test Suggestion", mean: 0.68, min: 0.40, max: 1.00, color: "from-emerald-500 to-emerald-700" },
  { task: "Critical Value Flagging", mean: 0.74, min: 0.50, max: 1.00, color: "from-amber-500 to-amber-700" },
  { task: "Clinical Note Generation", mean: 0.61, min: 0.40, max: 0.80, color: "from-rose-500 to-rose-700" },
  { task: "Overall", mean: 0.68, min: null, max: null, color: "from-teal-500 to-cyan-600" },
];

const WHY_MATTERS = [
  {
    icon: "⏱",
    stat: "2–3 hrs",
    label: "Daily documentation per physician",
    color: "from-teal-600/30 to-teal-800/10 border-teal-500/20",
  },
  {
    icon: "💸",
    stat: "Billions",
    label: "Lost to over-testing in India annually",
    color: "from-amber-600/30 to-amber-800/10 border-amber-500/20",
  },
  {
    icon: "⚠",
    stat: "Fatal",
    label: "Consequence of missed critical lab values",
    color: "from-rose-600/30 to-rose-800/10 border-rose-500/20",
  },
  {
    icon: "🧠",
    stat: "0",
    label: "Grounded benchmarks for clinical AI tools",
    color: "from-cyan-600/30 to-cyan-800/10 border-cyan-500/20",
  },
];

export default function Home() {
  return (
    <div className="min-h-screen mesh-bg text-white overflow-x-hidden">
      <Navbar />

      {/* Hero */}
      <section className="relative min-h-screen pb-0 hero-glow overflow-hidden" id="overview">
        {/* Full-bleed doctor image — right half, from very top */}
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ duration: 1.1, ease: "easeOut" }}
          className="absolute top-0 right-0 bottom-0 hidden lg:block"
          style={{ width: "52%" }}
        >
          {/* Doctor image */}
          <img src="/doctor.webp" alt="Doctor" className="w-full h-full object-cover" />
          {/* Dark teal color-grade overlay */}
          <div className="absolute inset-0" style={{ background: "linear-gradient(160deg, rgba(6,20,18,0.45) 0%, rgba(13,37,32,0.25) 50%, rgba(6,20,18,0.1) 100%)" }} />
          {/* Fade to dark on left edge */}
          <div className="absolute inset-y-0 left-0 w-56" style={{ background: "linear-gradient(to right, hsl(160 15% 4%) 0%, transparent 100%)" }} />
          {/* Fade to dark at top */}
          <div className="absolute top-0 left-0 right-0 h-32" style={{ background: "linear-gradient(to bottom, hsl(160 15% 4%) 0%, transparent 100%)" }} />
          {/* Fade to dark at bottom */}
          <div className="absolute bottom-0 left-0 right-0 h-64" style={{ background: "linear-gradient(to top, hsl(160 15% 4%) 0%, transparent 100%)" }} />
          {/* Subtle teal glow overlay */}
          <div className="absolute inset-0" style={{ background: "radial-gradient(ellipse at 70% 60%, rgba(45,212,160,0.08) 0%, transparent 65%)" }} />
        </motion.div>

        {/* Background decorations */}
        <div className="absolute inset-0 overflow-hidden pointer-events-none">
          <div className="absolute top-1/4 left-1/4 w-96 h-96 rounded-full blur-3xl glow-pulse" style={{ background: "rgba(45, 212, 160, 0.06)" }} />
        </div>

        <div className="max-w-7xl mx-auto relative px-6">
          <div className="flex flex-col lg:flex-row items-center gap-12 lg:gap-8">

            {/* Left: Text Content */}
            <div className="flex-1 lg:max-w-[50%] pt-36 pb-24">
              <motion.div
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.5, delay: 0.1 }}
              >
                <div className="inline-flex items-center gap-2 px-4 py-2 rounded-full border border-teal-500/30 bg-teal-500/10 text-sm text-teal-300 mb-8">
                  <span className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse inline-block" />
                  Server Running v2.0.0
                  <span className="px-2 py-0.5 rounded text-xs bg-teal-500/20 text-teal-300 font-mono ml-1">OpenEnv</span>
                </div>
              </motion.div>

              <motion.h1
                initial={{ opacity: 0, y: 30 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.7, delay: 0.2 }}
                className="text-5xl md:text-6xl xl:text-7xl font-black tracking-tight mb-6 leading-none"
              >
                <span className="text-white">ClinAssist</span>
                <br />
                <span className="gradient-text">OpenEnv</span>
              </motion.h1>

              <motion.p
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.6, delay: 0.35 }}
                className="text-lg md:text-xl text-white/50 mb-6 leading-relaxed font-light"
              >
                An AI agent training environment simulating clinical EHR decision-support workflows — evaluate models the way clinicians think.
              </motion.p>

              {/* Task pills */}
              <motion.div
                initial={{ opacity: 0, y: 16 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.5, delay: 0.45 }}
                className="flex flex-wrap gap-2 mb-10"
              >
                {["🧪 Lab Suggestion", "🚨 Critical Flagging", "📋 Clinical Notes"].map((t) => (
                  <span key={t} className="px-3 py-1.5 rounded-full text-xs font-medium border border-teal-500/25 bg-teal-500/10 text-teal-300 font-mono">{t}</span>
                ))}
              </motion.div>

              <motion.div
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.6, delay: 0.55 }}
                className="flex flex-col sm:flex-row gap-4"
              >
                <a
                  href="/interactive"
                  className="group relative px-7 py-3.5 rounded-xl bg-gradient-to-r from-teal-600 to-teal-700 text-white font-semibold shadow-lg shadow-teal-500/30 hover:from-teal-500 hover:to-teal-600 hover:shadow-teal-500/50 transition-all duration-300 flex items-center gap-2"
                >
                  <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 10V3L4 14h7v7l9-11h-7z" />
                  </svg>
                  Open Interactive UI
                </a>
                <a
                  href="#api"
                  className="group px-7 py-3.5 rounded-xl border border-white/10 text-white/80 font-semibold hover:border-cyan-500/40 hover:text-white hover:bg-cyan-500/10 transition-all duration-300 flex items-center gap-2"
                >
                  <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                  </svg>
                  API Docs
                </a>
              </motion.div>

              {/* Mini stat row */}
              <motion.div
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                transition={{ duration: 0.6, delay: 0.75 }}
                className="mt-12 flex items-center gap-8 text-sm"
              >
                {[
                  { value: "3", label: "Tasks" },
                  { value: "20+", label: "Patients" },
                  { value: "6", label: "Endpoints" },
                  { value: "100%", label: "Deterministic" },
                ].map((s) => (
                  <div key={s.label} className="flex flex-col">
                    <span className="text-xl font-black text-teal-400">{s.value}</span>
                    <span className="text-white/35 text-xs font-medium">{s.label}</span>
                  </div>
                ))}
              </motion.div>
            </div>

            {/* Right: spacer so text stays left on desktop */}
            <div className="flex-1 hidden lg:block" />
          </div>
        </div>

        {/* Bottom divider */}
        <div className="absolute bottom-0 left-0 right-0 h-px bg-gradient-to-r from-transparent via-teal-500/30 to-transparent" />
      </section>

      {/* Stats row (mobile fallback for the hidden mini-stats) */}
      <section className="py-10 px-6 lg:hidden border-b border-white/5">
        <div className="max-w-7xl mx-auto grid grid-cols-4 gap-4">
          {[
            { value: 3, suffix: "", label: "Clinical Tasks" },
            { value: 20, suffix: "+", label: "Synthetic Patients" },
            { value: 6, suffix: "", label: "API Endpoints" },
            { value: 100, suffix: "%", label: "Deterministic" },
          ].map((stat, i) => (
            <div key={i} className="glass-card rounded-2xl p-5 text-center">
              <div className="text-2xl font-black text-teal-400 mb-1">
                <AnimatedCounter target={stat.value} />{stat.suffix}
              </div>
              <div className="text-xs text-white/40">{stat.label}</div>
            </div>
          ))}
        </div>
      </section>

      {/* Why This Matters */}
      <section className="py-24 px-6 border-t border-white/5">
        <div className="max-w-6xl mx-auto">
          <SectionHeader
            tag="The Problem"
            title="Why This Matters"
            subtitle="Clinical AI lacks grounded, measurable evaluation. ClinAssist provides a standardized, reproducible benchmark for training and evaluating decision-support agents."
          />

          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            {WHY_MATTERS.map((item, i) => (
              <motion.div
                key={i}
                initial={{ opacity: 0, y: 30 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true, margin: "-40px" }}
                transition={{ duration: 0.5, delay: i * 0.1 }}
                className={`relative rounded-2xl p-6 bg-gradient-to-br border ${item.color} group hover:scale-[1.02] transition-all duration-300 cursor-default`}
              >
                <div className="text-3xl mb-4">{item.icon}</div>
                <div className="text-2xl font-black text-white mb-2">{item.stat}</div>
                <div className="text-sm text-white/50 leading-relaxed">{item.label}</div>
              </motion.div>
            ))}
          </div>
        </div>
      </section>

      {/* Tasks */}
      <section className="py-24 px-6 border-t border-white/5" id="tasks">
        <div className="max-w-6xl mx-auto">
          <SectionHeader
            tag="Benchmark Tasks"
            title="Three Clinical Scenarios"
            subtitle="Each task maps directly to real workflows physicians face in EHR systems like Epic and Cerner."
          />

          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 mb-16">
            {TASKS.map((task, i) => (
              <motion.div
                key={task.id}
                initial={{ opacity: 0, y: 40 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true, margin: "-40px" }}
                transition={{ duration: 0.6, delay: i * 0.12 }}
                className={`group relative rounded-2xl p-6 bg-gradient-to-br border ${task.color} ${task.borderColor} hover:shadow-2xl ${task.glowColor} hover:scale-[1.01] transition-all duration-400`}
              >
                <div className="flex items-start justify-between mb-4">
                  <div className="text-4xl">{task.icon}</div>
                  <div className={`text-xs px-2.5 py-1 rounded-full border font-semibold ${task.difficultyColor}`}>
                    {task.difficulty}
                  </div>
                </div>

                <div className="mb-1 text-xs font-mono text-white/30">Task {task.id}</div>
                <h3 className="text-xl font-bold text-white mb-3">{task.name}</h3>
                <p className="text-white/50 text-sm leading-relaxed mb-5">{task.description}</p>

                <div className="space-y-2 text-xs font-mono">
                  <div className="flex items-center justify-between text-white/30">
                    <span>Grader</span>
                    <span className="text-white/50">{task.grader}</span>
                  </div>
                  <div className="flex items-center justify-between text-white/30">
                    <span>Range</span>
                    <span className="text-white/50">{task.range}</span>
                  </div>
                </div>

                <div className="mt-4 pt-4 border-t border-white/5">
                  <div className="text-xs font-mono text-white/25 mb-1">Scoring</div>
                  <code className="text-xs text-teal-300/80 leading-relaxed break-all">{task.formula}</code>
                </div>
              </motion.div>
            ))}
          </div>

          {/* Observation & Action Space */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <motion.div
              initial={{ opacity: 0, x: -30 }}
              whileInView={{ opacity: 1, x: 0 }}
              viewport={{ once: true }}
              transition={{ duration: 0.6 }}
            >
              <div className="mb-3 flex items-center gap-2">
                <div className="w-2 h-2 rounded-full bg-cyan-400" />
                <span className="text-sm font-semibold text-white">Observation Space</span>
              </div>
              <CodeBlock code={OBSERVATION_JSON} lang="JSON" />
            </motion.div>
            <motion.div
              initial={{ opacity: 0, x: 30 }}
              whileInView={{ opacity: 1, x: 0 }}
              viewport={{ once: true }}
              transition={{ duration: 0.6 }}
            >
              <div className="mb-3 flex items-center gap-2">
                <div className="w-2 h-2 rounded-full bg-teal-400" />
                <span className="text-sm font-semibold text-white">Action Space</span>
              </div>
              <CodeBlock code={ACTION_JSON} lang="JSON" />
            </motion.div>
          </div>
        </div>
      </section>

      {/* Reward Function */}
      <section className="py-20 px-6 border-t border-white/5">
        <div className="max-w-5xl mx-auto">
          <SectionHeader
            tag="Reward Design"
            title="Dense, Partial, Safe"
            subtitle="Signal at every step. Partial credit for partial progress. Penalties for harm."
          />

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            {[
              {
                icon: "⚡",
                title: "Dense Rewards",
                desc: "Signal at every step, not just episode end — enabling faster policy convergence.",
                color: "from-teal-600/20 to-teal-900/5 border-teal-500/20",
              },
              {
                icon: "🎯",
                title: "Partial Credit",
                desc: "Getting 3/5 tests correct scores ~0.6, not 0. Encouraging incremental improvement.",
                color: "from-cyan-600/20 to-cyan-900/5 border-cyan-500/20",
              },
              {
                icon: "🛡",
                title: "Safety Penalties",
                desc: "Over-testing, missing critical values, and unsafe notes all reduce the final score.",
                color: "from-rose-600/20 to-rose-900/5 border-rose-500/20",
              },
            ].map((item, i) => (
              <motion.div
                key={i}
                initial={{ opacity: 0, y: 20 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true }}
                transition={{ duration: 0.5, delay: i * 0.1 }}
                className={`rounded-2xl p-6 bg-gradient-to-br border ${item.color} hover:scale-[1.02] transition-all duration-300 cursor-default`}
              >
                <div className="text-3xl mb-4">{item.icon}</div>
                <h3 className="font-semibold text-white mb-2">{item.title}</h3>
                <p className="text-sm text-white/50 leading-relaxed">{item.desc}</p>
              </motion.div>
            ))}
          </div>
        </div>
      </section>

      {/* Baseline Scores */}
      <section className="py-24 px-6 border-t border-white/5" id="scores">
        <div className="max-w-5xl mx-auto">
          <SectionHeader
            tag="Baseline Benchmarks"
            title="GPT-4o-mini Results"
            subtitle="5 episodes per task, seed=42. Dense scores across all three tasks."
          />

          <div className="space-y-4">
            {BASELINE_SCORES.map((row, i) => (
              <motion.div
                key={i}
                initial={{ opacity: 0, x: -20 }}
                whileInView={{ opacity: 1, x: 0 }}
                viewport={{ once: true }}
                transition={{ duration: 0.5, delay: i * 0.1 }}
                className={`glass-card rounded-2xl p-5 border ${i === 3 ? "border-teal-500/30 glow-border" : "border-white/5"}`}
              >
                <div className="flex flex-col md:flex-row md:items-center gap-4">
                  <div className="md:w-56 font-medium text-white/80 text-sm">
                    {i === 3 ? (
                      <span className="text-white font-bold text-base">Overall Average</span>
                    ) : (
                      `Task ${i + 1} — ${row.task}`
                    )}
                  </div>

                  <div className="flex-1">
                    <div className="flex items-center gap-3 mb-1.5">
                      <div className="flex-1 h-2.5 rounded-full bg-white/5 overflow-hidden">
                        <motion.div
                          initial={{ width: 0 }}
                          whileInView={{ width: `${row.mean * 100}%` }}
                          viewport={{ once: true }}
                          transition={{ duration: 1, delay: 0.2 + i * 0.1, ease: "easeOut" }}
                          className={`h-full rounded-full bg-gradient-to-r ${row.color}`}
                        />
                      </div>
                      <span className={`text-lg font-black ${i === 3 ? "text-white" : "text-white/90"} w-12 text-right`}>
                        {row.mean.toFixed(2)}
                      </span>
                    </div>

                    {row.min !== null && (
                      <div className="flex gap-4 text-xs text-white/30 font-mono">
                        <span>Min: {row.min.toFixed(2)}</span>
                        <span>Max: {row.max!.toFixed(2)}</span>
                      </div>
                    )}
                  </div>
                </div>
              </motion.div>
            ))}
          </div>
        </div>
      </section>

      {/* API Section */}
      <section className="py-24 px-6 border-t border-white/5" id="api">
        <div className="max-w-5xl mx-auto">
          <SectionHeader
            tag="REST API"
            title="Six Endpoints, Zero Friction"
            subtitle="Simple, predictable HTTP API. Reset, step, inspect — everything you need for agent integration."
          />

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-10">
            {API_ENDPOINTS.map((ep, i) => (
              <motion.div
                key={i}
                initial={{ opacity: 0, y: 20 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true }}
                transition={{ duration: 0.4, delay: i * 0.07 }}
                className="glass-card rounded-xl p-4 border border-white/5 flex items-center gap-4 hover:border-white/10 hover:bg-white/3 transition-all duration-200 group"
              >
                <span className={`text-xs font-mono font-bold px-2.5 py-1.5 rounded-lg ${ep.color} shrink-0`}>
                  {ep.method}
                </span>
                <code className="text-sm text-white/80 font-mono flex-1">{ep.path}</code>
                <span className="text-xs text-white/35 group-hover:text-white/50 transition-colors hidden sm:block">{ep.desc}</span>
              </motion.div>
            ))}
          </div>

          <motion.div
            initial={{ opacity: 0, y: 20 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true }}
            transition={{ duration: 0.5 }}
          >
            <div className="mb-3 flex items-center gap-2">
              <div className="w-2 h-2 rounded-full bg-emerald-400" />
              <span className="text-sm font-semibold text-white">Example Usage</span>
            </div>
            <CodeBlock code={PYTHON_CODE} lang="Python" />
          </motion.div>
        </div>
      </section>

      {/* Setup */}
      <section className="py-24 px-6 border-t border-white/5" id="setup">
        <div className="max-w-5xl mx-auto">
          <SectionHeader
            tag="Quick Start"
            title="Up in Minutes"
            subtitle="Run locally, Docker, or deploy directly to Hugging Face Spaces."
          />

          <div className="grid grid-cols-1 md:grid-cols-2 gap-6 mb-10">
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true }}
              transition={{ duration: 0.5 }}
            >
              <div className="mb-3 flex items-center gap-2">
                <span className="text-lg">💻</span>
                <span className="text-sm font-semibold text-white">Local Setup</span>
              </div>
              <CodeBlock code={BASH_SETUP} lang="bash" />
            </motion.div>
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true }}
              transition={{ duration: 0.5, delay: 0.1 }}
            >
              <div className="mb-3 flex items-center gap-2">
                <span className="text-lg">🐳</span>
                <span className="text-sm font-semibold text-white">Docker</span>
              </div>
              <CodeBlock code={DOCKER_CODE} lang="bash" />

              <div className="mt-6">
                <div className="mb-3 flex items-center gap-2">
                  <span className="text-lg">🔑</span>
                  <span className="text-sm font-semibold text-white">Environment Variables</span>
                </div>
                <div className="glass-card rounded-xl border border-white/5 overflow-hidden">
                  {[
                    { key: "OPENAI_API_KEY", desc: "Your OpenAI/LLM API key" },
                    { key: "API_BASE_URL", desc: "API endpoint URL" },
                    { key: "MODEL_NAME", desc: "Model to use (default: gpt-4o-mini)" },
                    { key: "HF_TOKEN", desc: "Hugging Face token" },
                  ].map((env, i) => (
                    <div key={i} className={`flex items-center px-4 py-3 gap-4 ${i > 0 ? "border-t border-white/5" : ""}`}>
                      <code className="text-xs font-mono text-teal-300 shrink-0">{env.key}</code>
                      <span className="text-xs text-white/40">{env.desc}</span>
                    </div>
                  ))}
                </div>
              </div>
            </motion.div>
          </div>

          {/* Project Structure */}
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true }}
            transition={{ duration: 0.5 }}
            className="glass-card rounded-2xl border border-white/5 p-6"
          >
            <div className="mb-4 flex items-center gap-2">
              <span className="text-lg">📁</span>
              <span className="font-semibold text-white">Project Structure</span>
            </div>
            <div className="space-y-1.5 font-mono text-sm">
              {[
                { indent: 0, name: "clinassist-openenv/", type: "dir" },
                { indent: 1, name: "environment.py", type: "file", desc: "Core env: ClinAssistEnv, graders, typed models" },
                { indent: 1, name: "app.py", type: "file", desc: "FastAPI server: /reset, /step, /state" },
                { indent: 1, name: "inference.py", type: "file", desc: "Baseline inference script" },
                { indent: 1, name: "openenv.yaml", type: "file", desc: "OpenEnv metadata" },
                { indent: 1, name: "requirements.txt", type: "file", desc: "" },
                { indent: 1, name: "Dockerfile", type: "file", desc: "" },
                { indent: 1, name: "data/", type: "dir" },
                { indent: 2, name: "patients.json", type: "file", desc: "20 synthetic patient cases" },
                { indent: 1, name: "frontend/", type: "dir" },
                { indent: 2, name: "index.html", type: "file", desc: "Interactive UI" },
              ].map((item, i) => (
                <div key={i} className="flex items-center gap-2" style={{ paddingLeft: `${item.indent * 20}px` }}>
                  {item.indent > 0 && <span className="text-white/15">{"├─"}</span>}
                  <span className={item.type === "dir" ? "text-cyan-400" : "text-white/60"}>
                    {item.name}
                  </span>
                  {item.desc && (
                    <span className="text-white/25 text-xs hidden md:inline"># {item.desc}</span>
                  )}
                </div>
              ))}
            </div>
          </motion.div>
        </div>
      </section>

      {/* CTA */}
      <section className="py-24 px-6 border-t border-white/5">
        <div className="max-w-3xl mx-auto text-center">
          <motion.div
            initial={{ opacity: 0, y: 30 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true }}
            transition={{ duration: 0.7 }}
          >
            <div className="relative inline-block mb-8">
              <div className="absolute inset-0 bg-gradient-to-r from-teal-600 to-cyan-600 rounded-3xl blur-2xl opacity-30 scale-110" />
              <div className="relative glass-card rounded-3xl border border-teal-500/20 px-12 py-12">
                <h2 className="text-3xl md:text-4xl font-black text-white mb-4">
                  Ready to train your agent?
                </h2>
                <p className="text-white/50 mb-8 leading-relaxed">
                  Clone the repo, spin up the environment, and start benchmarking your clinical AI agent in minutes.
                </p>
                <div className="flex flex-col sm:flex-row items-center justify-center gap-4">
                  <a
                    href="https://github.com"
                    target="_blank"
                    rel="noopener noreferrer"
                    className="px-8 py-3.5 rounded-xl bg-gradient-to-r from-teal-600 to-cyan-600 text-white font-semibold shadow-lg shadow-teal-500/30 hover:from-teal-500 hover:to-cyan-500 hover:shadow-teal-500/50 transition-all duration-300 flex items-center gap-2"
                  >
                    <svg className="w-5 h-5" fill="currentColor" viewBox="0 0 24 24">
                      <path d="M12 0C5.374 0 0 5.373 0 12c0 5.302 3.438 9.8 8.207 11.387.599.111.793-.261.793-.577v-2.234c-3.338.726-4.033-1.416-4.033-1.416-.546-1.387-1.333-1.756-1.333-1.756-1.089-.745.083-.729.083-.729 1.205.084 1.839 1.237 1.839 1.237 1.07 1.834 2.807 1.304 3.492.997.107-.775.418-1.305.762-1.604-2.665-.305-5.467-1.334-5.467-5.931 0-1.311.469-2.381 1.236-3.221-.124-.303-.535-1.524.117-3.176 0 0 1.008-.322 3.301 1.23A11.509 11.509 0 0 1 12 5.803c1.02.005 2.047.138 3.006.404 2.291-1.552 3.297-1.23 3.297-1.23.653 1.653.242 2.874.118 3.176.77.84 1.235 1.911 1.235 3.221 0 4.609-2.807 5.624-5.479 5.921.43.372.823 1.102.823 2.222v3.293c0 .319.192.694.801.576C20.566 21.797 24 17.3 24 12c0-6.627-5.373-12-12-12z"/>
                    </svg>
                    View on GitHub
                  </a>
                  <a
                    href="https://huggingface.co"
                    target="_blank"
                    rel="noopener noreferrer"
                    className="px-8 py-3.5 rounded-xl border border-white/10 text-white/80 font-semibold hover:border-white/20 hover:text-white hover:bg-white/5 transition-all duration-300"
                  >
                    Deploy to HF Spaces
                  </a>
                </div>
              </div>
            </div>
          </motion.div>
        </div>
      </section>

      {/* Footer */}
      <footer className="border-t border-white/5 py-10 px-6">
        <div className="max-w-5xl mx-auto flex flex-col md:flex-row items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <div className="w-7 h-7 rounded-lg bg-gradient-to-br from-teal-500 to-cyan-500 flex items-center justify-center text-white font-bold text-xs">
              CA
            </div>
            <span className="font-semibold text-white/70 text-sm">ClinAssist OpenEnv</span>
          </div>
          <div className="flex items-center gap-6 text-sm text-white/30">
            <span>MIT License</span>
            <span>OpenEnv-compliant</span>
            <span>v2.0.0</span>
            <a href="https://huggingface.co" className="hover:text-white/60 transition-colors">HF Space ready</a>
          </div>
        </div>
      </footer>
    </div>
  );
}
