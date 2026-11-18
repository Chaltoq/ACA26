import csv
import json
from collections import Counter
from pathlib import Path

BASE = Path(__file__).resolve().parent
DATA = BASE / "data"
RESULTS = BASE / "results"


def read_csv(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def main():
    matches = json.loads(
        (RESULTS / "matches.json").read_text()
    )

    gold_matches = {
        r["email_id"]: r["expected_activity_id"]
        for r in read_csv(DATA / "gold_matches.csv")
    }

    extractions = json.loads(
        (RESULTS / "extractions.json").read_text()
    )["results"]

    gold_statements = read_csv(
        DATA / "gold_statements.csv"
    )

    print("\n=== ACTIVITY PULSE: MIDPOINT EVALUATION ===")

    # 1. Correspondence matching
    correct = 0
    wrong = 0
    review = 0

    for m in matches:
        expected = gold_matches[m["email_id"]]

        if m["status"] == "review":
            review += 1
        elif m["suggested_activity_id"] == expected:
            correct += 1
        else:
            wrong += 1

    print("\n1. ACTIVITY MATCHING")
    print("Correct automatic matches:", correct)
    print("Incorrect automatic matches:", wrong)
    print("Human review required:", review)

    # 2. AI extraction
    print("\n2. STATEMENT EXTRACTION")

    type_correct = 0
    date_correct = 0
    pair_correct = 0

    for gold in gold_statements:
        eid = gold["email_id"]
        record = extractions.get(eid, {})
        statements = record.get("statements", [])

        expected_type = gold["expected_primary_type"]
        expected_date = gold["expected_due_date"] or None

        types_found = any(
            s.get("type") == expected_type
            for s in statements
        )

        dates_found = any(
            s.get("due_date") == expected_date
            for s in statements
        )

        paired = any(
            s.get("type") == expected_type
            and s.get("due_date") == expected_date
            for s in statements
        )

        type_correct += types_found
        date_correct += dates_found
        pair_correct += paired

        label = "PASS" if paired else "CHECK"

        print(
            f"{eid}: {label} | "
            f"expected {expected_type}, {expected_date}"
        )

    n = len(gold_statements)

    print(f"\nStatement type found: {type_correct}/{n}")
    print(f"Expected date found: {date_correct}/{n}")
    print(f"Type + date paired: {pair_correct}/{n}")

    # 3. Evidence validation
    statements = [
        s
        for r in extractions.values()
        if not r.get("error")
        for s in r["statements"]
    ]

    verified = sum(
        bool(s.get("evidence_verified"))
        for s in statements
    )

    print("\n3. EVIDENCE VALIDATION")
    print(f"Verified quotations: {verified}/{len(statements)}")

    # 4. Review queue analysis
    status = json.loads(
        (RESULTS / "activity_status.json").read_text()
    )

    reasons = Counter(
        item["reason"]
        for item in status["review_queue"]
    )

    print("\n4. HUMAN REVIEW QUEUE")

    for reason, count in reasons.items():
        print(f"{reason}: {count}")

    print("\nTotal review items:",
          len(status["review_queue"]))

    # Save reproducible evaluation results
    evaluation = {
        "activity_matching": {
            "correct": correct,
            "wrong": wrong,
            "review": review
        },
        "statement_evaluation": {
            "sample_size": n,
            "type_found": type_correct,
            "date_found": date_correct,
            "type_and_date_paired": pair_correct
        },
        "evidence": {
            "verified": verified,
            "total": len(statements)
        },
        "review_reasons": dict(reasons)
    }

    (RESULTS / "evaluation.json").write_text(
        json.dumps(evaluation, indent=2)
    )

    print("\nSaved: results/evaluation.json")


if __name__ == "__main__":
    main()