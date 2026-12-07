
import sys

from app.github_client import (
    get_pr_details,
    get_pr_files,
)


def main():
    if len(sys.argv) != 2:
        print("Usage: python -m worker.test_pr_diff PR_NUMBER")
        sys.exit(1)

    pr_number = int(sys.argv[1])

    owner = "Qiuxiemou"
    repo = "ai-review-test"

    pr = get_pr_details(owner, repo, pr_number)
    files = get_pr_files(owner, repo, pr_number)

    print("=" * 60)
    print(f"PR #{pr_number}: {pr['title']}")
    print(f"Head SHA: {pr['head']['sha']}")
    print(f"Base SHA: {pr['base']['sha']}")
    print(f"Changed files: {len(files)}")
    print("=" * 60)

    for file in files:
        print(f"\nFile: {file['filename']}")
        print(f"Status: {file['status']}")
        print(f"Additions: {file['additions']}")
        print(f"Deletions: {file['deletions']}")

        patch = file.get("patch")

        if patch:
            print("\nDIFF:")
            print(patch)
        else:
            print("\nPatch unavailable")


if __name__ == "__main__":
    main()
