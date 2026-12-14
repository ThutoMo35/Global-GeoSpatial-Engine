from app.services.system_workflow import (
    advance_workflow, create_workflow, get_workflow, workflow_catalogue,
)


def test_workflow_catalogue_has_distinct_validation_and_human_review():
    ids = [stage["id"] for stage in workflow_catalogue()["stages"]]
    assert ids.index("analyze") < ids.index("independent_validate") < ids.index("human_review")
    assert ids.index("human_review") < ids.index("publish")


def test_workflow_persists_and_requires_evidence_and_approval(tmp_path):
    db = str(tmp_path / "workflow.sqlite3")
    run = create_workflow("Bokaa catchment", "Assess drought and water balance", db)
    run_id = run["run_id"]
    assert run["current_stage"] == "intake"

    try:
        advance_workflow(run_id, [], db_path=db)
        assert False, "empty evidence must be rejected"
    except ValueError:
        pass

    for expected in [
        "acquire_data", "qa_qc", "harmonize", "analyze",
        "independent_validate", "human_review",
    ]:
        run = advance_workflow(run_id, ["Evidence reference: reviewed project artefact"], db_path=db)
        assert run["current_stage"] == expected

    try:
        advance_workflow(run_id, ["Review record"], db_path=db)
        assert False, "human review must require explicit approval"
    except ValueError as exc:
        assert "approval" in str(exc)

    run = advance_workflow(run_id, ["Reviewer approval record"], approved=True, db_path=db)
    assert run["current_stage"] == "publish"
    assert get_workflow(run_id, db)["status"] == "active"


def test_workflow_completes_only_after_archive(tmp_path):
    db = str(tmp_path / "workflow.sqlite3")
    run = create_workflow("Test project", "Test objective", db)
    for _ in range(6):
        run = advance_workflow(run["run_id"], ["stage evidence"], db_path=db)
    run = advance_workflow(run["run_id"], ["human approval"], approved=True, db_path=db)
    run = advance_workflow(run["run_id"], ["report manifest"], db_path=db)
    run = advance_workflow(run["run_id"], ["archive manifest"], db_path=db)
    assert run["status"] == "completed"
    assert run["current_stage"] is None
    assert len(run["completed_stages"]) == 9
