import csv
import json
from pathlib import Path

from matching import match_email
from baseline import match_email_baseline

BASE = Path(__file__).resolve().parent
DATA = BASE / "data"
RESULTS = BASE / "results"


def read_csv(filename):
    with (DATA / filename).open(newline="") as f:
        return list(csv.DictReader(f))


def evaluate(matcher, emails, activities, gold):
    counts = {
        "total": len(emails),
        "correct_matches": 0,
        "incorrect_matches": 0,
        "appropriate_reviews": 0,
        "missed_matches": 0,
        "review_required": 0
    }

    details = []

    for email in emails:
        eid = email["email_id"]
        expected = gold[eid]
        result = matcher(email, activities)

        expected_id = expected["expected_activity_id"]
        expected_status = expected.get("expected_status", "matched")

        predicted = result["suggested_activity_id"]
        status = result["status"]

        if status == "review":
            counts["review_required"] += 1

            if expected_status == "review":
                outcome = "appropriate_reviews"
            else:
                outcome = "missed_matches"

        elif (
            expected_status == "matched"
            and predicted == expected_id
        ):
            outcome = "correct_matches"

        else:
            outcome = "incorrect_matches"

        counts[outcome] += 1

        details.append({
            "email_id": eid,
            "scenario": expected.get("scenario", "development"),
            "expected_activity_id": expected_id,
            "expected_status": expected_status,
            "predicted_activity_id": predicted,
            "predicted_status": status,
            "outcome": outcome
        })

    correct_decisions = (
        counts["correct_matches"]
        + counts["appropriate_reviews"]
    )

    counts["decision_accuracy_percent"] = round(
        100 * correct_decisions / len(emails), 1
    )

    return {"summary": counts, "details": details}


def compare_dataset(email_file, gold_file, activities):
    emails = json.loads((DATA / email_file).read_text())

    gold = {
        row["email_id"]: row
        for row in read_csv(gold_file)
    }

    return {
        "baseline": evaluate(
            match_email_baseline, emails, activities, gold
        ),
        "activity_pulse": evaluate(
            match_email, emails, activities, gold
        )
    }


def main():
    activities = read_csv("procurement.csv")

    comparison = {
        "development": compare_dataset(
            "emails.json",
            "gold_matches.csv",
            activities
        ),
        "held_out": compare_dataset(
            "test_emails.json",
            "test_gold_matches.csv",
            activities
        )
    }

    for dataset, methods in comparison.items():
        print(f"\n=== {dataset.upper()} DATASET ===")

        for method, result in methods.items():
            print(f"\n{method.upper()}")

            for metric, value in result["summary"].items():
                print(f"  {metric}: {value}")

        if dataset == "held_out":
            print("\nINDIVIDUAL TEST RESULTS")

            baseline = methods["baseline"]["details"]
            pulse = methods["activity_pulse"]["details"]

            for b, p in zip(baseline, pulse):
                print(
                    f"{p['email_id']} | "
                    f"{p['scenario']} | "
                    f"Baseline: {b['outcome']} | "
                    f"Pulse: {p['outcome']}"
                )

    RESULTS.mkdir(exist_ok=True)

    output = RESULTS / "comparison.json"
    output.write_text(json.dumps(comparison, indent=2))

    print(f"\nSaved: {output}")


if __name__ == "__main__":
    main()
