import pytest
from app.services.analytics import profile_table

def test_profile_missing_duplicates_and_numeric_summary():
    result=profile_table([{"rain":1.0,"site":"A"},{"rain":2.0,"site":"A"},{"rain":None,"site":"B"}])
    assert result["rows"]==3
    assert result["columns"]["rain"]["missing"]==1
    assert result["columns"]["rain"]["numeric"]["median"]==1.5
    assert result["duplicate_rows_after_first"]==0

def test_profile_detects_duplicate_rows():
    result=profile_table([{"x":1},{"x":1},{"x":2}])
    assert result["duplicate_rows_after_first"]==1

def test_profile_rejects_invalid_shapes_and_bounds():
    with pytest.raises(ValueError): profile_table([])
    with pytest.raises(ValueError): profile_table([{"x":1},None])
    with pytest.raises(ValueError): profile_table([{"x":1}]*10001)

def test_profile_flags_outlier_without_deleting():
    rows=[{"x":float(v)} for v in [1,1,1,1,1,100]]
    result=profile_table(rows)
    assert result["observations_modified"] is False
    assert result["columns"]["x"]["numeric"]["robust_outlier_numeric_positions"]==[5]
