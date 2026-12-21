from scripts import hourly_repo_audit as audit
from scripts.hourly_repo_audit import extract_unchecked_tasks, workflow_issue_marker


def test_extract_unchecked_tasks_only_returns_open_markdown_items():
    markdown = """
- [x] Complete phase zero
- [ ] Add identity and tenant security tests
  - [ ] Add cross-tenant isolation coverage
A sentence mentioning [ ] but not a task is ignored.
"""
    assert extract_unchecked_tasks(markdown) == [
        "Add identity and tenant security tests",
        "Add cross-tenant isolation coverage",
    ]


def test_workflow_issue_marker_is_stable_and_safe():
    assert workflow_issue_marker(123, "feature/security/roles") == (
        "<!-- gge-hourly-audit:workflow:123:feature-security-roles -->"
    )


def test_successful_current_guardian_run_does_not_create_issue():
    result = audit.audit_current_workflow_failure(
        "owner/repo", "token", [], "123", "success", "main", "GGE Hourly Maintenance Guardian"
    )
    assert result == ["Current guardian job status: success; no self-failure issue required."]


def test_failed_current_guardian_run_creates_or_updates_issue(monkeypatch):
    calls = []

    def fake_api_request(repository, token, path, method="GET", payload=None):
        calls.append((path, method, payload))
        if path == "actions/runs/123":
            return {
                "workflow_id": 456,
                "head_branch": "main",
                "name": "GGE Hourly Maintenance Guardian",
                "run_number": 18,
                "head_sha": "abc123",
                "html_url": "https://github.com/owner/repo/actions/runs/123",
            }
        if path == "issues" and method == "POST":
            return {"number": 77, "body": payload["body"]}
        raise AssertionError(f"Unexpected API call: {method} {path}")

    monkeypatch.setattr(audit, "api_request", fake_api_request)
    result = audit.audit_current_workflow_failure(
        "owner/repo", "token", [], "123", "failure", "main", "GGE Hourly Maintenance Guardian"
    )

    assert result == ["Current guardian run failure: created issue #77"]
    assert calls[0][0] == "actions/runs/123"
    assert calls[1][0] == "issues"
    assert "<!-- gge-hourly-audit:workflow:456:main -->" in calls[1][2]["body"]
    assert "actions/runs/123" in calls[1][2]["body"]
