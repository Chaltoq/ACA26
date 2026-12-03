import re


def match_email_baseline(email, activities):
    """Match correspondence using exact procurement IDs only."""

    text = email["subject"] + " " + email["body"]
    candidates = []

    for activity in activities:
        activity_id = activity["activity_id"]
        pattern = r"(?<!\w)" + re.escape(activity_id) + r"(?!\w)"

        if re.search(pattern, text, re.IGNORECASE):
            candidates.append({
                "activity_id": activity_id,
                "score": 100,
                "clues": ["Exact activity ID"]
            })

    return {
        "email_id": email["email_id"],
        "status": "matched" if len(candidates) == 1 else "review",
        "suggested_activity_id": (
            candidates[0]["activity_id"]
            if len(candidates) == 1 else None
        ),
        "candidates": candidates
    }
