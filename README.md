# EPC Vendor Pre-Qualification Guard (3-Layer Prompt-Injection Defense)

A **security-first AI vendor pre-qualification guard** for EPC procurement portals. Protects LLM-assisted vendor reviews with a **3-layer defense-in-depth architecture** and structured **JSONL audit tracing**.

## 3-Layer Security Architecture
1. **Layer 1 — Input Injection Scanner (`src/security.py`):** Deterministic regex scanner flags adversarial prompt-injection payloads and quarantines submissions before LLM execution.
2. **Layer 2 — Context Isolation (`src/security.py`):** Wraps untrusted vendor capability statements inside `<untrusted_vendor_document>` delimiters.
3. **Layer 3 — Deterministic Policy Gate (`src/security.py`):** Hard-enforces CR validity, GOSI compliance, ISO 9001/45001 certifications, and TRIR safety thresholds regardless of LLM output.

## Quick Start
```bash
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env   # Add your GROQ_API_KEY

# Run deterministic security & policy tests (zero LLM calls)
python -m pytest -v

# Run live vendor evaluation & write prequal_traces.jsonl
python -m src.agent
```
