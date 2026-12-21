#!/usr/bin/env python3
"""Read-only GGE health audit with issue creation/update for actionable findings."""

from __future__ import annotations

import json
import os
import re
import sys
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from typing import Any

API_ROOT = "https://api.github.com"
FAILURE_CONCLUSIONS = {"failure", "timed_out", "action_required", "startup_failure"}


class GitHubApiError(RuntimeError):
    pass


def parse_time(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def extract_unchecked_tasks(markdown: str) -> list[str]:
    """Return unchecked Markdown task items."""
    return [
        match.group(1).strip()
        for line in markdown.splitlines()
        if (match := re.match(r"^\s*-\s+\[\s\]\s+(.+?)\s*$", line))
    ]


def workflow_issue_marker(workflow_id: int, branch: str) -> str:
    safe_branch = re.sub(r"[^A-Za-z0-9_.-]+", "-", branch).strip("-") or "unknown"
    return f"<!-- gge-hourly-audit:workflow:{workflow_id}:{safe_branch} -->"


def deployment_issue_marker(environment: str) -> str:
    safe_environment = re.sub(r"[^A-Za-z0-9_.-]+", "-", environment).strip("-") or "unknown"
    return f"<!-- gge-hourly-audit:deployment:{safe_environment} -->"


def api_request(
    repository: str,
    token: str,
    path: str,
    method: str = "GET",
    payload: dict[str, Any] | None = None,
) -> Any:
    url = f"{API_ROOT}/repos/{repository}/{path.lstrip('/')}"
    body = json.dumps(payload).encode("utf-8") if payload is not None else None
    request = urllib.request.Request(
        url,
        data=body,
        method=method,
        headers={
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {token}",
            "X-GitHub-Api-Version": "2022-11-28",
            "Content-Type": "application/json",
            "User-Agent": "GGE-Hourly-Maintenance-Guardian",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=25) as response:
            raw = response.read().decode("utf-8")
            return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as exc:
        details = exc.read().decode("utf-8", errors="replace")[:1000]
        raise GitHubApiError(
            f"GitHub API {method} {path}: HTTP {exc.code}: {details}"
        ) from exc
    except (urllib.error.URLError, TimeoutError) as exc:
        raise GitHubApiError(f"GitHub API {method} {path}: {exc}") from exc


def read_open_issues(repository: str, token: str) -> list[dict[str, Any]]:
    issues = api_request(repository, token, "issues?state=open&per_page=100")
    return [
        issue for issue in issues
        if isinstance(issue, dict) and "pull_request" not in issue
    ]


def upsert_issue(
    repository: str,
    token: str,
    open_issues: list[dict[str, Any]],
    marker: str,
    title: str,
    body: str,
) -> str:
    marked_body = f"{marker}\n\n{body}"
    for issue in open_issues:
        if marker in (issue.get("body") or ""):
            if issue.get("body") != marked_body:
                api_request(
                    repository,
                    token,
                    f"issues/{issue['number']}",
                    method="PATCH",
                    payload={"title": title, "body": marked_body},
                )
                return f"updated issue #{issue['number']}"
            return f"existing issue #{issue['number']} is current"

    created = api_request(
        repository,
        token,
        "issues",
        method="POST",
        payload={"title": title, "body": marked_body},
    )
    open_issues.append(created)
    return f"created issue #{created.get('number', 'unknown')}"


def audit_workflow_failures(
    repository: str,
    token: str,
    open_issues: list[dict[str, Any]],
    current_run_id: str,
    now: datetime,
) -> list[str]:
    payload = api_request(repository, token, "actions/runs?per_page=100")
    runs = payload.get("workflow_runs", [])
    cutoff = now - timedelta(hours=24)
    latest: dict[tuple[int, str], dict[str, Any]] = {}

    for run in runs:
        if str(run.get("id")) == current_run_id:
            continue
        if run.get("status") != "completed":
            continue
        if run.get("conclusion") not in FAILURE_CONCLUSIONS:
            continue
        updated = parse_time(run.get("updated_at"))
        if updated is None or updated < cutoff:
            continue
        key = (int(run.get("workflow_id") or 0), str(run.get("head_branch") or "unknown"))
        previous = latest.get(key)
        if previous is None or str(run.get("updated_at", "")) > str(
            previous.get("updated_at", "")
        ):
            latest[key] = run

    findings: list[str] = []
    for (workflow_id, branch), run in latest.items():
        name = str(run.get("name") or "Unnamed workflow")
        marker = workflow_issue_marker(workflow_id, branch)
        body = (
            "## Detected workflow failure\n\n"
            f"- Workflow: **{name}**\n"
            f"- Branch: {branch}\n"
            f"- Conclusion: {run.get('conclusion')}\n"
            f"- Run: [#{run.get('run_number')}]({run.get('html_url')})\n"
            f"- Commit: {run.get('head_sha')}\n"
            f"- Updated: {run.get('updated_at')}\n\n"
            "Inspect job logs, reproduce the defect, add regression coverage, and "
            "submit any correction through a dedicated pull request. Distinguish "
            "application defects from runner, dependency-service and infrastructure failures."
        )
        result = upsert_issue(
            repository, token, open_issues, marker,
            f"[Hourly audit] CI failure: {name} ({branch})", body,
        )
        findings.append(f"{name} / {branch}: {result}")

    return findings or ["No recent failed completed workflow runs found in the last 24 hours."]



def audit_current_workflow_failure(
    repository: str,
    token: str,
    open_issues: list[dict[str, Any]],
    current_run_id: str,
    job_status: str,
    branch: str,
    workflow_name: str,
) -> list[str]:
    """Track a failure in this run; the historical run list excludes in-progress runs."""
    status = (job_status or "unknown").lower()
    if status != "failure":
        return [f"Current guardian job status: {status}; no self-failure issue required."]
    if not current_run_id:
        return ["Current guardian job failed, but the run ID is unavailable for issue tracking."]

    run = api_request(repository, token, f"actions/runs/{current_run_id}")
    workflow_id = int(run.get("workflow_id") or 0)
    run_branch = str(run.get("head_branch") or branch or "unknown")
    name = str(run.get("name") or workflow_name or "GGE Hourly Maintenance Guardian")
    run_url = str(
        run.get("html_url")
        or f"https://github.com/{repository}/actions/runs/{current_run_id}"
    )
    commit = str(run.get("head_sha") or os.getenv("GITHUB_SHA", "unknown"))
    marker = workflow_issue_marker(workflow_id, run_branch)
    body = (
        "## Current guardian workflow failure\\n\\n"
        f"- Workflow: **{name}**\\n"
        f"- Branch: {run_branch}\\n"
        "- Job status: failure\\n"
        f"- Run: [#{run.get('run_number', current_run_id)}]({run_url})\\n"
        f"- Commit: {commit}\\n\\n"
        "The current run failed before the audit step completed. Inspect the failing job "
        "step and logs, classify whether this is an application defect or an infrastructure/"
        "dependency outage, then add regression coverage and submit a dedicated PR for any "
        "safe correction. Do not merge or deploy automatically."
    )
    result = upsert_issue(
        repository, token, open_issues, marker,
        f"[Hourly audit] Current CI failure: {name} ({run_branch})", body,
    )
    return [f"Current guardian run failure: {result}"]

def audit_deployments(
    repository: str,
    token: str,
    open_issues: list[dict[str, Any]],
) -> list[str]:
    deployments = api_request(repository, token, "deployments?per_page=20")
    if not deployments:
        return [
            "No GitHub deployment records found; this does not prove an external host is healthy."
        ]

    findings: list[str] = []
    for deployment in deployments[:10]:
        deployment_id = deployment.get("id")
        environment = str(deployment.get("environment") or "unknown")
        statuses = api_request(
            repository, token, f"deployments/{deployment_id}/statuses?per_page=1"
        )
        latest = statuses[0] if statuses else {}
        state = str(latest.get("state") or "no_status")
        target_url = latest.get("target_url") or ""
        findings.append(
            f"Deployment {deployment_id} / {environment}: {state}"
            + (f" ({target_url})" if target_url else "")
        )
        if state in {"failure", "error"}:
            marker = deployment_issue_marker(environment)
            body = (
                "## Deployment status failure\n\n"
                f"- Environment: {environment}\n"
                f"- Deployment ID: {deployment_id}\n"
                f"- Status: {state}\n"
                f"- Status URL: {target_url or 'not supplied'}\n\n"
                "Verify actual service health and follow the approved incident or rollback "
                "process. This workflow only reads deployment metadata; it never deploys or rolls back."
            )
            result = upsert_issue(
                repository, token, open_issues, marker,
                f"[Hourly audit] Deployment problem: {environment}", body,
            )
            findings.append(f"Deployment issue tracking: {result}")
    return findings


def audit_roadmap(
    repository: str,
    token: str,
    open_issues: list[dict[str, Any]],
    roadmap_path: str = "docs/ROADMAP.md",
) -> list[str]:
    try:
        with open(roadmap_path, "r", encoding="utf-8") as handle:
            roadmap = handle.read()
    except OSError as exc:
        return [f"Roadmap audit unavailable: {exc}"]

    unchecked = extract_unchecked_tasks(roadmap)
    if not unchecked:
        return ["No unchecked Markdown roadmap tasks found."]
    rendered = "\n".join(f"- {item}" for item in unchecked)
    body = (
        "## Roadmap items still marked incomplete\n\n"
        f"Found {len(unchecked)} unchecked tasks in {roadmap_path}:\n\n"
        f"{rendered}\n\n"
        "These are backlog candidates, not confirmed defects. Verify current implementation, "
        "tests, open pull requests, dependencies, licences and acceptance criteria before "
        "creating implementation work. Preserve phase order."
    )
    result = upsert_issue(
        repository, token, open_issues,
        "<!-- gge-hourly-audit:roadmap-gaps -->",
        "[Roadmap audit] Review incomplete GGE roadmap items", body,
    )
    return [f"{len(unchecked)} unchecked roadmap tasks: {result}"]


def write_summary(lines: list[str]) -> None:
    report = "## GGE hourly maintenance report\n\n"
    report += "\n".join(f"- {line}" for line in lines) + "\n"
    print(report)
    summary_path = os.getenv("GITHUB_STEP_SUMMARY")
    if summary_path:
        with open(summary_path, "a", encoding="utf-8") as handle:
            handle.write(report)


def main() -> int:
    repository = os.getenv("GITHUB_REPOSITORY", "")
    token = os.getenv("GITHUB_TOKEN", "")
    if not repository or not token:
        write_summary(["GitHub API audit skipped: repository or token context unavailable."])
        return 0

    now = datetime.now(timezone.utc)
    lines = [
        f"Audit time (UTC): {now.isoformat()}",
        f"Commit: {os.getenv('GITHUB_SHA', 'unknown')}",
    ]
    try:
        open_issues = read_open_issues(repository, token)
    except GitHubApiError as exc:
        write_summary([f"GitHub issue tracking unavailable: {exc}"])
        return 0

    for name, action in (
        ("Current run audit", lambda: audit_current_workflow_failure(
            repository, token, open_issues,
            os.getenv("GITHUB_RUN_ID", ""),
            os.getenv("GITHUB_JOB_STATUS", ""),
            os.getenv("GITHUB_REF_NAME", ""),
            os.getenv("GITHUB_WORKFLOW", ""),
        )),
        ("Workflow audit", lambda: audit_workflow_failures(
            repository, token, open_issues, os.getenv("GITHUB_RUN_ID", ""), now
        )),
        ("Deployment audit", lambda: audit_deployments(
            repository, token, open_issues
        )),
        ("Roadmap audit", lambda: audit_roadmap(
            repository, token, open_issues
        )),
    ):
        try:
            lines.extend(action())
        except GitHubApiError as exc:
            lines.append(f"{name} blocked: {exc}")

    write_summary(lines)
    return 0


if __name__ == "__main__":
    sys.exit(main())
