import pytest
from app.services.data_transform import transform_records

def test_filter_derive_sort_and_select():
 rows=[{"site":"A","rain":10,"evap":3},{"site":"B","rain":4,"evap":5},{"site":"C","rain":8,"evap":2}]
 out=transform_records(rows,[{"op":"derive","as":"balance","left":"rain","right":"evap","operator":"subtract"},{"op":"filter","field":"balance","operator":"gte","value":5},{"op":"sort","field":"balance","descending":True},{"op":"select","columns":["site","balance"]}])
 assert out["records"]==[{"site":"A","balance":7},{"site":"C","balance":6}]
 assert rows[0]["rain"]==10 and "balance" not in rows[0]

def test_group_aggregate():
 out=transform_records([{"zone":"north","value":2},{"zone":"north","value":4},{"zone":"south","value":6}],[{"op":"group_aggregate","by":["zone"],"aggregations":[{"field":"value","as":"mean_value","function":"mean"},{"as":"n","function":"count"}]}])
 assert {x["zone"]:x["mean_value"] for x in out["records"]}=={"north":3,"south":6}

def test_deduplicate_and_explicit_null_handling():
 out=transform_records([{"id":1,"v":None},{"id":1,"v":None},{"id":2,"v":4}],[{"op":"deduplicate","keys":["id"]},{"op":"fill_null","field":"v","value":0}])
 assert out["records"]==[{"id":1,"v":0},{"id":2,"v":4}]

def test_reject_arbitrary_code_and_divide_by_zero():
 with pytest.raises(ValueError): transform_records([{"x":1}],[{"op":"python","code":"__import__('os')"}])
 with pytest.raises(ValueError): transform_records([{"a":1,"b":0}],[{"op":"derive","as":"c","left":"a","right":"b","operator":"divide"}])

def test_reject_implicit_or_invalid_operations():
 with pytest.raises(ValueError): transform_records([{"v":None}],[{"op":"fill_null","field":"v"}])



def test_multiple_filter_steps_keep_each_steps_parameters():
    rows = [
        {"region": "north", "score": 10},
        {"region": "south", "score": 9},
        {"region": "north", "score": 3},
    ]
    result = transform_records(
        rows,
        [
            {"op": "filter", "field": "region", "operator": "eq", "value": "north"},
            {"op": "filter", "field": "score", "operator": "gte", "value": 5},
        ],
    )
    assert result["records"] == [{"region": "north", "score": 10}]


def test_multiple_filter_steps_keep_each_steps_parameters():
    rows = [
        {"region": "north", "score": 10},
        {"region": "south", "score": 9},
        {"region": "north", "score": 3},
    ]
    result = transform_records(
        rows,
        [
            {"op": "filter", "field": "region", "operator": "eq", "value": "north"},
            {"op": "filter", "field": "score", "operator": "gte", "value": 5},
        ],
    )
    assert result["records"] == [{"region": "north", "score": 10}]
