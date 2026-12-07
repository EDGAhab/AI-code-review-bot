import json
import sys
from review_core.validator import validate_comments
from app.github_client import (
    get_pr_details,
    get_pr_files,
)
from review_core.diff_parser import get_allowed_positions
from review_core.llm_client import review_diff


def main():
    if len(sys.argv) != 2:
        print("Usage: python -m worker.test_llm_review PR_NUMBER")
        sys.exit(1)

    pr_number = int(sys.argv[1])

    owner = "Qiuxiemou"
    repo = "ai-review-test"

    pr = get_pr_details(owner, repo, pr_number)
    files = get_pr_files(owner, repo, pr_number)

    diff_parts = []

    for file in files:
        if not file["filename"].endswith(".py"):
            continue

        patch = file.get("patch")

        if not patch:
            continue

        diff_parts.append(
            f"File: {file['filename']}\n{patch}"
        )

    allowed_positions = get_allowed_positions(files)

    if not diff_parts or not allowed_positions:
        print('{"comments": []}')
        return

    review_input = {
        "diff": "\n\n".join(diff_parts),
        "context": None,
        "contracts": None,
        "ci_results": None,
        "head_sha": pr["head"]["sha"],
        "allowed_positions": allowed_positions,
    }

    print("Sending review input to Gemini...")


    result = review_diff(review_input)

    print("\nAI Review Result:")
    print(json.dumps(result, indent=2, ensure_ascii=False))

    # Validate AI output
    validated_comments = validate_comments(
        result,
        allowed_positions,
    )

    print("\nValidation successful!")
    print(f"Valid comments: {len(validated_comments)}")

    for comment in validated_comments:
        print(
            f"File: {comment['path']}, "
            f"Line: {comment['line']}, "
            f"Side: {comment['side']}"
        )



if __name__ == "__main__":
    main()
