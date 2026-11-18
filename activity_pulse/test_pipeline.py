import csv
import json
import unittest
from pathlib import Path

from matching import match_email

BASE = Path(__file__).resolve().parent
DATA = BASE / "data"
RESULTS = BASE / "results"


def load_json(path):
    return json.loads(path.read_text())


def load_csv(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


class TestActivityPulse(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.activities = load_csv(DATA / "procurement.csv")
        cls.emails = load_json(DATA / "emails.json")
        cls.gold = {
            r["email_id"]: r["expected_activity_id"]
            for r in load_csv(DATA / "gold_matches.csv")
        }
        cls.extractions = load_json(
            RESULTS / "extractions.json"
        )["results"]
        cls.report = load_json(
            RESULTS / "activity_status.json"
        )

    def test_input_data(self):
        self.assertEqual(len(self.activities), 5)
        self.assertEqual(len(self.emails), 20)

        ids = [e["email_id"] for e in self.emails]
        self.assertEqual(len(ids), len(set(ids)))

    def test_matching_results(self):
        correct = 0
        incorrect = 0
        review = 0

        for email in self.emails:
            result = match_email(email, self.activities)

            if result["status"] == "review":
                review += 1
            elif (
                result["suggested_activity_id"]
                == self.gold[email["email_id"]]
            ):
                correct += 1
            else:
                incorrect += 1

        self.assertEqual(correct, 19)
        self.assertEqual(incorrect, 0)
        self.assertEqual(review, 1)

    def test_ambiguous_email_is_flagged(self):
        email = next(
            e for e in self.emails
            if e["email_id"] == "E020"
        )
        result = match_email(email, self.activities)

        self.assertEqual(result["status"], "review")
        self.assertEqual(
            result["suggested_activity_id"],
            "TJ-PIC-EOP-RFQ-03"
        )

    def test_extraction_evidence(self):
        self.assertEqual(len(self.extractions), 20)

        email_lookup = {
            e["email_id"]: e for e in self.emails
        }

        total = 0

        for eid, record in self.extractions.items():
            self.assertFalse(record.get("error"))

            body = " ".join(
                email_lookup[eid]["body"].split()
            )

            for statement in record["statements"]:
                total += 1

                quote = " ".join(
                    statement["evidence_quote"].split()
                )

                self.assertTrue(quote)
                self.assertIn(quote, body)
                self.assertTrue(
                    statement["evidence_verified"]
                )

        self.assertEqual(total, 38)

    def test_activity_report(self):
        self.assertEqual(
            self.report["as_of"], "2026-11-17"
        )
        self.assertEqual(
            len(self.report["activities"]), 5
        )

        processed = sum(
            a["emails_processed"]
            for a in self.report["activities"]
        )
        self.assertEqual(processed, 19)

        review_ids = {
            item["email_id"]
            for item in self.report["review_queue"]
        }
        self.assertIn("E020", review_ids)

        self.assertIn(
            "synthetic",
            self.report["data_note"].lower()
        )


if __name__ == "__main__":
    unittest.main()