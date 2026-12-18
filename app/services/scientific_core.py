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


def integrate_trapezoid(f,a,b,steps=1000):
 if not 1<=steps<=1000000:raise ValueError("steps outside limit")
 h=(b-a)/steps
 value=h*(.5*(f(a)+f(b))+sum(f(a+i*h) for i in range(1,steps)))
 if not math.isfinite(value):raise ValueError("Non-finite integral")
 return {"value":value,"method":"composite_trapezoid","steps":steps}
def differentiate_central(f,x,step=None):
 h=step or max(1e-6,abs(x)*1e-6)
 if h<=0 or not math.isfinite(h):raise ValueError("Step must be positive and finite")
 value=(f(x+h)-f(x-h))/(2*h)
 return {"value":value,"method":"central_difference","formal_order":2,"step":h}
def solve_ode_rk4(rhs,t0,y0,t1,steps=1000):
 if not y0 or not 1<=steps<=200000:raise ValueError("Invalid ODE inputs")
 y=list(map(float,y0));h=(t1-t0)/steps;t=t0
 def add(a,b,k):return [x+k*z for x,z in zip(a,b,strict=True)]
 for _ in range(steps):
  k1=list(rhs(t,y));k2=list(rhs(t+h/2,add(y,k1,h/2)));k3=list(rhs(t+h/2,add(y,k2,h/2)));k4=list(rhs(t+h,add(y,k3,h)))
  if any(len(k)!=len(y) for k in (k1,k2,k3,k4)):raise ValueError("ODE dimension mismatch")
  y=[v+h*(a+2*b+2*c+d)/6 for v,a,b,c,d in zip(y,k1,k2,k3,k4,strict=True)];t+=h
  if any(not math.isfinite(v) for v in y):raise ValueError("ODE diverged")
 return {"t":t,"y":y,"method":"classical_RK4","steps":steps}
def solve_heat_1d_explicit(initial,diffusivity,dx,dt,steps,boundary=None):
 if len(initial)<3 or min(diffusivity,dx,dt)<=0 or not 1<=steps<=100000:raise ValueError("Invalid heat solver inputs")
 r=diffusivity*dt/dx**2
 if r>.5:raise ValueError("Unstable FTCS heat scheme: Fourier number must be <= 0.5")
 u=list(map(float,initial));left,right=boundary or (u[0],u[-1])
 for _ in range(steps):
  v=u.copy();v[0]=left;v[-1]=right
  for i in range(1,len(u)-1):v[i]=u[i]+r*(u[i-1]-2*u[i]+u[i+1])
  u=v
 return {"values":u,"fourier_number":r,"method":"1D_explicit_FTCS","steps":steps}
def golden_section_minimize(f,a,b,tolerance=1e-8,max_iter=1000):
 if not a<b or tolerance<=0:raise ValueError("Invalid interval/tolerance")
 phi=(math.sqrt(5)-1)/2;c=b-phi*(b-a);d=a+phi*(b-a);fc=f(c);fd=f(d);n=0
 while b-a>tolerance and n<max_iter:
  if fc<fd:b,d,fd=d,c,fc;c=b-phi*(b-a);fc=f(c)
  else:a,c,fc=c,d,fd;d=a+phi*(b-a);fd=f(d)
  n+=1
 x=(a+b)/2
 return {"x":x,"value":f(x),"iterations":n,"converged":b-a<=tolerance}
def matrix_multiply(a,b):
 if not a or not b or len(a[0])!=len(b) or any(len(r)!=len(a[0]) for r in a) or any(len(r)!=len(b[0]) for r in b):raise ValueError("Invalid matrix dimensions")
 return [[sum(a[i][k]*b[k][j] for k in range(len(b))) for j in range(len(b[0]))] for i in range(len(a))]
def propagate_uncertainty_monte_carlo(f,means,stddevs,samples=10000,seed=42):
 if set(means)!=set(stddevs) or not 100<=samples<=1000000 or any(v<0 or not math.isfinite(v) for v in stddevs.values()):raise ValueError("Invalid uncertainty inputs")
 rng=random.Random(seed);out=sorted(float(f({k:rng.gauss(means[k],stddevs[k]) for k in means})) for _ in range(samples))
 if any(not math.isfinite(x) for x in out):raise ValueError("Non-finite model output")
 mean=sum(out)/samples;sd=math.sqrt(sum((x-mean)**2 for x in out)/(samples-1))
 return {"mean":mean,"standard_deviation":sd,"p05":out[int(.05*(samples-1))],"p50":out[samples//2],"p95":out[int(.95*(samples-1))],"samples":samples,"seed":seed,"method":"Monte_Carlo"}
def sensitivity_central(f,parameters,relative_step=1e-5):
 result={}
 for key,value in parameters.items():
  h=max(abs(value)*relative_step,relative_step);p=dict(parameters);m=dict(parameters);p[key]=value+h;m[key]=value-h
  result[key]=(f(p)-f(m))/(2*h)
 return {"baseline":f(parameters),"sensitivities":result,"method":"central_finite_difference"}
def reproducibility_manifest(algorithm_id,parameters,software_version,source_ids=None):
 data={"algorithm_id":algorithm_id,"parameters":parameters,"software_version":software_version,"source_ids":source_ids or []}
 raw=json.dumps(data,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
 return data|{"sha256":hashlib.sha256(raw).hexdigest()}
METHODS=[
 {"id":"NUM-INT-001","name":"Trapezoidal integration","status":"executable","test":"test_integration_and_differentiation"},
 {"id":"NUM-DIFF-001","name":"Central differentiation","status":"executable","test":"test_integration_and_differentiation"},
 {"id":"NUM-ODE-001","name":"RK4 ODE solver","status":"executable","test":"test_rk4_ode"},
 {"id":"NUM-PDE-001","name":"Explicit 1D heat solver","status":"executable","test":"test_heat_pde_stability"},
 {"id":"NUM-OPT-001","name":"Golden-section minimisation","status":"executable","test":"test_optimisation_and_matrix"},
 {"id":"NUM-MAT-001","name":"Dense matrix multiplication","status":"executable","test":"test_optimisation_and_matrix"},
 {"id":"VAL-UNC-001","name":"Monte Carlo uncertainty","status":"executable","test":"test_uncertainty_sensitivity_and_manifest"},
 {"id":"VAL-SENS-001","name":"Finite difference sensitivity","status":"executable","test":"test_uncertainty_sensitivity_and_manifest"},
 {"id":"GGE-RISK-001","name":"Sharpe ratio","status":"executable","algorithm_id":"GGE-RISK-001","implementation":"app.services.quantitative_risk.sharpe_ratio","test":"tests/test_quantitative_risk.py::test_sharpe_uses_period_excess_returns_and_sample_volatility"},
 {"id":"GGE-RISK-002","name":"Sortino ratio","status":"executable","algorithm_id":"GGE-RISK-002","implementation":"app.services.quantitative_risk.sortino_ratio","test":"tests/test_quantitative_risk.py::test_sortino_downside_deviation_uses_all_observations"},
 {"id":"GGE-RISK-003","name":"Maximum drawdown","status":"executable","algorithm_id":"GGE-RISK-003","implementation":"app.services.quantitative_risk.maximum_drawdown","test":"tests/test_quantitative_risk.py::test_maximum_drawdown_includes_initial_wealth_peak"},
 {"id":"GGE-RISK-004","name":"Historical value at risk","status":"executable","algorithm_id":"GGE-RISK-004","implementation":"app.services.quantitative_risk.historical_var","test":"tests/test_quantitative_risk.py::test_historical_var_uses_linear_empirical_quantile"},
 {"id":"GGE-RISK-005","name":"Historical expected shortfall","status":"executable","algorithm_id":"GGE-RISK-005","implementation":"app.services.quantitative_risk.expected_shortfall","test":"tests/test_quantitative_risk.py::test_expected_shortfall_uses_fractional_tail_weight"},
 {"id":"GGE-RISK-006","name":"Benchmark beta","status":"executable","algorithm_id":"GGE-RISK-006","implementation":"app.services.quantitative_risk.beta","test":"tests/test_quantitative_risk.py::test_beta_known_linear_relationship"},
 {"id":"THM-DIV-001","name":"Gauss divergence theorem","status":"reference_only"},
 {"id":"THM-STK-001","name":"Stokes theorem","status":"reference_only"},
 {"id":"THM-BUCK-001","name":"Buckingham Pi theorem","status":"reference_only"}]
def method_registry():return {"methods":METHODS,"executable":sum(x["status"]=="executable" for x in METHODS),"reference_only":sum(x["status"]=="reference_only" for x in METHODS)}
