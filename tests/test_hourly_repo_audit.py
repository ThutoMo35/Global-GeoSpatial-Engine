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
