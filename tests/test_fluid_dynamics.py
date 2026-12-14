import pytest
from app.services.fluid_dynamics import FORMULAE, dimensionless_groups, divergence_2d

def test_navier_stokes_formula_catalogue_has_core_conservation_laws():
 assert "∂u/∂t" in FORMULAE["incompressible_navier_stokes"]["equation"]
 assert "∇ · u = 0" in FORMULAE["incompressible_continuity"]["equation"]
 assert "∂ρ/∂t" in FORMULAE["compressible_continuity"]["equation"]
 assert "boundary_conditions" in FORMULAE and "limitations" in FORMULAE

def test_dimensionless_groups_known_values():
 out=dimensionless_groups(density=1000,velocity=2,length=0.5,dynamic_viscosity=0.001)
 assert out["groups"]["Re"]==pytest.approx(1_000_000)
 assert out["groups"]["Fr"]==pytest.approx(2/(9.80665*0.5)**0.5)

def test_dimensionless_optional_groups_and_pair_validation():
 out=dimensionless_groups(density=1000,velocity=2,length=.5,dynamic_viscosity=.001,
  surface_tension=.072,thermal_conductivity=.6,specific_heat=4180)
 assert out["groups"]["We"]>0 and out["groups"]["Pe_heat"]>0
 with pytest.raises(ValueError):
  dimensionless_groups(density=1000,velocity=2,length=.5,dynamic_viscosity=.001,thermal_conductivity=.6)

@pytest.mark.parametrize("kwargs",[
 {"density":0,"velocity":1,"length":1,"dynamic_viscosity":1},
 {"density":1,"velocity":float("nan"),"length":1,"dynamic_viscosity":1},
 {"density":1,"velocity":1,"length":1,"dynamic_viscosity":-1},
])
def test_dimensionless_rejects_invalid_values(kwargs):
 with pytest.raises(ValueError): dimensionless_groups(**kwargs)

def test_divergence_zero_for_uniform_flow():
 u=[[2.0]*4 for _ in range(4)]; v=[[1.0]*4 for _ in range(4)]
 out=divergence_2d(u,v,1,1)
 assert out["max_absolute_divergence_s-1"]==0
 assert out["interior_points"]==4

def test_divergence_detects_nonzero_divergence():
 u=[[float(j) for j in range(4)] for _ in range(4)]
 v=[[0.0]*4 for _ in range(4)]
 assert divergence_2d(u,v,1,1)["mean_absolute_divergence_s-1"]==pytest.approx(1)

def test_divergence_rejects_ragged_and_nonfinite_fields():
 with pytest.raises(ValueError): divergence_2d([[1,2,3],[1,2]],[[1,2,3],[1,2]],1,1)
 with pytest.raises(ValueError): divergence_2d([[1,2,3]]*3,[[1,float("inf"),3]]*3,1,1)
