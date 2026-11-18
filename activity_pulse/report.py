import argparse
import csv
import json
from collections import defaultdict
from datetime import date
from pathlib import Path

BASE = Path(__file__).resolve().parent
DATA = BASE / "data"
RESULTS = BASE / "results"


def load_csv(filename):
    with (DATA / filename).open(newline="") as file:
        return list(csv.DictReader(file))


def date_label(value, as_of):
    if not value:
        return "No date specified"

    due = date.fromisoformat(value)

    if due < as_of:
        return f"{value} — past target; verify completion"
    if due == as_of:
        return f"{value} — due today"
    return f"{value} — upcoming"


def appears_completed(statement):
    """Conservative check for reported completed actions."""
    quote = (statement.get("evidence_quote") or "").lower()
    action = (statement.get("action") or "").lower()

    # Expressions suggesting work is not completed.
    warning_terms = [
        "missed", "not met", "not yet",
        "still being", "being finalized",
        "are preparing", "are incorporating",
        "taking longer", "work underway"
    ]

    if any(term in quote or term in action
           for term in warning_terms):
        return False

    # Explicit evidence of something already done.
    completion_terms = [
        "have completed", "has completed",
        "have been finalized", "has been finalized",
        "have finalized", "has finalized",
        "have prepared", "has prepared",
        "have incorporated", "have separated",
        "was held", "were held",
        "have submitted", "has submitted",
        "please find attached",
        "finalized and approved"
    ]

    return any(term in quote for term in completion_terms)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--as-of", default="2026-11-17")
    args = parser.parse_args()

    as_of = date.fromisoformat(args.as_of)

    activities = load_csv("procurement.csv")
    emails = json.loads((DATA / "emails.json").read_text())

    matches = {
        r["email_id"]: r
        for r in json.loads(
            (RESULTS / "matches.json").read_text()
        )
    }

    extractions = json.loads(
        (RESULTS / "extractions.json").read_text()
    )["results"]

    grouped = defaultdict(list)
    review_queue = []

    for email in emails:
        eid = email["email_id"]
        match = matches[eid]
        extraction = extractions.get(eid)

        if not extraction or extraction.get("error"):
            review_queue.append({
                "email_id": eid,
                "reason": "Extraction unavailable"
            })
            continue

        if match["status"] != "matched":
            review_queue.append({
                "email_id": eid,
                "reason": "Ambiguous activity match",
                "suggestion": match["suggested_activity_id"]
            })
            continue

        valid_statements = []

        for statement in extraction["statements"]:
            if statement.get("needs_review"):
                review_queue.append({
                    "email_id": eid,
                    "reason": "Statement requires verification"
                })
                continue

            if (
                statement["type"] == "completed_action"
                and not appears_completed(statement)
            ):
                review_queue.append({
                    "email_id": eid,
                    "reason": "Completed-action classification needs review",
                    "action": statement.get("action")
                })
                continue


            valid_statements.append({
                "email_id": eid,
                "email_date": email["date"],
                "type": statement["type"],
                "action": statement["action"],
                "proposed_owner": statement.get(
                    "proposed_owner"
                ),
                "due_date": statement.get("due_date"),
                "evidence_quote": statement["evidence_quote"]
            })

        grouped[match["suggested_activity_id"]].append({
            "email_id": eid,
            "date": email["date"],
            "subject": email["subject"],
            "statements": valid_statements
        })

    reports = []

    for activity in activities:
        aid = activity["activity_id"]

        correspondence = sorted(
            grouped[aid],
            key=lambda x: (x["date"], x["email_id"])
        )

        statements = [
            statement
            for email in correspondence
            for statement in email["statements"]
        ]

        statements.sort(
            key=lambda x: (x["email_date"], x["email_id"]),
            reverse=True
        )

        actions = [
            s for s in statements
            if s["type"] in ("request", "commitment")
        ]

        forecasts = [
            s for s in statements
            if s["type"] == "prediction"
        ]

        completed = [
            s for s in statements
            if s["type"] == "completed_action"
        ]

        latest = correspondence[-1] if correspondence else None

        report = {
            "activity_id": aid,
            "description": activity["description"],
            "step_status": activity["step_status"],
            "as_of": str(as_of),
            "latest_correspondence": latest,
            "action_candidates": actions[:3],
            "latest_forecast": forecasts[0] if forecasts else None,
            "latest_completed_action": (
                completed[0] if completed else None
            ),
            "emails_processed": len(correspondence)
        }

        reports.append(report)

    output = {
        "as_of": str(as_of),
        "data_note": (
            "Public procurement plan snapshot; "
            "all correspondence is synthetic and does "
            "not describe actual project events."
        ),
        "activities": reports,
        "review_queue": review_queue
    }

    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "activity_status.json").write_text(
        json.dumps(output, indent=2)
    )

    print("\nACTIVITY PULSE — STATUS REPORT")
    print("As of:", as_of)
    print(
        "SYNTHETIC CORRESPONDENCE — "
        "NOT ACTUAL PROJECT EVENTS"
    )
    print("=" * 65)

    for report in reports:
        print("\n" + report["description"])
        print("-" * 65)
        print("Activity:", report["activity_id"])
        print("STEP baseline:", report["step_status"])
        print("Matched emails:", report["emails_processed"])

        latest = report["latest_correspondence"]
        if latest:
            print(
                "Latest email:",
                latest["date"],
                latest["email_id"],
                latest["subject"]
            )

        print("\nRecent action candidates:")

        if not report["action_candidates"]:
            print("  None identified")

        for action in report["action_candidates"]:
            print("  -", action["action"])
            print(
                "    Owner:",
                action["proposed_owner"] or "Unclear"
            )
            print(
                "    Target:",
                date_label(action["due_date"], as_of)
            )
            print("    Evidence:", action["email_id"])

        forecast = report["latest_forecast"]
        
        if forecast:
            print("\nLatest prediction:", forecast["action"])
            print(
                "  Forecast date:",
                date_label(forecast["due_date"], as_of)
            )
            print("  Evidence:", forecast["email_id"])

        completed = report["latest_completed_action"]
        if completed:
            print("\nLatest reported completed action:")
            print(" ", completed["action"])
            print("  Evidence:", completed["email_id"])

    print("\n" + "=" * 65)
    print("ACTIVITIES:", len(reports))
    print("REVIEW ITEMS:", len(review_queue))
    print("Output: results/activity_status.json")


if __name__ == "__main__":
    main()