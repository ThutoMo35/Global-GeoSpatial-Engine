from __future__ import annotations

"""Safe, deterministic transformations for JSON tabular datasets."""
from copy import deepcopy
from math import isfinite
from typing import Any

_ALLOWED_FILTERS={"eq","ne","gt","gte","lt","lte","in","not_in","contains","is_null","not_null"}
_ALLOWED_AGGREGATES={"count","sum","mean","min","max"}

def transform_records(records:list[dict[str,Any]],operations:list[dict[str,Any]])->dict:
    if not isinstance(records,list) or not records or len(records)>10000: raise ValueError("records must contain 1..10000 rows")
    if not all(isinstance(r,dict) for r in records): raise ValueError("every row must be an object")
    if not isinstance(operations,list) or not operations or len(operations)>30: raise ValueError("operations must contain 1..30 steps")
    rows=deepcopy(records); log=[]
    for index,op in enumerate(operations):
        if not isinstance(op,dict): raise ValueError(f"operation {index} must be an object")
        kind=op.get("op")
        if kind=="select":
            cols=op.get("columns")
            if not isinstance(cols,list) or not cols or not all(isinstance(c,str) for c in cols): raise ValueError("select requires columns")
            rows=[{c:r[c] for c in cols if c in r} for r in rows]
        elif kind=="rename":
            mapping=op.get("columns")
            if not isinstance(mapping,dict) or not mapping or not all(isinstance(k,str) and isinstance(v,str) and v for k,v in mapping.items()): raise ValueError("rename requires a source-to-target columns object")
            if len(set(mapping.values()))!=len(mapping.values()): raise ValueError("rename targets must be unique")
            rows=[{mapping.get(k,k):v for k,v in r.items()} for r in rows]
        elif kind=="filter":
            field,operator=op.get("field"),op.get("operator")
            if not isinstance(field,str) or operator not in _ALLOWED_FILTERS: raise ValueError("filter requires a field and supported operator")
            value=op.get("value")
            def matches(r):
                x=r.get(field)
                if operator=="eq": return x==value
                if operator=="ne": return x!=value
                if operator=="gt": return x is not None and x>value
                if operator=="gte": return x is not None and x>=value
                if operator=="lt": return x is not None and x<value
                if operator=="lte": return x is not None and x<=value
                if operator=="in": return x in value
                if operator=="not_in": return x not in value
                if operator=="contains": return isinstance(x,(str,list,dict)) and value in x
                if operator=="is_null": return x is None
                return x is not None
            try: rows=[r for r in rows if matches(r)]
            except (TypeError,KeyError) as exc: raise ValueError("filter comparison uses incompatible values") from exc
        elif kind=="derive":
            target,left,right,operator=op.get("as"),op.get("left"),op.get("right"),op.get("operator")
            if not all(isinstance(x,str) and x for x in (target,left,right)) or operator not in {"add","subtract","multiply","divide"}: raise ValueError("derive requires as, left, right and arithmetic operator")
            for r in rows:
                a,b=r.get(left),r.get(right)
                if a is None or b is None: r[target]=None; continue
                if any(isinstance(x,bool) or not isinstance(x,(int,float)) or not isfinite(x) for x in (a,b)): raise ValueError("derive inputs must be finite numeric values")
                if operator=="divide" and b==0: raise ValueError("division by zero in derived column")
                r[target]={"add":lambda:a+b,"subtract":lambda:a-b,"multiply":lambda:a*b,"divide":lambda:a/b}[operator]()
        elif kind=="sort":
            field=op.get("field")
            if not isinstance(field,str): raise ValueError("sort requires field")
            rows.sort(key=lambda r:(r.get(field) is None,r.get(field)),reverse=bool(op.get("descending",False)))
        elif kind=="deduplicate":
            keys=op.get("keys")
            if not isinstance(keys,list) or not keys or not all(isinstance(k,str) for k in keys): raise ValueError("deduplicate requires keys")
            seen=set(); unique=[]
            for r in rows:
                key=tuple(repr(r.get(k)) for k in keys)
                if key not in seen: seen.add(key); unique.append(r)
            rows=unique
        elif kind=="fill_null":
            field=op.get("field")
            if not isinstance(field,str) or "value" not in op: raise ValueError("fill_null requires field and explicit value")
            for r in rows:
                if r.get(field) is None: r[field]=op["value"]
        elif kind=="drop_null":
            field=op.get("field")
            if not isinstance(field,str): raise ValueError("drop_null requires field")
            rows=[r for r in rows if r.get(field) is not None]
        elif kind=="group_aggregate":
            keys=op.get("by"); specs=op.get("aggregations")
            if not isinstance(keys,list) or not all(isinstance(k,str) for k in keys) or not isinstance(specs,list) or not specs: raise ValueError("group_aggregate requires by and aggregations")
            groups={}
            for r in rows: groups.setdefault(tuple(r.get(k) for k in keys),[]).append(r)
            output=[]
            for key,group in groups.items():
                item=dict(zip(keys,key))
                for spec in specs:
                    col,name,fn=spec.get("field"),spec.get("as"),spec.get("function")
                    if not isinstance(name,str) or fn not in _ALLOWED_AGGREGATES: raise ValueError("invalid aggregation specification")
                    vals=[r.get(col) for r in group if r.get(col) is not None] if col else []
                    if fn=="count": item[name]=len(group) if col is None else len(vals)
                    else:
                        if not vals or any(isinstance(v,bool) or not isinstance(v,(int,float)) for v in vals): raise ValueError("numeric aggregation requires numeric values")
                        item[name]={"sum":lambda:sum(vals),"mean":lambda:sum(vals)/len(vals),"min":lambda:min(vals),"max":lambda:max(vals)}[fn]()
                output.append(item)
            rows=output
        else: raise ValueError(f"unsupported transformation: {kind}")
        if len(rows)>10000: raise ValueError("transformation exceeded 10000-row limit")
        log.append({"step":index+1,"operation":kind,"rows_after":len(rows)})
    return {"records":rows,"row_count":len(rows),"steps":log,"source_unchanged":True,"execution":"allowlisted_deterministic_transformations"}
