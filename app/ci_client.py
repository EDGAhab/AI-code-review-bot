import io
import zipfile

import httpx

from app.github_client import (
    GITHUB_API,
    HEADERS,
    get_installation_token,
    get_pr_details,
)


def get_ci_results(owner: str, repo: str, pr_number: int):
    """Find CI artifacts matching the current PR head SHA."""

    pr = get_pr_details(owner, repo, pr_number)
    current_sha = pr["head"]["sha"]

    token = get_installation_token(owner, repo)
    headers = {
        **HEADERS,
        "Authorization": f"Bearer {token}",
    }

    base = f"{GITHUB_API}/repos/{owner}/{repo}"

    with httpx.Client(timeout=30) as client:
        # Find completed PR workflow runs
        response = client.get(
            f"{base}/actions/workflows/python-ci.yml/runs",
            headers=headers,
            params={
                "event": "pull_request",
                "status": "completed",
                "per_page": 100,
            },
        )
        response.raise_for_status()

        runs = response.json()["workflow_runs"]

        for run in runs:
            # Match the actual PR, not another PR's CI
            if not any(
                p.get("number") == pr_number
                for p in run.get("pull_requests", [])
            ):
                continue

            # Find this run's artifact
            response = client.get(
                f"{base}/actions/runs/{run['id']}/artifacts",
                headers=headers,
                params={"name": "python-ci-results"},
            )
            response.raise_for_status()

            for artifact in response.json()["artifacts"]:
                if artifact.get("expired"):
                    continue

                # GitHub supplies a temporary ZIP download URL                       
                download = client.get(
                    f"{base}/actions/artifacts/"
                    f"{artifact['id']}/zip",
                    headers=headers,
                    follow_redirects=False,
                )

                if download.status_code != 302:
                    download.raise_for_status()
                    raise RuntimeError(
                        f"Unexpected artifact response: {download.status_code}"
                    )

                zip_url = download.headers.get("location")

                if not zip_url:
                    raise RuntimeError(
                        "Artifact redirect has no Location header"
                    )                                                                                                                       
                
                with httpx.Client(
                    timeout=60,
                    follow_redirects=True,
                ) as downloader:
                    zip_response = downloader.get(zip_url)
                    zip_response.raise_for_status()

                if len(zip_response.content) > 2_000_000:
                    raise ValueError("CI artifact too large")

                with zipfile.ZipFile(
                    io.BytesIO(zip_response.content)
                ) as archive:

                    names = set(archive.namelist())

                    if "head-sha.txt" not in names:
                        continue

                    def read_file(name):
                        if name not in names:
                            return None

                        info = archive.getinfo(name)
                        if info.file_size > 500_000:
                            raise ValueError(
                                f"CI file too large: {name}"
                            )

                        return archive.read(name).decode(
                            "utf-8"
                        )

                    artifact_sha = read_file(
                        "head-sha.txt"
                    ).strip()

                    # Never use evidence from an old version
                    if artifact_sha != current_sha:
                        continue

                    return {
                        "head_sha": artifact_sha,
                        "workflow_run_id": run["id"],
                        "conclusion": run["conclusion"],
                        "ruff": read_file(
                            "ruff-results.json"
                        ),
                        "pytest": read_file(
                            "pytest-results.xml"
                        ),
                    }

    return None
