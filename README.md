# AI Detective Team — Agentic Dispute Resolution System

An end-to-end, runnable prototype of the multi-agent dispute-resolution system described in
the project doc. It demonstrates the full pipeline: Intake → Document Intelligence → Rules
Reasoning (RAG) → Risk Scoring → Decision → Compliance Check → Communication → Human-in-loop
routing.

## Quick Start

```bash
pip install -r requirements.txt

# Option A: Run with a real Claude model (recommended)
export ANTHROPIC_API_KEY="sk-ant-..."
python main.py

# Option B: Run with NO API key — falls back to deterministic mock reasoning
# so you can see the full pipeline & architecture work end-to-end immediately.
python main.py
```

## Project Structure

```
visa-dispute-ai/
├── main.py                    # Entry point — runs a sample case through the full pipeline
├── config.py                  # Settings, thresholds, mock-mode toggle
├── models.py                  # Data models: Case, Evidence, Fact, RuleMatch, Decision...
├── llm_client.py               # Wraps Claude API calls; falls back to mock responses
├── vector_store.py             # Mini RAG store — Visa Core Rules + past case rulings
├── feature_store.py            # Mock feature store — cardholder/merchant risk stats
├── orchestrator.py             # State-machine that sequences the 7 agents
├── agents/
│   ├── intake_agent.py         # Classifies dispute type
│   ├── document_agent.py       # Extracts facts from evidence (OCR + LLM)
│   ├── rules_agent.py          # RAG-grounded rule retrieval + reasoning
│   ├── risk_agent.py           # Calls feature store + mock fraud model
│   ├── decision_agent.py       # Synthesizes final recommendation + confidence
│   ├── compliance_agent.py     # Verifies citations, builds audit trail
│   └── communication_agent.py  # Drafts the resolution letter
├── data/
│   ├── visa_core_rules.json    # Sample rulebook entries (RAG source)
│   └── sample_cases.json       # Sample dispute cases to run through the pipeline
└── tests/
    └── test_pipeline.py        # Basic pipeline smoke tests
```

## How Real Deployment Would Differ

| This Prototype | Production at Visa |
|---|---|
| JSON files as data stores | PostgreSQL (cases), pgvector/OpenSearch (rules), Redis/Feast (feature store) |
| In-process function calls between agents | LangGraph / Kafka event-driven microservices on Kubernetes |
| Single Claude API call per agent | Claude via Bedrock/VPC, with PCI-DSS-scoped redaction before every call |
| Console output | Analyst review dashboard (React) + VROL API write-back |
| No auth | OAuth2/mTLS between internal services |

## Notes on the Mock Mode

If `ANTHROPIC_API_KEY` isn't set, `llm_client.py` uses deterministic rule-based logic instead
of a real model call, so the *pipeline architecture* is fully visible and testable without
needing credentials. Every place a real LLM call would happen is clearly marked.
