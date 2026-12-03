import json
from pathlib import Path

import streamlit as st

BASE = Path(__file__).resolve().parent
RESULTS = BASE / "results"

st.set_page_config(
    page_title="Activity Pulse",
    page_icon="📊",
    layout="wide"
)


def load_json(filename):
    return json.loads((RESULTS / filename).read_text())


report = load_json("activity_status.json")
comparison = load_json("comparison.json")

activities = report["activities"]
review_queue = report["review_queue"]

# Original correspondence
emails = json.loads(
    (BASE / "data" / "emails.json").read_text()
)

emails_by_id = {
    email["email_id"]: email for email in emails
}


def show_source_email(email_id):
    email = emails_by_id.get(email_id)

    if not email:
        st.warning("Original correspondence not found.")
        return

    st.markdown("**" + email["subject"] + "**")
    st.write("From:", email["sender"])
    st.write("To:", email["recipient"])
    st.write("Date:", email["date"])
    st.divider()
    st.text(email["body"])
    st.caption(f"Source reference: {email_id}")

    if email.get("web_link"):
        st.link_button(
            "Open original email",
            email["web_link"]
        )


def show_statement(statement):
    if not statement:
        st.caption("No statement recorded.")
        return

    st.write(statement.get("action") or "Not specified")

    st.caption(
        f"Type: {statement.get('type') or 'Unknown'} | "
        f"Date: {statement.get('due_date') or 'Not specified'} | "
        f"Owner as extracted: "
        f"{statement.get('proposed_owner') or 'Unclear'}"
    )

    if statement.get("evidence_quote"):
        st.info(statement["evidence_quote"])

    st.caption(
        f"Source: {statement.get('email_id')} | "
        f"{statement.get('email_date')}"
    )

# Persistent human review decisions
from datetime import datetime, timezone
import hashlib

DECISIONS_FILE = RESULTS / "review_decisions.json"


def load_decisions():
    if DECISIONS_FILE.exists():
        return json.loads(DECISIONS_FILE.read_text())
    return []


def save_decision(decision):
    decisions = load_decisions()
    decisions.append(decision)

    temp_file = DECISIONS_FILE.with_suffix(".tmp")
    temp_file.write_text(
        json.dumps(decisions, indent=2)
    )
    temp_file.replace(DECISIONS_FILE)


def review_id(item, index):
    content = json.dumps(
        [report["as_of"], index, item],
        sort_keys=True
    )
    return hashlib.sha256(
        content.encode()
    ).hexdigest()[:16]


# HEADER

st.title("Activity Pulse")
st.subheader("Tajikistan Digital Foundations Project")

st.caption(f"Reporting snapshot: {report['as_of']}")
st.warning(report["data_note"])

c1, c2, c3, c4 = st.columns(4)

c1.metric("Activities", len(activities))
c2.metric(
    "Matched emails",
    sum(a["emails_processed"] for a in activities)
)
c3.metric(
    "Activities with forecasts",
    sum(bool(a.get("latest_forecast")) for a in activities)
)
c4.metric("Review items", len(review_queue))


overview, review, evaluation = st.tabs([
    "Activity overview",
    "Review queue",
    "Evaluation"
])


# TAB 1: ACTIVITY OVERVIEW

with overview:

    st.header("Project activity status")

    statuses = sorted({
        a["step_status"] for a in activities
    })

    selected_status = st.selectbox(
        "Filter by STEP status",
        ["All"] + statuses
    )

    filtered = [
        a for a in activities
        if selected_status == "All"
        or a["step_status"] == selected_status
    ]

    
    rows = []

    for a in filtered:
        latest = a.get("latest_correspondence") or {}
        statements = latest.get("statements", [])

        dated_actions = [
            s for s in statements
            if s.get("due_date")
            and s.get("type") in (
                "request", "commitment", "prediction"
            )
        ]

        signal = (
            dated_actions[0] if dated_actions
            else statements[0] if statements
            else {}
        )

        due = signal.get("due_date")
        kind = signal.get("type")

        if kind == "completed_action":
            indicator = "Completion reported"
        elif due and due < report["as_of"]:
            indicator = "Past target — verify"
        elif due and due == report["as_of"]:
            indicator = "Target today"
        elif kind == "prediction":
            indicator = "Forecast"
        elif kind == "commitment":
            indicator = "Commitment"
        elif kind == "request":
            indicator = "Request"
        else:
            indicator = "No clear action"

        rows.append({
            "Activity": a["description"],
            "STEP status": a["step_status"],
            "Latest update": latest.get("date") or "None",
            "Latest action": signal.get("action") or "None",
            "Target date": due or "—",
            "Indicator": indicator
        })

    st.dataframe(
        rows,
        hide_index=True,
        use_container_width=True
    )

    st.caption(
        "Indicators reflect the latest correspondence "
        "as of the reporting snapshot. Past targets "
        "do not establish that an action remains overdue."
    )

    st.divider()
    st.header("Activity details")

    options = {
        a["activity_id"]: a for a in filtered
    }

    if options:
        selected = st.selectbox(
            "Select an activity",
            list(options),
            format_func=lambda aid: (
                aid + " — " + options[aid]["description"]
            )
        )

        activity = options[selected]

        st.subheader(activity["description"])
        st.caption(f"STEP status: {activity['step_status']}")

        latest = activity.get("latest_correspondence") or {}

        st.markdown("#### Latest correspondence")

        st.write(latest.get("subject") or "None")
        st.caption(
            f"{latest.get('email_id', '—')} | "
            f"{latest.get('date', '—')}"
        )

        for statement in latest.get("statements", []):
            show_statement(statement)

        if latest.get("email_id"):
            with st.expander(
                "View original email — " + latest["email_id"]
            ):
                show_source_email(latest["email_id"])

        left, right = st.columns(2)

        with left:
            st.markdown("#### Latest forecast")
            show_statement(activity.get("latest_forecast"))

        with right:
            st.markdown("#### Latest completed action")
            show_statement(
                activity.get("latest_completed_action")
            )

        st.markdown("#### Candidate actions")

        st.caption(
            "These are extracted action candidates, "
            "not verified outstanding tasks."
        )

        for statement in activity.get("action_candidates", []):
            with st.expander(
                statement.get("action") or "Action"
            ):
                show_statement(statement)



# TAB 2: HUMAN REVIEW

with review:

    st.header("Human review queue")

    decisions = load_decisions()

    latest_decisions = {
        d["review_id"]: d for d in decisions
    }

    items = [
        (review_id(item, i), item)
        for i, item in enumerate(review_queue)
    ]

    resolved = sum(
        rid in latest_decisions
        and latest_decisions[rid]["decision"] != "Defer"
        for rid, item in items
    )

    c1, c2, c3 = st.columns(3)

    c1.metric("Total flagged", len(items))
    c2.metric("Awaiting review", len(items) - resolved)
    c3.metric("Reviewed", resolved)

    st.dataframe([
        {
            "Email": item["email_id"],
            "Reason": item["reason"],
            "Review status": (
                latest_decisions[rid]["decision"]
                if rid in latest_decisions
                else "Pending"
            )
        }
        for rid, item in items
    ], hide_index=True, use_container_width=True)

    st.divider()
    st.subheader("Review an item")

    options = dict(items)

    if options:

        selected_review = st.selectbox(
            "Select review item",
            list(options),
            format_func=lambda rid: (
                options[rid]["email_id"]
                + " — "
                + options[rid]["reason"]
            )
        )

        item = options[selected_review]

        st.write("**Reason:**", item["reason"])

        if item.get("action"):
            st.write("**Extracted action:**", item["action"])

        if item.get("suggestion"):
            st.write(
                "**Suggested activity:**",
                item["suggestion"]
            )

        with st.expander(
            "View original correspondence",
            expanded=True
        ):
            show_source_email(item["email_id"])

        previous = latest_decisions.get(selected_review)

        if previous:
            st.info(
                "Previous decision: "
                + previous["decision"]
            )
            st.write(
                "Previous notes:",
                previous.get("notes") or "None"
            )

        with st.form(
            "review_form_" + selected_review
        ):

            assigned_activity = None

            if item["reason"] == "Ambiguous activity match":

                activity_options = {
                    a["activity_id"]: a["description"]
                    for a in activities
                }

                assigned_activity = st.selectbox(
                    "Correct activity",
                    list(activity_options),
                    index=None,
                    format_func=lambda aid: (
                        activity_options[aid]
                    )
                )

                decision = st.radio(
                    "Review decision",
                    [
                        "Confirm activity assignment",
                        "Mark as unrelated",
                        "Defer"
                    ],
                    index=None
                )

            else:

                decision = st.radio(
                    "Review decision",
                    [
                        "Accept statement",
                        "Reject statement",
                        "Defer"
                    ],
                    index=None
                )

            notes = st.text_area(
                "Reviewer notes / correction"
            )

            submitted = st.form_submit_button(
                "Save review decision"
            )

            if submitted:

                if decision is None:
                    st.error("Select a review decision.")

                elif (
                    decision == "Confirm activity assignment"
                    and not assigned_activity
                ):
                    st.error("Select the correct activity.")

                else:
                    save_decision({
                        "review_id": selected_review,
                        "email_id": item["email_id"],
                        "original_review_item": item,
                        "decision": decision,
                        "assigned_activity_id": (
                            assigned_activity
                            if decision == "Confirm activity assignment"
                            else None
                        ),
                        "notes": notes,
                        "timestamp": datetime.now(
                            timezone.utc
                        ).isoformat()
                    })

                    st.rerun()

    st.divider()
    st.subheader("Review decision history")

    if decisions:
        st.dataframe([
            {
                "Email": d["email_id"],
                "Decision": d["decision"],
                "Assigned activity": d["assigned_activity_id"],
                "Notes": d["notes"],
                "Recorded at": d["timestamp"]
            }
            for d in reversed(decisions)
        ], hide_index=True, use_container_width=True)

    else:
        st.caption("No review decisions recorded yet.")

    st.caption(
        "Human decisions are saved separately from "
        "machine-generated results. They do not yet "
        "automatically regenerate the activity report."
    )


# TAB 3: EVALUATION

with evaluation:

    st.header("Matching performance")

    st.write(
        "Comparison of exact procurement-reference matching "
        "against Activity Pulse's weighted contextual matcher."
    )

    dataset = st.radio(
        "Evaluation dataset",
        ["held_out", "development"],
        format_func=lambda x: (
            "Held-out challenge set"
            if x == "held_out"
            else "Development dataset"
        ),
        horizontal=True
    )

    methods = comparison[dataset]

    left, right = st.columns(2)

    for column, method, label in [
        (left, "baseline", "Reference-only baseline"),
        (right, "activity_pulse", "Activity Pulse")
    ]:
        summary = methods[method]["summary"]

        correct = (
            summary["correct_matches"]
            + summary["appropriate_reviews"]
        )

        with column:
            st.metric(
                label,
                f"{summary['decision_accuracy_percent']}%"
            )
            st.caption(
                f"{correct}/{summary['total']} correct decisions"
            )

    metrics = [
        ("correct_matches", "Correct automatic matches"),
        ("incorrect_matches", "Incorrect automatic matches"),
        ("appropriate_reviews", "Appropriate reviews"),
        ("missed_matches", "Missed matches"),
        ("review_required", "Human review required")
    ]

    st.table([
        {
            "Metric": label,
            "Baseline": methods["baseline"]["summary"][key],
            "Activity Pulse": methods["activity_pulse"]["summary"][key]
        }
        for key, label in metrics
    ])

    st.markdown("#### Individual email results")

    st.dataframe([
        {
            "Email": pulse["email_id"],
            "Scenario": pulse["scenario"],
            "Baseline": baseline["outcome"],
            "Activity Pulse": pulse["outcome"]
        }
        for baseline, pulse in zip(
            methods["baseline"]["details"],
            methods["activity_pulse"]["details"]
        )
    ], hide_index=True, use_container_width=True)

    st.caption(
        "Small synthetic datasets. Results demonstrate "
        "prototype behavior, not production reliability. "
        "Matching itself does not use an LLM."
    )

with evaluation:

    st.divider()
    st.header("Held-out LLM extraction")

    if (RESULTS / "test_extractions.json").exists():

        extraction_test = load_json(
            "test_extractions.json"
        )

        summary = extraction_test["summary"]

        c1, c2, c3 = st.columns(3)

        c1.metric(
            "Successful extractions",
            f"{summary['successful']}/{summary['attempted']}"
        )

        c2.metric(
            "Verified quotations",
            f"{summary['verified_quotes']}/{summary['statements']}"
        )

        c3.metric(
            "Total API tokens",
            f"{summary['total_tokens']:,}"
        )

        st.caption(
            "Extraction tested on the four automatically "
            "matched emails out of eight held-out emails."
        )

        st.markdown("#### Extracted statements")

        for eid, record in extraction_test["results"].items():

            with st.expander(eid):

                if record.get("error"):
                    st.error(record["error"])
                else:
                    for statement in record["statements"]:
                        show_statement({
                            **statement,
                            "email_id": eid
                        })

        st.markdown("#### Conflicting deadline case")

        left, right = st.columns(2)

        with left:
            st.metric("E025 — Commitment", "Dec 4")
            st.write(
                "Consultant confirms the revised "
                "work plan submission date."
            )

        with right:
            st.metric("E026 — Disputed date", "Dec 9")
            st.write(
                "Project correspondence reports "
                "a different deadline."
            )

        st.warning(
            "Manual evaluation finding: the model "
            "extracted both competing dates but omitted "
            "the qualification that the correct deadline "
            "had not been confirmed. Neither extraction "
            "was automatically flagged for review."
        )

        st.caption(
            "Conflict detection is not yet automated. "
            "Verified quotations establish traceability, "
            "not complete semantic accuracy."
        )

st.divider()
st.caption(
    "Activity Pulse | Agentic Computing Apprenticeship "
    "| Research prototype"
)
