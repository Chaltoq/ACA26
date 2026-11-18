import argparse
import json
import os
import urllib.request
import urllib.error
from datetime import date
from pathlib import Path

BASE = Path(__file__).resolve().parent
DATA = BASE / "data"
RESULTS = BASE / "results"
OUTPUT = RESULTS / "extractions.json"

TYPES = {
    "request", "commitment",
    "prediction", "completed_action"
}


def check_date(value):
    if value is None:
        return True
    try:
        date.fromisoformat(value)
        return True
    except (ValueError, TypeError):
        return False


def extract_email(email, match):
    prompt = f"""
Analyze this SYNTHETIC project correspondence.

Email ID: {email['email_id']}
Email date: {email['date']}
Subject: {email['subject']}
Body: {email['body']}

Identify each meaningful statement about project actions.

Classify each statement as:
- request: someone asks another party to do something
- commitment: someone promises to do something
- prediction: someone expects something to happen
- completed_action: someone reports work already done

Return JSON with a "statements" array.
Each statement must contain:
- type
- action: concise description
- proposed_owner: responsible party or null
- due_date: YYYY-MM-DD or null
- evidence_quote: exact continuous quotation from email body

Separate different statements when necessary.
Convert relative dates using the email date.
Do not invent information.
Return JSON only.
"""

    payload = {
        "model": os.environ["PARLEY_MODEL"],
        "messages": [
            {
                "role": "system",
                "content": "You extract project management facts into JSON."
            },
            {"role": "user", "content": prompt}
        ],
        "response_format": {"type": "json_object"},
        "max_completion_tokens": 4000,
        "reasoning_effort": "minimal"
    }

    request = urllib.request.Request(
        os.environ["PARLEY_BASE_URL"].rstrip("/")
        + "/chat/completions",
        data=json.dumps(payload).encode(),
        headers={
            "Authorization": "Bearer " + os.environ["PARLEY_API_KEY"],
            "Content-Type": "application/json"
        },
        method="POST"
    )

    with urllib.request.urlopen(request, timeout=120) as response:
        result = json.load(response)

    choice = result["choices"][0]
    content = choice["message"].get("content")

    if not content:
        raise ValueError(
            f"Empty response: {choice.get('finish_reason')}"
        )

    parsed = json.loads(content)
    statements = parsed.get("statements")

    if not isinstance(statements, list):
        raise ValueError("Missing statements array")

    for statement in statements:
        if not isinstance(statement, dict):
            raise ValueError("Invalid statement")

        quote = statement.get("evidence_quote", "")
        normalized_quote = " ".join(
            str(quote).split()
        )
        normalized_body = " ".join(
            email["body"].split()
        )

        statement["evidence_verified"] = (
            bool(normalized_quote)
            and normalized_quote in normalized_body
        )
        statement["schema_valid"] = (
            statement.get("type") in TYPES
            and isinstance(statement.get("action"), str)
            and check_date(statement.get("due_date"))
        )
        statement["needs_review"] = (
            not statement["evidence_verified"]
            or not statement["schema_valid"]
            or match["status"] == "review"
        )

    return {
        "email_id": email["email_id"],
        "match_status": match["status"],
        "suggested_activity_id": match["suggested_activity_id"],
        "assigned_activity_id": (
            match["suggested_activity_id"]
            if match["status"] == "matched"
            else None
        ),
        "model": result.get("model"),
        "finish_reason": choice.get("finish_reason"),
        "usage": result.get("usage"),
        "raw_response": content,
        "statements": statements,
        "error": None
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=None)
    args = parser.parse_args()

    emails = json.loads((DATA / "emails.json").read_text())
    matches = {
        item["email_id"]: item
        for item in json.loads(
            (RESULTS / "matches.json").read_text()
        )
    }

    RESULTS.mkdir(exist_ok=True)

    if OUTPUT.exists():
        saved = json.loads(OUTPUT.read_text())
    else:
        saved = {
            "model_requested": os.environ["PARLEY_MODEL"],
            "results": {}
        }

    if saved["model_requested"] != os.environ["PARLEY_MODEL"]:
        raise ValueError("Model changed; use a separate output file")

    selected = emails[:args.limit] if args.limit else emails

    for email in selected:
        eid = email["email_id"]

        if eid in saved["results"] and not saved["results"][eid].get("error"):
            print(f"{eid}: already processed")
            continue

        print(f"{eid}: extracting...", flush=True)

        try:
            record = extract_email(email, matches[eid])
            saved["results"][eid] = record

            verified = sum(
                s["evidence_verified"]
                for s in record["statements"]
            )
            print(
                f"  {len(record['statements'])} statements, "
                f"{verified} evidence quotes verified"
            )

        except Exception as exc:
            saved["results"][eid] = {
                "email_id": eid,
                "error": f"{type(exc).__name__}: {exc}"
            }
            print(f"  ERROR: {exc}")

        # Save after every email so progress is not lost.
        OUTPUT.write_text(json.dumps(saved, indent=2))

    successful = sum(
        not record.get("error")
        for record in saved["results"].values()
    )
    print(f"\nSuccessfully extracted: {successful}/{len(emails)}")
    print(f"Saved: {OUTPUT}")


if __name__ == "__main__":
    main()