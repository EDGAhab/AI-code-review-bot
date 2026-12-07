import json
import os
from pathlib import Path

import httpx


PROMPT_PATH = Path(__file__).with_name("review_prompt.txt")


def review_diff(review_input: dict) -> dict:
    api_key = os.environ["GEMINI_API_KEY"]
    model = os.environ["GEMINI_MODEL"]

    prompt_template = PROMPT_PATH.read_text(
        encoding="utf-8"
    )

    input_json = json.dumps(
        review_input,
        ensure_ascii=False,
        indent=2,
    )

    prompt = prompt_template.replace(
        "{{REVIEW_INPUT_JSON}}",
        input_json,
    )

    url = (
        "https://generativelanguage.googleapis.com"
        f"/v1beta/models/{model}:generateContent"
    )

    request_data = {
        "contents": [
            {
                "role": "user",
                "parts": [{"text": prompt}],
            }
        ],
        "generationConfig": {
            "temperature": 0.1,
            "responseMimeType": "application/json",
        },
    }

    with httpx.Client(timeout=90) as client:
        response = client.post(
            url,
            headers={
                "x-goog-api-key": api_key,
                "Content-Type": "application/json",
            },
            json=request_data,
        )
        response.raise_for_status()
        data = response.json()

    candidates = data.get("candidates", [])

    if not candidates:
        raise ValueError("Gemini returned no candidates")

    parts = candidates[0].get(
        "content", {}
    ).get("parts", [])

    text = "".join(
        part.get("text", "")
        for part in parts
    )

    result = json.loads(text)

    if not isinstance(result, dict):
        raise ValueError("Expected JSON object")

    if set(result.keys()) != {"comments"}:
        raise ValueError("Unexpected output fields")

    if not isinstance(result["comments"], list):
        raise ValueError("Invalid comments field")

    return result
