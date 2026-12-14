"""Geoscience reference equations and transparent screening calculations.

No result here is a site investigation, resource estimate, earthquake forecast,
groundwater availability determination or engineering design. Inputs must be
measured/authoritative, units explicit, and assumptions recorded.
"""
from __future__ import annotations
from math import isfinite, radians, sin, cos, sqrt, pi

FORMULAE = {
 "plate_tectonics": {
  "angular_velocity":"v = Ω × r; magnitude v = |Ω| R cos(latitude) for a rotation pole at the geographic pole; general Euler-pole form uses the cross product.",
  "relative_plate_motion":"v_relative = v_plate_A - v_plate_B",
  "strain_rate":"ε̇ ≈ Δv/L (small-strain, uniform-gradient approximation)",
  "shear_strain_rate":"γ̇ ≈ Δv_t/L",
  "seismic_moment":"M0 = μ A D",
  "moment_magnitude":"Mw = (2/3)[log10(M0) - 9.1] for M0 in N·m (commonly used SI relation; magnitude is dimensionless)",
  "elastic_stress":"σ = C : ε (linear-elastic constitutive relation; C is the stiffness tensor)",
  "heat_conduction":"q = -k∇T",
  "thermal_diffusion":"∂T/∂t = κ∇²T (constant properties, no internal heat source)",
  "isostasy_airy":"ρc hc = ρm hm (idealised local Airy compensation; reference-level formulation required)",
  "coulomb_failure":"τ >= c + μf(σn - p) (effective-stress frictional failure criterion; sign convention and fault orientation matter)",
  "boundary_types":["divergent: extension, commonly ridge/rift formation","convergent: subduction or collision","transform: predominantly lateral shear"],
  "limitations":["Plate motion is a vector field on a sphere; Euler poles and reference frames are required for real velocities.","Seismic magnitude is not a deterministic earthquake prediction; fault geometry, slip and rigidity are uncertain.","Airy isostasy is an idealisation, not a complete lithosphere model."]
 },
 "surface_water": {
  "continuity":"∂h/∂t + ∇·(h u) = r - i - e (shallow-water depth-averaged continuity; h is water depth, r rainfall, i infiltration, e evaporation)",
  "momentum":"∂(h u)/∂t + ∇·(h u⊗u) + gh∇(h+z_b) = friction and other source terms (depth-averaged shallow-water momentum; full closure required)",
  "catchment_balance":"ΔS = P - ET - Q - G_out + G_in (define all terms over same control volume and period)",
  "rational_peak_flow":"Qp = C i A (consistent unit conversion required; small catchments and assumptions only)",
  "manning":"V = (1/n) R_h^(2/3) S_f^(1/2); Q = A V",
  "hydraulic_radius":"R_h = A/P_w",
  "weir":"Q = C_d (2/3) b √(2g) H^(3/2) (rectangular sharp-crested idealisation; coefficient and approach conditions matter)",
  "reservoir_storage":"ΔS = inflow - outflow + direct_precipitation - evaporation - abstraction (integrated over time)",
  "limitations":["Rainfall-runoff coefficients and intensity-duration-frequency data are location-specific.","Manning and weir equations require appropriate geometry, flow regime and calibrated coefficients.","Flood maps require terrain, roughness, boundary conditions and calibration."]
 },
 "groundwater": {
  "darcy_flux":"q = -K∇h",
  "darcy_discharge":"Q = -K A (dh/dl)",
  "average_linear_velocity":"v = |q|/n_e = K i/n_e",
  "transmissivity":"T = K b",
  "confined_storage":"S = S_s b",
  "unconfined_storage":"S ≈ S_y (specific yield approximation)",
  "confined_flow":"S ∂h/∂t = ∇·(T∇h) + R - P (2D aquifer balance; consistent areal recharge/pumping terms)",
  "3d_groundwater":"S_s ∂h/∂t = ∇·(K∇h) + W (homogeneous notation; W source/sink term)",
  "theis":"s = Q/(4πT) W(u), u = r²S/(4Tt) (ideal confined aquifer, fully penetrating well, transient radial flow)",
  "hydraulic_diffusivity":"D = T/S (confined aquifer approximation)",
  "well_specific_capacity":"SC = Q/s (interpret with well loss, partial penetration and time dependence)",
  "limitations":["Darcy flow assumes representative porous-medium continuum and laminar pore-scale flow.","Aquifer anisotropy, heterogeneity, boundaries, leakage and well construction can dominate results.","Theis assumptions are restrictive; do not use for unconfined or complex aquifers without a suitable model."]
 },
 "surface_subsurface_exchange": {
  "head_gradient":"i = Δh/L",
  "seepage_flux":"q_n = -K_n (h_surface - h_groundwater)/L (1D conceptual interface approximation)",
  "groundwater_dependent_ecosystem":"Use measured groundwater level, hydraulic gradient, ecological thresholds and seasonal response; no universal single equation."
 }
}

HYPOTHESES = [
 {"id":"H-GGE-001","name":"Rainfall-recharge lag hypothesis","statement":"In a given hydrogeological unit, groundwater-level response may exhibit a repeatable lagged relationship with effective rainfall after accounting for abstraction and surface-water exchange.","test":"Compare rainfall/recharge proxies with corrected groundwater hydrographs using cross-correlation and a pre-registered lag window; control for pumping and seasonality.","falsification":"No stable out-of-sample lag relationship, or the association disappears after controlling for abstraction and other drivers.","status":"research_hypothesis_not_established_fact"},
 {"id":"H-GGE-002","name":"Catchment connectivity hypothesis","statement":"Changes in wetland, river and floodplain connectivity may explain part of the spatial variation in recharge and dry-season baseflow.","test":"Combine gauge records, water levels, mapped inundation, soil/geology and field tracers; validate on independent seasons/catchments.","falsification":"Connectivity metrics add no predictive skill beyond rainfall, geology and abstraction baselines.","status":"research_hypothesis_not_established_fact"},
 {"id":"H-GGE-003","name":"Structural control hypothesis","statement":"Mapped faults and fracture corridors may locally influence groundwater occurrence and flow direction, with effects dependent on lithology and fault-zone architecture.","test":"Test against borehole logs, geophysics, pumping tests, water chemistry and structural mapping.","falsification":"No reproducible relationship after controlling for lithology, topography and sampling bias.","status":"research_hypothesis_not_established_fact"}
]

def _pos(name, value):
 if isinstance(value,bool) or not isinstance(value,(int,float)) or not isfinite(float(value)) or float(value)<=0:
  raise ValueError(f"{name} must be finite and positive")
 return float(value)

def darcy_flow(hydraulic_conductivity:float, area:float, head_drop:float, flow_length:float,
               effective_porosity:float|None=None, aquifer_thickness:float|None=None)->dict:
 K=_pos("hydraulic_conductivity",hydraulic_conductivity); A=_pos("area",area)
 dh=_pos("head_drop",head_drop); L=_pos("flow_length",flow_length)
 gradient=dh/L; flux=K*gradient; Q=flux*A
 out={"hydraulic_gradient":gradient,"darcy_flux_m_s":flux,"discharge_m3_s":Q,
      "assumption":"1D steady Darcy flow; homogeneous equivalent K; magnitude reported in assumed flow direction."}
 if effective_porosity is not None:
  ne=_pos("effective_porosity",effective_porosity)
  if ne>1: raise ValueError("effective_porosity must be <= 1")
  out["average_linear_velocity_m_s"]=flux/ne
 if aquifer_thickness is not None:
  b=_pos("aquifer_thickness",aquifer_thickness)
  out["transmissivity_m2_s"]=K*b
 return out

def water_balance(precipitation_m3:float, evapotranspiration_m3:float,
                  runoff_out_m3:float, groundwater_out_m3:float=0,
                  groundwater_in_m3:float=0, abstraction_m3:float=0)->dict:
 vals={k:_pos(k,v) if v>0 else (0.0 if v==0 else (_ for _ in ()).throw(ValueError(f"{k} must be >= 0")))
       for k,v in {"precipitation_m3":precipitation_m3,"evapotranspiration_m3":evapotranspiration_m3,
       "runoff_out_m3":runoff_out_m3,"groundwater_out_m3":groundwater_out_m3,
       "groundwater_in_m3":groundwater_in_m3,"abstraction_m3":abstraction_m3}.items()}
 delta=vals["precipitation_m3"]+vals["groundwater_in_m3"]-vals["evapotranspiration_m3"]-vals["runoff_out_m3"]-vals["groundwater_out_m3"]-vals["abstraction_m3"]
 return {"storage_change_m3":delta,"terms_m3":vals,"period":"user-defined common period",
         "warning":"A complete balance may require additional inflows, outflows, storage compartments and uncertainty."}

def tectonic_velocity_from_euler_pole(latitude_deg:float, longitude_deg:float,
                                      pole_latitude_deg:float, pole_longitude_deg:float,
                                      angular_rate_deg_per_myr:float)->dict:
 vals=[latitude_deg,longitude_deg,pole_latitude_deg,pole_longitude_deg,angular_rate_deg_per_myr]
 if any(isinstance(v,bool) or not isinstance(v,(int,float)) or not isfinite(float(v)) for v in vals):
  raise ValueError("Coordinates and angular rate must be finite numbers")
 if not -90<=latitude_deg<=90 or not -90<=pole_latitude_deg<=90 or not -180<=longitude_deg<=180 or not -180<=pole_longitude_deg<=180:
  raise ValueError("Latitude/longitude out of range")
 # Angular distance between site and Euler pole; v = omega R sin(angular_distance).
 lat,lon,plat,plon=map(radians,[latitude_deg,longitude_deg,pole_latitude_deg,pole_longitude_deg])
 cosd=sin(lat)*sin(plat)+cos(lat)*cos(plat)*cos(lon-plon)
 angular_distance=__import__("math").acos(max(-1.0,min(1.0,cosd)))
 omega=abs(angular_rate_deg_per_myr)*pi/180/1_000_000
 speed_m_per_year=omega*6_371_000*sin(angular_distance)*1_000_000
 return {"speed_mm_per_year":speed_m_per_year*1000,
         "angular_distance_deg":angular_distance*180/pi,
         "inputs":{"site_latitude_deg":latitude_deg,"site_longitude_deg":longitude_deg,
          "euler_pole_latitude_deg":pole_latitude_deg,"euler_pole_longitude_deg":pole_longitude_deg,
          "angular_rate_deg_per_myr":angular_rate_deg_per_myr},
         "note":"Speed magnitude only; direction requires the full vector cross product and a stated plate/reference frame."}
