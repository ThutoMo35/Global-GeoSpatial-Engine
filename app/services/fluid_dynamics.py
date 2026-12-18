"""Reference equations and bounded diagnostics for classical fluid mechanics.

This module documents governing equations and computes dimensionless groups.
It is not a CFD solver and must not be used as a substitute for validated
site-specific numerical modelling or engineering review.
"""
from __future__ import annotations
from math import isfinite

FORMULAE = {
 "scope":"Newtonian fluid mechanics; continuum hypothesis; SI units unless stated.",
 "symbols":{"rho":"density (kg/m^3)","u":"velocity vector (m/s)","p":"pressure (Pa)","mu":"dynamic viscosity (Pa.s)","nu":"kinematic viscosity (m^2/s)","g":"gravitational acceleration (m/s^2)","t":"time (s)","T":"temperature (K)","k":"thermal conductivity (W/m.K)","cp":"specific heat capacity (J/kg.K)"},
 "incompressible_continuity":{"equation":"∇ · u = 0","meaning":"Mass conservation for constant-density incompressible flow."},
 "compressible_continuity":{"equation":"∂ρ/∂t + ∇ · (ρu) = 0","meaning":"Conservation of mass for variable-density flow."},
 "incompressible_navier_stokes":{"equation":"ρ[∂u/∂t + (u · ∇)u] = −∇p + ∇ · τ + ρg","newtonian_constant_viscosity":"ρ[∂u/∂t + (u · ∇)u] = −∇p + μ∇²u + ρg","meaning":"Momentum conservation for incompressible Newtonian flow with constant viscosity."},
 "compressible_momentum":{"equation":"∂(ρu)/∂t + ∇ · (ρu ⊗ u) = −∇p + ∇ · τ + ρg","meaning":"Conservative momentum equation; coupled to continuity and an equation of state/energy closure as appropriate."},
 "newtonian_stress":{"equation":"τ = μ[∇u + (∇u)^T] + λ(∇ · u)I","meaning":"Newtonian viscous stress; λ is the second viscosity coefficient."},
 "total_energy":{"equation":"∂(ρE)/∂t + ∇ · [u(ρE+p)] = ∇ · (τ · u) − ∇ · q + ρg · u","meaning":"Total-energy balance; q = −k∇T for Fourier heat conduction. Additional physics may be required."},
 "fourier_heat":{"equation":"q = −k∇T","meaning":"Conductive heat flux."},
 "reynolds":{"equation":"Re = ρUL/μ = UL/ν","meaning":"Inertial-to-viscous force ratio."},
 "froude":{"equation":"Fr = U/√(gL)","meaning":"Inertial-to-gravity ratio, important for free-surface flows."},
 "weber":{"equation":"We = ρU²L/σ","meaning":"Inertial-to-surface-tension ratio; σ is surface tension."},
 "peclet_heat":{"equation":"Pe = UL/α, where α = k/(ρcp)","meaning":"Advective-to-thermal-diffusive transport ratio."},
 "cfl":{"equation":"CFL = UΔt/Δx","meaning":"Advection time-step indicator; allowable value depends on the numerical scheme."},
 "boundary_conditions":["inlet velocity or mass-flow specification","outlet pressure or suitable outflow condition","no-slip/no-penetration at stationary solid walls","symmetry or periodic boundaries where physically justified","initial velocity, pressure and thermodynamic fields"],
 "modelling_checks":["state fluid properties and their temperature/pressure dependence","define geometry, coordinate system, units and reference scales","check mass and momentum conservation","perform mesh and time-step refinement studies","report residuals and independent validation data","choose laminar or turbulence closure based on flow regime and evidence","document boundary/initial conditions and uncertainty"],
 "limitations":["These equations do not by themselves specify a unique solution; geometry, initial conditions, boundary conditions and constitutive/closure models are required.","Turbulent flows generally require validated turbulence modelling or resolved simulation.","Multiphase, non-Newtonian, reactive, porous-media, compressible and non-isothermal cases may need additional constitutive equations.","A formula catalogue and dimensionless calculator are not a validated CFD solver."]
}

def _positive(name: str, value: float) -> float:
    if isinstance(value, bool) or not isinstance(value, (int,float)) or not isfinite(float(value)) or float(value)<=0:
        raise ValueError(f"{name} must be a finite positive number.")
    return float(value)

def dimensionless_groups(*, density:float, velocity:float, length:float,
                          dynamic_viscosity:float, gravity:float=9.80665,
                          surface_tension:float|None=None,
                          thermal_conductivity:float|None=None,
                          specific_heat:float|None=None) -> dict:
    rho=_positive("density",density); u=_positive("velocity",velocity)
    L=_positive("length",length); mu=_positive("dynamic_viscosity",dynamic_viscosity)
    g=_positive("gravity",gravity)
    result={"Re":rho*u*L/mu,"Fr":u/(g*L)**0.5,
            "kinematic_viscosity_m2_s":mu/rho}
    if surface_tension is not None:
        sigma=_positive("surface_tension",surface_tension)
        result["We"]=rho*u*u*L/sigma
    if thermal_conductivity is not None or specific_heat is not None:
        if thermal_conductivity is None or specific_heat is None:
            raise ValueError("thermal_conductivity and specific_heat must be supplied together.")
        k=_positive("thermal_conductivity",thermal_conductivity)
        cp=_positive("specific_heat",specific_heat)
        alpha=k/(rho*cp)
        result["thermal_diffusivity_m2_s"]=alpha
        result["Pe_heat"]=u*L/alpha
    return {"groups":result,"inputs_si":{"density_kg_m3":rho,"velocity_m_s":u,
            "length_m":L,"dynamic_viscosity_pa_s":mu,"gravity_m_s2":g},
            "note":"Dimensionless diagnostics only; not a flow solution or regime certification."}

def divergence_2d(u_x: list[list[float]], u_y: list[list[float]],
                  dx:float, dy:float) -> dict:
    """Central-difference incompressibility diagnostic on a uniform 2D grid."""
    dx=_positive("dx",dx); dy=_positive("dy",dy)
    if not isinstance(u_x,list) or not isinstance(u_y,list) or len(u_x)<3 or len(u_y)<3:
        raise ValueError("velocity fields must be 2D arrays at least 3x3.")
    if len(u_x)!=len(u_y) or any(not isinstance(r,list) for r in u_x+u_y):
        raise ValueError("u_x and u_y must have matching rectangular shapes.")
    cols=len(u_x[0])
    if cols<3 or any(len(r)!=cols for r in u_x+u_y):
        raise ValueError("velocity fields must be rectangular and at least 3x3.")
    if any(isinstance(v,bool) or not isinstance(v,(int,float)) or not isfinite(float(v)) for row in u_x+u_y for v in row):
        raise ValueError("velocity fields must contain only finite numbers.")
    div=[]
    for i in range(1,len(u_x)-1):
        for j in range(1,cols-1):
            div.append((u_x[i][j+1]-u_x[i][j-1])/(2*dx)+(u_y[i+1][j]-u_y[i-1][j])/(2*dy))
    return {"method":"second-order central differences; interior nodes only",
            "interior_points":len(div),"mean_absolute_divergence_s-1":sum(abs(v) for v in div)/len(div),
            "max_absolute_divergence_s-1":max(abs(v) for v in div),
            "interpretation":"For incompressible flow, divergence should approach zero as discretisation and solver errors are controlled.",
            "not_a_solver":True}
