"""Scientific computation, validation, research readers and provider connector API."""
from pathlib import Path
import os
from fastapi import APIRouter,HTTPException
from pydantic import BaseModel,Field
from app.services import scientific_core as sc
from app.services.data_connectors import connector_catalogue,fetch_provider_data
from app.services.research_readers import read_research_file
router=APIRouter(prefix="/research",tags=["scientific-execution"])
class UnitRequest(BaseModel):
 value:float;source:str;target:str
class ExpressionRequest(BaseModel):
 expression:str=Field(min_length=1,max_length=500);variables:dict[str,float]={}
class IntegralRequest(ExpressionRequest):
 lower:float;upper:float;steps:int=Field(default=1000,ge=1,le=1000000)
class DerivativeRequest(ExpressionRequest):
 at:float;step:float|None=None
class ODERequest(BaseModel):
 rhs:str=Field(min_length=1,max_length=500);t0:float;t1:float;y0:list[float]=Field(min_length=1,max_length=20);steps:int=Field(default=1000,ge=1,le=200000)
class HeatRequest(BaseModel):
 initial:list[float]=Field(min_length=3,max_length=10000);diffusivity:float;dx:float;dt:float;steps:int=Field(ge=1,le=100000);boundary:list[float]|None=None
class OptimRequest(ExpressionRequest):
 lower:float;upper:float;tolerance:float=1e-8
class MatrixRequest(BaseModel):
 a:list[list[float]];b:list[list[float]]
class UncertaintyRequest(BaseModel):
 expression:str=Field(min_length=1,max_length=500);means:dict[str,float];stddevs:dict[str,float];samples:int=Field(default=10000,ge=100,le=1000000);seed:int=42
class SensitivityRequest(BaseModel):
 expression:str=Field(min_length=1,max_length=500);parameters:dict[str,float]
class ConnectorRequest(BaseModel):
 parameters:dict
 purpose:str="research_noncommercial"
 declared_licence:str|None=None
@router.get("/scientific-core/catalogue")
def catalogue():return {"units":sc.unit_catalogue(),"methods":sc.method_registry()}
@router.post("/scientific-core/units/convert")
def unit_convert(q:UnitRequest):
 try:return sc.convert_units(q.value,q.source,q.target)
 except ValueError as e:raise HTTPException(422,str(e)) from e
@router.post("/scientific-core/symbolic/simplify")
def symbolic(q:ExpressionRequest):
 try:return sc.symbolic_simplify(q.expression)
 except (ValueError,RuntimeError) as e:raise HTTPException(422,str(e)) from e
@router.post("/scientific-core/integrate")
def integrate(q:IntegralRequest):
 try:return sc.integrate_trapezoid(lambda x:sc.evaluate_expression(q.expression,q.variables|{"x":x}),q.lower,q.upper,q.steps)
 except (ValueError,ZeroDivisionError,OverflowError) as e:raise HTTPException(422,str(e)) from e
@router.post("/scientific-core/differentiate")
def differentiate(q:DerivativeRequest):
 try:return sc.differentiate_central(lambda x:sc.evaluate_expression(q.expression,q.variables|{"x":x}),q.at,q.step)
 except (ValueError,ZeroDivisionError,OverflowError) as e:raise HTTPException(422,str(e)) from e
@router.post("/scientific-core/ode/rk4")
def ode(q:ODERequest):
 try:return sc.solve_ode_rk4(lambda t,y:[sc.evaluate_expression(q.rhs,{"t":t,"y":y[0]})],q.t0,q.y0,q.t1,q.steps)
 except (ValueError,ZeroDivisionError,OverflowError) as e:raise HTTPException(422,str(e)) from e
@router.post("/scientific-core/pde/heat-1d")
def heat(q:HeatRequest):
 try:return sc.solve_heat_1d_explicit(q.initial,q.diffusivity,q.dx,q.dt,q.steps,tuple(q.boundary) if q.boundary else None)
 except ValueError as e:raise HTTPException(422,str(e)) from e
@router.post("/scientific-core/optimise/golden-section")
def optimise(q:OptimRequest):
 try:return sc.golden_section_minimize(lambda x:sc.evaluate_expression(q.expression,q.variables|{"x":x}),q.lower,q.upper,q.tolerance)
 except (ValueError,ZeroDivisionError,OverflowError) as e:raise HTTPException(422,str(e)) from e
@router.post("/scientific-core/matrix/multiply")
def multiply(q:MatrixRequest):
 try:return {"matrix":sc.matrix_multiply(q.a,q.b)}
 except ValueError as e:raise HTTPException(422,str(e)) from e
@router.post("/scientific-core/validation/uncertainty")
def uncertainty(q:UncertaintyRequest):
 try:return sc.propagate_uncertainty_monte_carlo(lambda p:sc.evaluate_expression(q.expression,p),q.means,q.stddevs,q.samples,q.seed)
 except (ValueError,ZeroDivisionError,OverflowError) as e:raise HTTPException(422,str(e)) from e
@router.post("/scientific-core/validation/sensitivity")
def sensitivity(q:SensitivityRequest):
 try:return sc.sensitivity_central(lambda p:sc.evaluate_expression(q.expression,p),q.parameters)
 except (ValueError,ZeroDivisionError,OverflowError) as e:raise HTTPException(422,str(e)) from e
@router.get("/scientific-core/reproducibility")
def reproducibility(algorithm_id:str,parameters_json:str,software_version:str="0.7.0",source_ids:str=""):
 import json
 try:return sc.reproducibility_manifest(algorithm_id,json.loads(parameters_json),software_version,[x for x in source_ids.split(",") if x])
 except (ValueError,TypeError) as e:raise HTTPException(422,str(e)) from e
@router.get("/connectors")
def connectors():return connector_catalogue()
@router.post("/connectors/{connector_id}/fetch")
def connector_fetch(connector_id:str,q:ConnectorRequest):
 try:return fetch_provider_data(connector_id,q.parameters,q.purpose,q.declared_licence)
 except PermissionError as e:raise HTTPException(403,str(e)) from e
 except ValueError as e:raise HTTPException(422,str(e)) from e
 except Exception as e:raise HTTPException(502,"Provider request failed: "+str(e)) from e
@router.get("/uploads/{upload_id}/read")
def read_upload(upload_id:str):
 if not upload_id or any(c not in "0123456789abcdef-" for c in upload_id.lower()):raise HTTPException(400,"Invalid upload id")
 root=Path(os.getenv("GGE_RESEARCH_UPLOAD_DIR","var/research/quarantine"))
 manifest=root/(upload_id+".metadata.json")
 if not manifest.is_file():raise HTTPException(404,"Upload not found")
 import json
 meta=json.loads(manifest.read_text(encoding="utf-8"));path=root/(upload_id+meta["extension"])
 try:return {"upload_id":upload_id,"reader":read_research_file(str(path))}
 except (ValueError,RuntimeError) as e:raise HTTPException(422,str(e)) from e
