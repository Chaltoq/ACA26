import csv
import json
from pathlib import Path

from matching import match_email
from extract import extract_email

BASE = Path(__file__).resolve().parent
DATA = BASE / "data"
RESULTS = BASE / "results"


def main():
    with (DATA / "procurement.csv").open(newline="") as f:
        activities = list(csv.DictReader(f))

    emails = json.loads(
        (DATA / "test_emails.json").read_text()
    )

    output = {"results": {}, "summary": {}}

    total_tokens = 0
    usage_reported = 0
    total_statements = 0
    verified_quotes = 0
    successful = 0
    attempted = 0

    for email in emails:
        eid = email["email_id"]
        match = match_email(email, activities)

        if match["status"] != "matched":
            print(f"\n{eid}: skipped — human review required")
            continue

        attempted += 1
        print(f"\n{eid}: extracting...", flush=True)

        try:
            result = extract_email(email, match)
            output["results"][eid] = result
            successful += 1

            usage = result.get("usage") or {}

            if usage.get("total_tokens") is not None:
                total_tokens += usage["total_tokens"]
                usage_reported += 1

            for s in result["statements"]:
                total_statements += 1
                verified_quotes += bool(
                    s.get("evidence_verified")
                )

                print("  Type:", s.get("type"))
                print("  Action:", s.get("action"))
                print("  Date:", s.get("due_date"))
                print("  Owner:", s.get("proposed_owner"))
                print("  Evidence:", s.get("evidence_quote"))
                print("  Verified:", s.get("evidence_verified"))
                print("  Review:", s.get("needs_review"))
                print()

        except Exception as exc:
            output["results"][eid] = {
                "error": str(exc)
            }
            print("ERROR:", exc)

        (RESULTS / "test_extractions.json").write_text(
            json.dumps(output, indent=2)
        )

    output["summary"] = {
        "attempted": attempted,
        "successful": successful,
        "statements": total_statements,
        "verified_quotes": verified_quotes,
        "total_tokens": total_tokens,
        "usage_reported_for": usage_reported
    }

    (RESULTS / "test_extractions.json").write_text(
        json.dumps(output, indent=2)
    )

    print("\n=== HELD-OUT EXTRACTION SUMMARY ===")
    print(json.dumps(output["summary"], indent=2))
    print("\nSaved: results/test_extractions.json")


if __name__ == "__main__":
    main()
