import os
import json
import urllib.request
import urllib.error
from pathlib import Path

# Load our first synthetic email
emails = json.loads(Path("data/emails.json").read_text())
email = emails[0]

# Prepare the AI extraction request
prompt = f"""
Extract structured procurement information from this email.

Email date: {email['date']}
Subject: {email['subject']}
Body: {email['body']}

Return a JSON object with these fields:
- activity_id
- requested_action
- due_date (YYYY-MM-DD or null)
- evidence_quote (an exact quotation from the email body)

Do not invent information.
"""

payload = {
    "model": os.environ["PARLEY_MODEL"],
    "messages": [
        {
            "role": "system",
            "content": "You extract procurement information. Return valid JSON only."
        },
        {"role": "user", "content": prompt}
    ],
    "response_format": {"type": "json_object"},
    "max_completion_tokens": 2000
}

request = urllib.request.Request(
    os.environ["PARLEY_BASE_URL"].rstrip("/") + "/chat/completions",
    data=json.dumps(payload).encode("utf-8"),
    headers={
        "Authorization": f"Bearer {os.environ['PARLEY_API_KEY']}",
        "Content-Type": "application/json"
    },
    method="POST"
)

try:
    with urllib.request.urlopen(request, timeout=90) as response:
        result = json.load(response)


    content = result["choices"][0]["message"]["content"]

    print("Model:", result.get("model"))
    print("Finish reason:", result["choices"][0].get("finish_reason"))
    print("Token usage:", result.get("usage"))
    print("Raw model response:", repr(content))

    if not content:
        raise ValueError("Model returned empty content")

    extracted = json.loads(content)


    print("\n=== ACTIVITY PULSE: FIRST AI EXTRACTION ===")
    print(json.dumps(extracted, indent=2))

    quote = extracted.get("evidence_quote", "")
    print("\nEvidence verified:", bool(quote) and quote in email["body"])
    print("Model:", result.get("model", "unknown"))

except urllib.error.HTTPError as error:
    print("API error:", error.code)
    print(error.read().decode("utf-8")[:1500])

except Exception as error:
    print("Error:", type(error).__name__, str(error))
