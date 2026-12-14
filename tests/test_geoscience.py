import pytest
from app.services.geoscience import FORMULAE,HYPOTHESES,darcy_flow,water_balance,tectonic_velocity_from_euler_pole

def test_formula_catalogue_covers_tectonics_surface_and_groundwater():
 assert "plate_tectonics" in FORMULAE and "surface_water" in FORMULAE
 assert "groundwater" in FORMULAE and "surface_subsurface_exchange" in FORMULAE
 assert len(HYPOTHESES)>=3
 assert all(x["status"]=="research_hypothesis_not_established_fact" for x in HYPOTHESES)

def test_darcy_flow_known_result():
 out=darcy_flow(hydraulic_conductivity=1e-4,area=10,head_drop=2,flow_length=100,effective_porosity=.2,aquifer_thickness=20)
 assert out["hydraulic_gradient"]==pytest.approx(.02)
 assert out["darcy_flux_m_s"]==pytest.approx(2e-6)
 assert out["discharge_m3_s"]==pytest.approx(2e-5)
 assert out["average_linear_velocity_m_s"]==pytest.approx(1e-5)
 assert out["transmissivity_m2_s"]==pytest.approx(.002)

def test_water_balance():
 out=water_balance(precipitation_m3=1000,evapotranspiration_m3=300,runoff_out_m3=200,groundwater_in_m3=50,abstraction_m3=25)
 assert out["storage_change_m3"]==pytest.approx(525)

def test_water_balance_rejects_negative():
 with pytest.raises(ValueError): water_balance(precipitation_m3=-1,evapotranspiration_m3=0,runoff_out_m3=0)

def test_euler_pole_speed_is_zero_at_pole():
 out=tectonic_velocity_from_euler_pole(0,0,0,0,1)
 assert out["speed_mm_per_year"]==pytest.approx(0)

def test_euler_pole_speed_equator_quarter_earth():
 out=tectonic_velocity_from_euler_pole(0,90,0,0,1)
 assert out["speed_mm_per_year"]==pytest.approx(111.2,rel=.01)
