# Activity Pulse
### Evidence-Backed Status Monitoring for Development Projects

MIT Agentic Computing Apprenticeship — Final Project  
December 2026

## 1. Project Overview

Activity Pulse is a proof-of-concept AI-assisted application designed to help development project teams monitor implementation activities by connecting formal project records with operational correspondence.

In World Bank-financed projects, procurement records and implementation updates are distributed across systems, emails, and documents. Project managers must manually reconstruct what has happened, what remains outstanding, who should act next, and where the supporting evidence can be found.

Activity Pulse brings this information together in an interactive dashboard, using a hybrid approach that combines deterministic algorithms, large language models, evidence validation, and human oversight.

**Primary users:** Project team leaders, procurement specialists, and project implementation staff.

### Core capabilities

- Consolidated monitoring of procurement activities.
- Automatic correspondence matching.
- LLM-powered extraction of requests, commitments, predictions, and completed actions.
- Identification of proposed owners and target dates.
- Evidence-backed activity summaries.
- Access to complete original correspondence.
- Actionable human review queue.
- Persistent human review decisions and history.
- Comparative evaluation against a reference-only matching baseline.

## 2. Data and Scope

The prototype uses:

- Five procurement activities adapted from a publicly disclosed World Bank procurement plan for the Tajikistan Digital Foundations Project (P506611).
- Twenty synthetic emails used during development.
- Eight additional synthetic emails reserved for final evaluation.

The five activities cover:

1. Smart City Data Center TOR development.
2. National Digital Transformation Strategy.
3. Banking ID feasibility study.
4. Institutional website development.
5. Procurement of equipment for project implementation staff.

Public procurement plan:
https://documents.worldbank.org/en/publication/documents-reports/documentdetail/099100725031031114

All correspondence is fictional and does not describe actual World Bank or government events.

The procurement plan is a historical public snapshot, not a live STEP export. No confidential project correspondence is used.

## 3. System Architecture

Activity Pulse uses a hybrid architecture. Deterministic programming handles matching, validation, and aggregation, while an LLM handles semantic statement extraction.

```mermaid
flowchart TD
    A[Procurement CSV] --> C[Contextual matching]
    B[Correspondence JSON] --> C
    C --> D[LLM statement extraction]
    D --> E[Evidence and schema validation]
    E --> F[Activity status generation]
    F --> G[Streamlit dashboard]
    G --> H[Original correspondence viewer]
    G --> I[Human review interface]
    I --> J[Persistent decision log]
    A --> K[Reference-only baseline]
    B --> K
    K --> L[Comparative evaluation]
    C --> L
    L --> G
```

### Correspondence matching

A deterministic matching engine combines exact procurement references with weighted project-specific terminology.

Low-confidence or ambiguous assignments are routed to human review.

A separate reference-only baseline provides a comparison against conventional reference-number matching.

### LLM-powered extraction

GPT-5, accessed through MIT's Parley API, extracts structured statements classified as:

- Request
- Commitment
- Prediction
- Completed action

Each statement contains an action description, proposed owner, target date, and supporting quotation where available.

### Evidence validation and reporting

Python checks whether supporting quotations occur in the original email body and whether extracted statements satisfy basic schema requirements.

A conservative rule-based safeguard flags questionable completed-action classifications.

Validated statements are grouped by activity to generate status summaries, forecasts, candidate actions, and a human review queue.

### Interactive dashboard

The Streamlit dashboard provides three views:

**Activity overview:** Consolidated activity status, latest correspondence, target dates, activity details, evidence quotations, and original email contents.

**Review queue:** Users can confirm or correct proposed activity assignments, mark correspondence as unrelated, accept or reject flagged statements, defer decisions, and add reviewer notes.

**Evaluation:** Comparative matching results for development and held-out datasets, individual test outcomes, LLM extraction results, token consumption, and a documented conflicting-deadline case.

Human review decisions are stored separately from machine-generated results, preserving the original assessment and recording subsequent decisions with timestamps.

The application does not yet automatically regenerate activity reports following human corrections.

## 4. Evaluation

### 4.1 Development dataset

The original dataset contains 20 synthetic emails associated with five procurement activities.

| Matching metric | Reference-only baseline | Activity Pulse |
|---|---:|---:|
| Correct automatic matches | 5/20 | 19/20 |
| Incorrect automatic matches | 0/20 | 0/20 |
| Human review required | 15/20 | 1/20 |
| Correct decisions | 25% | 95% |

Activity Pulse reduced the number of emails requiring manual matching from 15 to 1 on the development dataset.

These results are not independent estimates of generalizable accuracy because the dataset informed system development.

### 4.2 Held-out challenge dataset

Eight additional synthetic emails were created after the initial matching engine was developed.

The matching algorithm was kept unchanged during final evaluation.

The challenge dataset includes:

- Explicit procurement references.
- Contextual references without activity IDs.
- Unfamiliar terminology.
- Ambiguous references to multiple activities.
- Commitments and conflicting deadlines.
- Unrelated administrative correspondence.
- Unrelated procurement correspondence.

| Matching metric | Reference-only baseline | Activity Pulse |
|---|---:|---:|
| Correct automatic matches | 1/8 | 4/8 |
| Incorrect automatic matches | 0/8 | 0/8 |
| Appropriate human reviews | 3/8 | 3/8 |
| Missed automatic matches | 4/8 | 1/8 |
| Total human review required | 7/8 | 4/8 |
| Correct decisions | 4/8 (50%) | 7/8 (87.5%) |

A correct decision is either a correct automatic assignment or an appropriate referral to human review.

On this challenge set, contextual matching reduced the number of emails requiring manual matching by 42.9% compared with reference-only matching.

No incorrect automatic assignments were observed on either dataset. This does not establish that the system will avoid such errors on real-world correspondence.

Neither matching method requires LLM API calls.

### 4.3 Development LLM extraction results

- Successfully processed emails: 20/20.
- Extracted statements: 38.
- Verified supporting quotations: 38/38.

Ten predefined reference examples were used to evaluate statement extraction:

| Metric | Result |
|---|---:|
| Expected statement type found | 10/10 |
| Expected date found | 10/10 |
| Expected type-and-date pair found | 10/10 |

This evaluation measures whether an expected statement exists in the extraction output. It does not measure the correctness or completeness of every extracted statement.

### 4.4 Held-out LLM extraction results

LLM extraction was performed on the four automatically matched emails from the eight-email challenge dataset.

| Metric | Result |
|---|---:|
| Successful API extractions | 4/4 |
| Statements extracted | 4 |
| Verified quotations | 4/4 |
| Total API tokens | 4,840 |
| Average tokens per processed email | 1,210 |

Three emails were assessed as correctly extracting the expected action, statement type, and applicable date.

One email received a partial pass because the extracted date was correct but the uncertainty surrounding it was insufficiently preserved.

Token consumption was measured, but monetary API cost was not established.

### 4.5 Failure cases and technical findings

**Unfamiliar terminology (E023)**

The institutional website was described as a public-facing online portal. Neither matching method identified the activity automatically.

This demonstrates the limitations of project-specific keyword matching and provides a rationale for future semantic matching.

**Conflicting deadlines (E025 and E026)**

One email committed to submitting a revised strategy work plan by December 4. A subsequent email reported December 9 as an alternative deadline while explicitly stating that the correct deadline had not been confirmed.

The LLM extracted both competing dates but omitted the qualification that the deadline remained unconfirmed. Neither statement was automatically flagged for review.

This demonstrates that evidence quotation verification establishes traceability but does not guarantee complete semantic interpretation.

Automated conflict detection and reconciliation remain future work.

### 4.6 Human review and testing

The original activity report generated eight review items:

- Seven completed-action classifications requiring verification.
- One ambiguous activity assignment.

The final dashboard supports persistent human decisions on these items, including activity assignment confirmation and deferred review.

Five existing automated pipeline tests passed during final development.

The human review interface was also manually tested.

### 4.7 Evaluation limitations

Both datasets are small and synthetic. The held-out challenge set was created with knowledge of the existing system and is not an independently collected or blind dataset.

The reference-number comparison measures the incremental value of contextual matching, not the incremental value of LLM extraction.

The results demonstrate prototype capabilities and limitations rather than production-level reliability.

## 5. Installation and Usage

### Requirements

- Python 3.11 or later.
- Developed and tested in GitHub Codespaces using Python 3.14.2.
- Streamlit for the dashboard.
- MIT Parley API access only for live LLM extraction.

From the repository root:

```bash
cd activity_pulse
python -m pip install -r requirements.txt
```

### Option A — Launch the dashboard without an API key

All necessary generated results are included in the repository.

```bash
python -m streamlit run dashboard.py
```

Open the local URL displayed in the terminal.

In GitHub Codespaces, use:

```bash
python -m streamlit run dashboard.py --server.address 0.0.0.0 --server.port 8501
```

Open forwarded port 8501 in the browser.

The dashboard does not make LLM API calls. Users can explore the saved activity reports, evaluation results, original synthetic correspondence, and human review workflow without Parley credentials.

Human review decisions are saved locally in:

```text
results/review_decisions.json
```

This file is excluded from version control.

### Option B — Reproduce matching, reporting, and evaluation offline

```bash
python matching.py
python report.py --as-of 2026-11-17
python evaluate.py
python compare.py
python -m unittest -v test_pipeline
```

The reporting and development evaluation scripts use the saved LLM extraction results.

The report date represents the original development snapshot. The additional held-out emails are evaluated separately and do not alter that snapshot.

### Option C — Run live LLM extraction

Configure the following environment variables:

```bash
export PARLEY_BASE_URL="https://parley.api.mit.edu/v1"
export PARLEY_MODEL="openai/gpt-5"

read -rsp "Enter Parley API key: " PARLEY_API_KEY
export PARLEY_API_KEY
echo
```

Test the connection:

```bash
python test_parley.py
```

Run the development extraction:

```bash
python extract.py
```

The development extraction script reuses existing successful extraction results. A fresh extraction run requires moving or backing up the existing extraction results first.

Run the held-out extraction experiment:

```bash
python heldout_extract.py
```

The held-out experiment makes API calls for automatically matched challenge emails and writes separate results.

API credentials must never be committed to the repository.

## 6. Repository Structure

```text
activity_pulse/
├── data/
│   ├── procurement.csv
│   ├── emails.json
│   ├── gold_matches.csv
│   ├── gold_statements.csv
│   ├── test_emails.json
│   └── test_gold_matches.csv
├── results/
│   ├── matches.json
│   ├── extractions.json
│   ├── activity_status.json
│   ├── evaluation.json
│   ├── comparison.json
│   └── test_extractions.json
├── baseline.py
├── matching.py
├── extract.py
├── report.py
├── evaluate.py
├── compare.py
├── heldout_extract.py
├── dashboard.py
├── test_parley.py
├── test_pipeline.py
├── requirements.txt
└── README.md
```

## 7. Limitations and Future Work

- Matching uses project-specific terminology and may not generalize to unfamiliar descriptions.
- Proposed action owners are sometimes vague or unresolved.
- Verified quotations do not guarantee correct or complete interpretation.
- The prototype does not reliably determine whether later correspondence closes, changes, or supersedes earlier requests.
- Conflicting deadlines require human verification.
- Past target dates are not automatically classified as unresolved overdue tasks.
- Human decisions are recorded persistently but do not yet regenerate activity reports.
- Human review storage is local and designed for a single-user prototype, not concurrent production use.
- The dashboard uses saved snapshots rather than live correspondence.
- Original synthetic emails can be viewed in the dashboard. Actual Outlook or Gmail integration is not implemented.
- Document intake, document-version tracking, and integration with additional project information systems remain future work.
- Authentication, role-based access, production security, and real-world validation would be required before operational deployment.

## 8. Conclusion

Activity Pulse demonstrates how deterministic processing, LLM-powered information extraction, evidence validation, and human oversight can be combined into a practical project-monitoring application.

The final prototype moves beyond automated email processing by providing a consolidated activity dashboard, source correspondence access, actionable human review, persistent decision history, and comparative evaluation.

The project demonstrates the potential of AI-assisted monitoring while making uncertainty, errors, and human verification visible.

Activity Pulse is a research proof of concept, not a production-ready operational system.

## 9. AI Assistance and Acknowledgments

ChatGPT was used as a development assistant for architecture
discussions, code generation, debugging, synthetic test-data
preparation, evaluation design, and documentation.

The implementation was executed, tested, and iteratively
reviewed by the project author.

GPT-5, accessed through MIT's Parley API, was used as the
application's statement extraction engine.