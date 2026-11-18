import csv
import json
import re
from pathlib import Path

BASE = Path(__file__).resolve().parent
DATA = BASE / "data"
RESULTS = BASE / "results"

# Project-specific vocabulary used for matching.
# No email IDs or gold labels are used here.
KEYWORDS = {
    "TDFP/CS/CQS-07": {
        "data center": 6,
        "ict equipment tor": 5,
        "ict equipment": 2,
        "installation supervision": 3,
    },
    "PIC-CS-QCBS-01": {
        "digital transformation strategy": 7,
        "strategy": 3,
        "inception workshop": 4,
        "strategy work plan": 5,
    },
    "TDFP/CS/CQS-09": {
        "banking id": 8,
        "banking identity": 6,
        "financial institutions": 3,
    },
    "PIC-EOP-NC-RFQ-01": {
        "website": 7,
        "institutional website": 6,
        "website rfq": 5,
    },
    "TJ-PIC-EOP-RFQ-03": {
        "pic staff equipment": 7,
        "staff equipment": 5,
        "staff laptops": 5,
        "laptops": 3,
        "printers": 3,
        "office equipment": 4,
        "equipment procurement": 1,
    },
}


def contains_phrase(text, phrase):
    pattern = r"(?<!\w)" + re.escape(phrase) + r"(?!\w)"
    return re.search(pattern, text, re.IGNORECASE) is not None


def match_email(email, activities):
    text = email["subject"] + " " + email["body"]
    candidates = []

    for activity in activities:
        activity_id = activity["activity_id"]
        score = 0
        clues = []

        # Exact procurement reference is strong evidence.
        if activity_id.lower() in text.lower():
            score += 100
            clues.append("Exact activity ID")

        # Otherwise, use distinctive terminology.
        for phrase, weight in KEYWORDS.get(activity_id, {}).items():
            if contains_phrase(text, phrase):
                score += weight
                clues.append(phrase)

        if score > 0:
            candidates.append({
                "activity_id": activity_id,
                "score": score,
                "clues": clues,
            })

    candidates.sort(key=lambda x: x["score"], reverse=True)

    if not candidates:
        return {
            "email_id": email["email_id"],
            "status": "review",
            "suggested_activity_id": None,
            "candidates": [],
        }

    best = candidates[0]
    second = candidates[1] if len(candidates) > 1 else None

    # Multiple strong candidates require human review,
    # unless the strongest has an exact activity reference.
    exact_reference = "Exact activity ID" in best["clues"]

    ambiguous = (
        not exact_reference
        and second is not None
        and second["score"] >= 6
        and second["score"] >= best["score"] * 0.5
    )

    status = "review" if best["score"] < 3 or ambiguous else "matched"

    return {
        "email_id": email["email_id"],
        "status": status,
        "suggested_activity_id": best["activity_id"],
        "candidates": candidates[:2],
    }


def main():
    with (DATA / "procurement.csv").open(newline="") as f:
        activities = list(csv.DictReader(f))

    emails = json.loads((DATA / "emails.json").read_text())

    # This is the independent evaluation answer key.
    with (DATA / "gold_matches.csv").open(newline="") as f:
        gold = {
            row["email_id"]: row["expected_activity_id"]
            for row in csv.DictReader(f)
        }

    results = [match_email(email, activities) for email in emails]

    correct = 0
    wrong = 0
    review = 0

    print("\nACTIVITY PULSE - CORRESPONDENCE MATCHING")
    print("-" * 70)

    for result in results:
        email_id = result["email_id"]
        predicted = result["suggested_activity_id"]
        expected = gold[email_id]

        if result["status"] == "review":
            review += 1
            outcome = "REVIEW"
        elif predicted == expected:
            correct += 1
            outcome = "CORRECT"
        else:
            wrong += 1
            outcome = "WRONG"

        print(f"{email_id}: {outcome:8} -> {predicted}")

    print("-" * 70)
    print(f"Correct automatic matches: {correct}")
    print(f"Incorrect automatic matches: {wrong}")
    print(f"Flagged for human review: {review}")
    print(f"Total emails: {len(results)}")

    RESULTS.mkdir(exist_ok=True)
    output = RESULTS / "matches.json"
    output.write_text(json.dumps(results, indent=2))
    print(f"\nResults saved to: {output}")


if __name__ == "__main__":
    main()