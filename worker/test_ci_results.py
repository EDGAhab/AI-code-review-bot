
import json
import sys

from app.ci_client import get_ci_results


def main():
    if len(sys.argv) != 2:
        print(
            "Usage: python -m worker.test_ci_results PR_NUMBER"
        )
        sys.exit(1)

    pr_number = int(sys.argv[1])

    result = get_ci_results(
        "Qiuxiemou",
        "ai-review-test",
        pr_number,
    )

    if result is None:
        print("No matching CI artifact found.")
        return

    print(json.dumps(
        result,
        indent=2,
        ensure_ascii=False,
    ))


if __name__ == "__main__":
    main()

