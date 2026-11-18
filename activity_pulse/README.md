# Activity Pulse
### Evidence-Backed Status Monitoring for Development Projects

MIT Agentic Computing Apprenticeship — Midpoint Check-In  
November 2026

## 1. Project Overview

Activity Pulse is a proof-of-concept AI application designed to help development project teams monitor implementation activities by connecting formal project records with operational correspondence.

In World Bank-financed projects, procurement records and implementation updates are distributed across systems, emails, and documents. Project managers must manually reconstruct what has happened, what remains outstanding, who should act next, and where the supporting evidence can be found.

Activity Pulse explores whether an LLM-assisted workflow can automate part of this process while maintaining traceability and human oversight.

**Primary users:** Project team leaders, procurement specialists, and project implementation staff.

## 2. Midpoint Scope

The current prototype focuses on procurement activities and email correspondence.

Inputs:
- Five procurement activities adapted from a publicly disclosed World Bank procurement plan for the Tajikistan Digital Foundations Project (P506611).
- Twenty synthetic emails simulating implementation correspondence.

The email messages are entirely fictional and do not describe actual World Bank or government events.

The public procurement plan is available at:
https://documents.worldbank.org/en/publication/documents-reports/documentdetail/099100725031031114

Only publicly disclosed procurement information is used. The plan is a historical snapshot, not a live STEP export.

## 3. Implemented Architecture

The application consists of four principal components.

**Data ingestion:** Python loads procurement records from CSV and correspondence from JSON.

**Correspondence matching:** A rule-based engine associates emails with procurement activities using exact activity references and contextual keywords. Uncertain matches are flagged for human review.

**LLM-powered extraction:** GPT-5 accessed through MIT's Parley API extracts individual statements classified as requests, commitments, predictions, or completed actions. It also identifies proposed owners, dates, and supporting quotations.

**Evidence-backed reporting:** Python checks supporting quotations, combines valid statements by activity, identifies dates requiring attention, and generates readable terminal and JSON reports.

The pipeline is:

Procurement CSV + Emails JSON
        -> Activity Matching
        -> LLM Statement Extraction
        -> Evidence Validation
        -> Activity Status Reports + Human Review Queue

## 4. Preliminary Results

Dataset: 5 activities, 20 synthetic emails.

### Correspondence matching
- 19 correct automatic matches.
- 0 incorrect automatic matches.
- 1 email flagged for human review.
- 95% automatic matching coverage on this sample.

### LLM extraction
- All 20 emails processed successfully.
- 38 individual statements extracted.
- 38/38 supporting quotations verified against email text.

### Reference-label evaluation
Ten predefined email examples were used to evaluate statement type and date extraction.

- Expected statement type found: 10/10.
- Expected date found: 10/10.
- Matching type-and-date pair found: 10/10.

These are preliminary results from a small synthetic dataset, not generalizable accuracy estimates. The reference labels require further human validation, and the evaluation checks whether an expected statement exists rather than evaluating every extracted statement.

### Human review
- 7 completed-action classifications flagged for verification.
- 1 ambiguous activity match.
- 8 total review items.

Five automated tests passed successfully.

## 5. Technical Findings and Risks

The midpoint implementation establishes that:
- Python can connect to MIT Parley and invoke a working LLM.
- The model can produce machine-readable structured output.
- Individual emails can contain multiple actionable statements.
- Exact source quotations can be checked programmatically.
- Activity summaries can be generated from extracted correspondence.
- Saved model responses allow reproducible reporting without live API access.

Several limitations remain:

**Matching generalizability:** The matching baseline uses project-specific terminology and has only been tested on a small synthetic dataset.

**Classification reliability:** Some ongoing activities and missed deadlines were initially classified as completed actions. A conservative rule-based safeguard now sends questionable classifications for human review.

**Owner identification:** Proposed owners are sometimes vague or unresolved, including expressions such as "we."

**Commitment reconciliation:** The prototype does not yet reliably determine whether a later action closes, changes, or supersedes an earlier request. Past deadlines are flagged for verification, not automatically declared overdue.

**Historical baseline:** The published STEP procurement snapshot should not be treated as a current operational status.

**Evaluation limits:** Evidence verification establishes quotation traceability but does not guarantee correct interpretation.

## 6. How to Run

Requirements:
- Python 3.11+ recommended.
- No third-party packages required for offline reporting and tests.

From the activity_pulse folder:

    python matching.py
    python report.py --as-of 2026-11-17
    python evaluate.py
    python -m unittest -v test_pipeline

The report is also saved to:

    results/activity_status.json

Saved extraction results are available in:

    results/extractions.json

A live LLM extraction run requires a valid MIT Parley API key and these environment variables:

    PARLEY_API_KEY
    PARLEY_BASE_URL
    PARLEY_MODEL

The API key must never be committed to the repository.

## 7. Remaining Work Before Final Submission

Priority 1 — Improve reliability:
- Refine statement classification and owner identification.
- Implement linking between requests, commitments, revised deadlines, and completed actions.
- Expand the independently reviewed evaluation dataset.

Priority 2 — Expand input and review workflows:
- Add document intake and document-version tracking.
- Introduce an explicit human-review and approval mechanism.
- Improve matching using semantic or LLM-based methods where justified.

Priority 3 — Build a usable interface:
- Implement a lightweight activity dashboard.
- Add activity filters and links to supporting evidence.
- Clearly distinguish source facts, AI interpretations, and unresolved uncertainties.

Priority 4 — Validate:
- Test on a more realistic and diverse dataset.
- Measure matching and extraction quality separately.
- Document errors, reviewer interventions, and remaining risks.

The dashboard and broader document workflows have intentionally been deferred so the midpoint can demonstrate substantive progress on the core technical challenge: evidence-backed correspondence extraction and activity linking.

## 8. Midpoint Conclusion

Activity Pulse has moved beyond its exploratory design stage.

The current repository contains an executable end-to-end prototype with real LLM integration, repeatable tests, documented evaluation results, and identifiable technical limitations.

The remaining work focuses on improving extraction reliability, linking related actions over time, adding human oversight, and developing a user-facing dashboard.

The prototype is not production-ready and should not be used to make operational decisions without human verification.
