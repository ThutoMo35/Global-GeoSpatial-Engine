"""Scientific execution core: units, safe expressions, numerical methods and validation."""
from __future__ import annotations
import ast, hashlib, json, math, random

UNITS={
 "1":(1,(0,0,0)),"m":(1,(0,1,0)),"km":(1000,(0,1,0)),"cm":(.01,(0,1,0)),
 "mm":(.001,(0,1,0)),"s":(1,(0,0,1)),"min":(60,(0,0,1)),"h":(3600,(0,0,1)),
 "day":(86400,(0,0,1)),"kg":(1,(1,0,0)),"g":(.001,(1,0,0)),
 "K":(1,(0,0,0,0,1)),"Pa":(1,(1,-1,-2)),"kPa":(1000,(1,-1,-2)),
 "J":(1,(1,2,-2)),"W":(1,(1,2,-3)),"m2":(1,(0,2,0)),"m3":(1,(0,3,0)),
 "L":(.001,(0,3,0)),"m/s":(1,(0,1,-1)),"km/h":(1/3.6,(0,1,-1)),
 "m3/s":(1,(0,3,-1)),"kg/m3":(1,(1,-3,0)),"mg/L":(.001,(1,-3,0)),
 "mm/day":(.001/86400,(0,1,-1))
}
def unit_catalogue():
 return {k:{"factor_to_si":v[0],"dimensions":v[1]} for k,v in UNITS.items()}
def convert_units(value,source,target):
 if source not in UNITS or target not in UNITS: raise ValueError("Unknown unit")
 if UNITS[source][1]!=UNITS[target][1]: raise ValueError("Incompatible dimensions")
 if isinstance(value,bool) or not isinstance(value,(int,float)) or not math.isfinite(value): raise ValueError("Value must be finite")
 si=float(value)*UNITS[source][0]
 return {"value":si/UNITS[target][0],"unit":target,"si_value":si,"dimensions":UNITS[source][1]}
_FUN={"sin":math.sin,"cos":math.cos,"sqrt":math.sqrt,"log":math.log,"exp":math.exp,"abs":abs}
_BIN={ast.Add:lambda a,b:a+b,ast.Sub:lambda a,b:a-b,ast.Mult:lambda a,b:a*b,ast.Div:lambda a,b:a/b,ast.Pow:lambda a,b:a**b}
def evaluate_expression(expression,variables):
 if not isinstance(expression,str) or len(expression)>500: raise ValueError("Invalid expression length")
 tree=ast.parse(expression,mode="eval")
 def visit(n):
  if isinstance(n,ast.Expression): return visit(n.body)
  if isinstance(n,ast.Constant) and type(n.value) in (int,float): return float(n.value)
  if isinstance(n,ast.Name):
   if n.id in variables:return float(variables[n.id])
   if n.id=="pi":return math.pi
   raise ValueError("Unknown symbol "+n.id)
  if isinstance(n,ast.BinOp) and type(n.op) in _BIN:return _BIN[type(n.op)](visit(n.left),visit(n.right))
  if isinstance(n,ast.UnaryOp) and isinstance(n.op,(ast.UAdd,ast.USub)):return visit(n.operand)*(1 if isinstance(n.op,ast.UAdd) else -1)
  if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id in _FUN and not n.keywords:return _FUN[n.func.id](*(visit(x) for x in n.args))
  raise ValueError("Unsupported expression construct")
 value=visit(tree)
 if not math.isfinite(value):raise ValueError("Non-finite expression result")
 return value
def symbolic_simplify(expression):
 try: import sympy as sp
 except ImportError as e: raise RuntimeError("Install optional sympy dependency") from e
 if not isinstance(expression,str) or len(expression)>500:raise ValueError("Expression too long")
 tree=ast.parse(expression,mode="eval")
 symbols={n:sp.Symbol(n) for n in "x y z t a b c".split()}
 funcs={"sin":sp.sin,"cos":sp.cos,"sqrt":sp.sqrt,"exp":sp.exp,"log":sp.log}
 def build(n):
  if isinstance(n,ast.Expression):return build(n.body)
  if isinstance(n,ast.Constant) and type(n.value) in (int,float):return sp.Integer(n.value) if isinstance(n.value,int) else sp.Float(n.value)
  if isinstance(n,ast.Name):
   if n.id in symbols:return symbols[n.id]
   if n.id=="pi":return sp.pi
   raise ValueError("Unknown symbolic variable")
  if isinstance(n,ast.BinOp) and type(n.op) in _BIN:
   left,right=build(n.left),build(n.right)
   return {ast.Add:lambda:left+right,ast.Sub:lambda:left-right,ast.Mult:lambda:left*right,ast.Div:lambda:left/right,ast.Pow:lambda:left**right}[type(n.op)]()
  if isinstance(n,ast.UnaryOp) and isinstance(n.op,(ast.UAdd,ast.USub)):
   v=build(n.operand);return v if isinstance(n.op,ast.UAdd) else -v
  if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id in funcs and not n.keywords:
   return funcs[n.func.id](*(build(a) for a in n.args))
  raise ValueError("Unsupported symbolic expression construct")
 result=sp.simplify(build(tree))
 return {"simplified":str(result),"latex":sp.latex(result),"engine":"SymPy"}

