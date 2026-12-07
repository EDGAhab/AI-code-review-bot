import argparse
import json
from app.ci_client import get_ci_results
import xml.etree.ElementTree as ET

from app.github_client import (
    find_existing_review,
    get_pr_details,
    get_pr_files,
    publish_pr_review,
)
from review_core.diff_parser import get_allowed_positions
from review_core.llm_client import review_diff
from review_core.validator import validate_comments


OWNER = "Qiuxiemou"
REPO = "ai-review-test"


def run_ai_review(pr_number: int, publish: bool = False):
    # 1. Read PR details and code changes
    pr = get_pr_details(OWNER, REPO, pr_number)
    head_sha = pr["head"]["sha"]

    files = get_pr_files(OWNER, REPO, pr_number)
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
        print("No reviewable Python changes.")
        return

    # 2. Build review input
    ci = get_ci_results(OWNER, REPO, pr_number)

    ci_evidence = None

    if ci is not None:
        if ci["head_sha"] != head_sha:
            raise RuntimeError(
                "CI results do not match reviewed head SHA"
            )

        ruff_results = None
        if ci["ruff"] is not None:
            ruff_results = json.loads(ci["ruff"])

        pytest_results = None
        if ci["pytest"] is not None:
            root = ET.fromstring(ci["pytest"])
            suites = (
                [root] if root.tag == "testsuite"
                else root.findall("testsuite")
            )
            pytest_results = {
                "tests": sum(int(s.get("tests", 0)) for s in suites),
                "failures": sum(int(s.get("failures", 0)) for s in suites),
                "errors": sum(int(s.get("errors", 0)) for s in suites),
                "skipped": sum(int(s.get("skipped", 0)) for s in suites),
            }

        ci_evidence = {
            "head_sha": ci["head_sha"],
            "workflow_run_id": ci["workflow_run_id"],
            "conclusion": ci["conclusion"],
            "ruff": ruff_results,
            "pytest": pytest_results,
        }

    review_input = {
        "diff": "\n\n".join(diff_parts),
        "context": None,
        "contracts": None,
        "ci_results": ci_evidence,
        "head_sha": head_sha,
        "allowed_positions": allowed_positions,
    }

    # 3. Request AI review
    print("Calling Gemini...")
    print("\nCI Evidence:")
    print(json.dumps(
        ci_evidence,
        indent=2,
        ensure_ascii=False,
    ))
    result = review_diff(review_input)

    # 4. Validate output
    comments = validate_comments(
        result,
        allowed_positions,
    )

    print(json.dumps(
        {"comments": comments},
        indent=2,
        ensure_ascii=False,
    ))

    if not comments:
        print("No valid findings to publish.")
        return

    # 5. Recheck current commit
    latest_pr = get_pr_details(
        OWNER, REPO, pr_number
    )

    if latest_pr["head"]["sha"] != head_sha:
        raise RuntimeError(
            "PR head SHA changed during review. "
            "Review cancelled."
        )

    # 6. Stable marker for deduplication
    marker = (
        f"<!-- ai-review-bot:llm:"
        f"{OWNER}/{REPO}:"
        f"{pr_number}:{head_sha} -->"
    )

    existing_id = find_existing_review(
        OWNER, REPO, pr_number, marker
    )

    if existing_id is not None:
        print(
            f"Review already exists: {existing_id}"
        )
        return

    # 7. Default: preview only
    if not publish:
        print(
            "DRY RUN: nothing published. "
            "Use --publish to submit."
        )
        return

    # 8. Publish inline comments
    review = publish_pr_review(
        OWNER,
        REPO,
        pr_number,
        head_sha,
        comments,
        marker,
    )

    print(
        f"Review published! ID: {review['id']}"
    )
    print(review.get("html_url", ""))


def main():
    parser = argparse.ArgumentParser(
        description="AI Pull Request Code Review"
    )

    parser.add_argument(
        "pr_number",
        type=int,
        help="GitHub Pull Request number",
    )

    parser.add_argument(
        "--publish",
        action="store_true",
        help="Publish review comments to GitHub",
    )

    args = parser.parse_args()

    run_ai_review(
        pr_number=args.pr_number,
        publish=args.publish,
    )


if __name__ == "__main__":
    main()
