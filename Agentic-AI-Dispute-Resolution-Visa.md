# AI Detective Team for Credit Card Disputes
### An Agentic AI System for Automating Visa Chargeback & Dispute Resolution
*A complete beginner-friendly, end-to-end explanation*

---

## Table of Contents
1. [The Problem in Plain English](#1-the-problem-in-plain-english)
2. [What "Agentic AI," "AI Agents," and "Gen AI" Actually Mean](#2-what-agentic-ai-ai-agents-and-gen-ai-actually-mean)
3. [The Solution — In One Sentence](#3-the-solution--in-one-sentence)
4. [Architecture Diagram](#4-architecture-diagram)
5. [Component-by-Component Breakdown](#5-component-by-component-breakdown)
6. [End-to-End Walkthrough (One Case, Start to Finish)](#6-end-to-end-walkthrough-one-case-start-to-finish)
7. [Technology Stack — What & Why](#7-technology-stack--what--why)
8. [Security & Compliance](#8-security--compliance)
9. [How Success Is Measured](#9-how-success-is-measured)
10. [Risks & How They're Handled](#10-risks--how-theyre-handled)
11. [Glossary](#11-glossary-plain-english-definitions)

---

## 1. The Problem in Plain English

You buy something online with your credit card. It never arrives. You call your bank and say "I want a refund — I never received this."

Your bank sends this complaint through Visa's network to the seller's bank, which must prove the item was delivered — or refund you. This process is called a **dispute** (or **chargeback**).

**Today, this is mostly done by humans:**
- An analyst reads the complaint
- Reads the seller's evidence (receipts, shipping labels, emails, chat logs)
- Looks up which of hundreds of official rules applies
- Decides who is right
- Writes a decision letter

This is slow (days), expensive (human hours per case), and inconsistent (different analysts may interpret the same rule differently).

**Our project builds an AI system that does most of this automatically — while keeping a human in charge of anything risky or unclear.**

---

## 2. What "Agentic AI," "AI Agents," and "Gen AI" Actually Mean

| Term | Plain English Meaning |
|---|---|
| **Gen AI (Generative AI)** | AI that can *read, write, and reason* about language — like ChatGPT or Claude. It doesn't just calculate numbers; it understands and produces human-like text. |
| **AI Agent** | A Gen AI model given a **specific job**, some **tools** (like a search function or a database lookup), and the ability to **make decisions** within that job — not just answer one question. |
| **Agentic AI** | Multiple AI Agents working **together as a team**, each with a different role, coordinated by a "manager" agent — similar to how a real office team of specialists solves a problem together. |

**Analogy:** A single chatbot is like one very smart intern you ask one question at a time. An agentic AI system is like a small department — a receptionist, a paralegal, a risk analyst, a judge, and an auditor — all working on the same case, passing it to each other in the right order.

---

## 3. The Solution — In One Sentence

> Build a team of specialized AI agents that read dispute evidence, look up the correct Visa rule, decide who's right, draft the explanation, double-check itself for accuracy, and hand off anything uncertain to a human — cutting resolution time from days to minutes for straightforward cases.

---

## 4. Architecture Diagram

```mermaid
flowchart TB
    subgraph INGEST["1️⃣ INGESTION LAYER"]
        A[Dispute Filed in VROL<br/>Visa Resolve Online]
        B[Case Management System]
        C[Evidence Upload<br/>PDFs, Emails, Screenshots]
        A --> B --> C
    end

    subgraph KNOW["2️⃣ KNOWLEDGE LAYER"]
        D[(Vector Database<br/>Visa Core Rules + Past Cases)]
        E[(Case Database<br/>Current Case State)]
        F[(Feature Store<br/>Transaction History)]
    end

    subgraph ORCH["3️⃣ ORCHESTRATION LAYER"]
        G{{Orchestrator Agent<br/>'The Manager'}}
    end

    subgraph AGENTS["4️⃣ SPECIALIST AI AGENTS"]
        H[Intake & Classification Agent<br/>'The Receptionist']
        I[Document Intelligence Agent<br/>'The Paperwork Reader']
        J[Rules Reasoning Agent<br/>'The Rulebook Expert']
        K[Fraud/Risk Agent<br/>'The Fraud Checker']
        L[Decision Agent<br/>'The Judge']
        M[Communication Agent<br/>'The Letter Writer']
        N[Compliance/Audit Agent<br/>'The Auditor']
    end

    subgraph HITL["5️⃣ HUMAN-IN-THE-LOOP"]
        O{Confidence High<br/>& Low Value?}
        P[Human Analyst Dashboard<br/>Reviews & Approves/Overrides]
    end

    subgraph ACTION["6️⃣ ACTION LAYER"]
        Q[Write Decision Back to VROL]
        R[Send Notification Letters]
        S[Trigger Refund / Settlement]
    end

    subgraph OBS["7️⃣ OBSERVABILITY LAYER"]
        T[Audit Logs / Tracing]
        U[Feedback Loop → Model Improvement]
    end

    C --> G
    G --> H --> I --> J --> K --> L
    D -.RAG Retrieval.-> J
    F -.Risk Signal.-> K
    E <-.-> G

    L --> O
    O -->|Yes: Auto-Resolve| N
    O -->|No: Needs Review| P
    P --> N
    N --> M --> Q --> R --> S
    N --> T
    P -.override feedback.-> U --> D

    style G fill:#4A90D9,color:#fff
    style L fill:#E8A33D,color:#fff
    style N fill:#D9534F,color:#fff
    style P fill:#5CB85C,color:#fff
```

**How to read this diagram:** Data flows top to bottom, left to right. The **Orchestrator (blue)** is the manager coordinating every specialist agent. The **Decision Agent (orange)** produces a recommendation. The **Compliance Agent (red)** always checks the work before it goes out. The **Human Analyst (green)** only gets involved when the AI isn't confident or the case is high-value — everything else is automated.

---

## 5. Component-by-Component Breakdown

### 5.1 Ingestion Layer
**What it is:** The "front door" of the system — where a new dispute case and its evidence enters.

**Why it's needed:** Cases originate in Visa's existing systems (VROL). We don't rebuild that — we listen for new cases and pull in the data.

**How it works:** An event (like "new case #12345 created") triggers our system to fetch the case details, transaction data, and any uploaded evidence files (PDFs, images, emails) via API.

---

### 5.2 Knowledge Layer
**What it is:** The "library" the AI agents consult to make informed decisions.

**Components:**
- **Vector Database** — stores Visa's rulebook (VCR — Visa Claims Resolution) and past case decisions, converted into a searchable format the AI can query by *meaning*, not just keywords.
- **Case Database** — tracks the current state of every case (new, in-review, resolved).
- **Feature Store** — historical transaction data used for risk scoring.

**Why a vector database specifically?** Traditional keyword search would miss it if a rule says "delivery confirmation" but the evidence says "proof of shipment received" — different words, same meaning. Vector search finds things by *meaning*, which is essential for legal/rule text.

---

### 5.3 Orchestration Layer — "The Manager" (Orchestrator Agent)
**What it is:** A coordinating agent that doesn't do the actual work itself — it decides *which specialist agent goes next*, passes information between them, and tracks overall case progress.

**Why it's needed:** Without a manager, agents wouldn't know the right order to work in, or what to do if a step fails (e.g., missing evidence).

**How it works:** Built as a **state machine** — a flowchart of "if this happens, do that next." For example: *if the Document Agent flags missing evidence → pause and request more evidence, instead of moving to the Rules Agent.*

---

### 5.4 Specialist Agents

#### a) Intake & Classification Agent — "The Receptionist"
Reads the raw case and figures out: What type of dispute is this? (Item not received / Fraud / Duplicate charge / Not as described, etc.) This determines which rules and evidence requirements apply later.

#### b) Document Intelligence Agent — "The Paperwork Reader"
**What it does:** Reads uploaded evidence (often not neat text — scanned receipts, screenshots, email threads) and pulls out structured facts: delivery date, amount, refund status, address match, etc.

**How:** OCR (Optical Character Recognition) turns images into text; then a Gen AI model reads that text and extracts the specific facts needed, the way a person would skim a document for key details.

#### c) Rules Reasoning Agent — "The Rulebook Expert"
**What it does:** Given the facts extracted above, finds the exact Visa rule that applies and checks if the evidence satisfies it.

**How:** Uses **RAG (Retrieval-Augmented Generation)** — it searches the Vector Database for the most relevant rule pages, then asks the LLM: *"Given these facts and this rule text, does the evidence meet the requirement?"* The LLM's answer is always grounded in the actual retrieved rule text — it can't just make up a rule.

#### d) Fraud/Risk Agent — "The Fraud Checker"
**What it does:** Adds a risk signal — does this look like a scam pattern or a genuine one-off issue? This agent doesn't build a new fraud model — it simply *calls* Visa's existing, already-proven fraud-scoring systems as a tool, the way you'd call a colleague for their opinion.

#### e) Decision Agent — "The Judge"
**What it does:** Combines the facts, the applicable rule, and the risk signal into a final recommendation: *who wins, why, and how confident the AI is.*

**Example output:** *"The seller's tracking shows delivery to a different address than the customer's. Per Rule 13.1, the seller has not met the burden of proof. Recommendation: refund the customer. Confidence: 92%."*

#### f) Communication Agent — "The Letter Writer"
**What it does:** Converts the technical decision into a clear, readable letter for the customer and the merchant.

#### g) Compliance/Audit Agent — "The Auditor"
**What it does:** The critical safety check. It verifies:
- Does the rule cited actually exist in the source document?
- Does the reasoning logically match the evidence?
- Is there a complete, timestamped trail of every step, for later review?

This exists because Gen AI models can occasionally "hallucinate" (state something false confidently). This agent catches that before a decision ever goes out.

---

### 5.5 Human-in-the-Loop Layer
**What it is:** A dashboard where human analysts review anything the AI isn't confident about, or that involves a lot of money.

**Why it's essential (not optional):** Because real money and regulatory compliance are involved, the system is designed to say *"I'm not sure, a human should check this"* rather than guess — the same way a smart new employee would escalate an unclear situation to their manager instead of improvising.

**How it works:** The analyst sees the case *plus* everything the AI already figured out (facts, rule, reasoning, confidence) — so they're double-checking, not starting from scratch.

---

### 5.6 Action Layer
Once a decision is finalized (by AI alone or AI + human), the system:
- Writes the decision back into VROL
- Sends the notification letters
- Triggers the refund/fund movement through Visa's existing settlement systems (we don't rebuild payment infrastructure — we plug into it)

---

### 5.7 Observability & Feedback Layer
**What it is:** Logging and monitoring for every single step every agent takes.

**Why it's needed:** In a regulated financial system, you must be able to explain *exactly* why any decision was made, months later if needed. It also captures every time a human overrides the AI's recommendation — that feedback is used later to improve the rules and prompts.

---

## 6. End-to-End Walkthrough (One Case, Start to Finish)

1. **Case created:** Customer disputes "item never received." Case enters VROL.
2. **Orchestrator** picks it up and starts the workflow.
3. **Receptionist Agent** classifies it as an "Item Not Received" dispute.
4. **Paperwork Reader Agent** scans the seller's shipping label and finds the delivery address doesn't match the customer's address.
5. **Rulebook Expert Agent** retrieves the exact VCR rule for this dispute type and confirms the seller must prove correct delivery — which they haven't.
6. **Fraud Checker Agent** checks: is this seller associated with a pattern of similar complaints? (No — clean record.)
7. **Judge Agent** recommends: refund the customer, 92% confidence.
8. **Decision point:** Case value is low ($45) and confidence is high → **auto-resolve path**.
9. **Auditor Agent** verifies the rule citation is accurate and logs the full reasoning trail.
10. **Letter Writer Agent** drafts the refund notice to both parties.
11. **Action Layer** updates VROL, sends notifications, and triggers the refund.
12. Total time: **minutes**, instead of days — with zero human involvement needed for this straightforward case.

*(If the case had been for $8,000 or the AI's confidence was only 55%, it would have routed to a human analyst instead of auto-resolving at step 8.)*

---

## 7. Technology Stack — What & Why

| Layer | Technology | Why This Was Chosen | How It's Used |
|---|---|---|---|
| **LLM / Reasoning** | Claude (Anthropic API) | Strong at reading long documents, following instructions precisely, and reasoning step-by-step — critical for rule interpretation | Powers every "thinking" agent: document reading, rule reasoning, decision-making, letter writing |
| **Agent Orchestration** | LangGraph | Purpose-built for defining multi-agent workflows as a state machine, with clear control over what happens next | Implements the Orchestrator Agent and the case-progress flow |
| **Knowledge Retrieval** | Vector Database (pgvector / OpenSearch) | Enables "search by meaning" instead of exact keyword match — essential for matching real-world facts to legal-style rule text | Stores embedded Visa Core Rules + historical case rulings; queried by the Rules Reasoning Agent (RAG) |
| **Document Reading** | OCR (e.g., Textract) + Multimodal LLM | OCR converts scanned images to text; the LLM then understands and extracts meaning from that text | Powers the Document Intelligence Agent |
| **Existing Fraud Models** | Visa's existing ML scoring APIs | No need to rebuild proven, regulator-approved fraud detection — just call it as a tool | Called by the Fraud/Risk Agent as an external tool |
| **Case & Transaction Data** | Relational Database (e.g., PostgreSQL) | Standard, reliable storage for structured case/transaction records | Case Database & Feature Store |
| **Event Handling** | Kafka | Efficiently handles high volumes of case-status-change events in real time | Triggers the Orchestrator when a new case arrives or a step completes |
| **Human Review UI** | React-based Dashboard | Familiar, responsive interface for analysts | Displays AI's full reasoning + evidence for review/approval |
| **Deployment** | Kubernetes (containerized microservices) | Each agent runs as its own scalable service — can scale busy agents independently | Hosts and scales each of the 7 agents separately |
| **Observability** | OpenTelemetry / LangSmith | Tracks every step every agent takes, for debugging and compliance audits | Captures full reasoning trail for the Audit Agent and human reviewers |
| **Security** | Tokenization, VPC-hosted models, PCI-DSS-scoped data handling | Payment card data (PANs) must never be exposed to external systems in raw form | Sensitive fields are tokenized/redacted before any LLM ever sees the data |

---

## 8. Security & Compliance

Because this system touches real financial transactions, a few things are non-negotiable:

- **No raw card numbers reach the LLM.** Sensitive fields are tokenized or redacted before any AI step.
- **Everything runs inside Visa's private network (VPC)** — not exposed to the public internet.
- **Every decision is auditable.** The Compliance Agent logs a full, timestamped reasoning trail for every case.
- **Humans review anything risky.** High-value or low-confidence cases never get auto-resolved.
- **Citations are verified, not trusted blindly.** The Auditor Agent checks that every rule the AI cites actually exists in the source text.

---

## 9. How Success Is Measured

| Metric | What It Tells You |
|---|---|
| % of cases auto-resolved (with low override rate) | How much manual work was actually eliminated |
| Average resolution time | Speed improvement vs. the old manual process |
| Human override rate | How accurate the AI's recommendations are |
| Cost per case | Direct cost savings |
| Compliance audit pass rate | Whether the system meets regulatory standards |

---

## 10. Risks & How They're Handled

| Risk | Plain English | Mitigation |
|---|---|---|
| **Hallucination** | AI states a rule or fact that isn't true | Every claim must be grounded in retrieved source text; a separate Auditor Agent double-checks citations |
| **Wrong decision on a big case** | AI is confidently wrong on a high-value dispute | High-value and low-confidence cases always go to a human before finalizing |
| **Data privacy leak** | Sensitive card data exposed | Tokenization/redaction before any AI processing; private hosting only |
| **Bias in decisions** | AI systematically favors one side (e.g., merchants over cardholders) | Regular fairness audits comparing AI decisions across different case categories |

---

## 11. Glossary (Plain English Definitions)

- **VROL (Visa Resolve Online):** Visa's existing system where disputes are filed and tracked.
- **VCR (Visa Claims Resolution):** Visa's official rulebook defining how disputes should be resolved.
- **RAG (Retrieval-Augmented Generation):** A technique where the AI first *searches* for relevant information, then *reasons* using only that retrieved information — reduces made-up answers.
- **OCR (Optical Character Recognition):** Technology that converts images of text (like a scanned receipt) into actual readable text.
- **Vector Database:** A special database that stores information in a way that lets you search by *meaning* rather than exact words.
- **Human-in-the-loop:** A design principle where AI does the first pass of work, but a human always has final say on anything risky or uncertain.
- **Orchestrator:** The "manager" component that decides which AI agent works next and tracks overall progress.

---

*This document is a conceptual project design. Actual implementation would require close collaboration with Visa's compliance, security, and existing engineering teams, along with a phased rollout (pilot → limited production → full scale) with human oversight at every stage.*
