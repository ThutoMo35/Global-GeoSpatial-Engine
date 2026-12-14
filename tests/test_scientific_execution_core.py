import math
import pytest
from app.services import scientific_core as sc
from app.services.data_connectors import connector_catalogue,fetch_provider_data
from app.services.research_readers import read_research_file

def test_units_and_dimension_check():
 assert sc.convert_units(1000,"m","km")["value"]==1
 with pytest.raises(ValueError):sc.convert_units(1,"m","s")

def test_safe_expression_evaluation():
 assert sc.evaluate_expression("sqrt(x*x)+sin(pi/2)",{"x":3})==pytest.approx(4)
 with pytest.raises(ValueError):sc.evaluate_expression('__import__("os").system("id")',{})

def test_integration_and_differentiation():
 assert sc.integrate_trapezoid(lambda x:x*x,0,1,10000)["value"]==pytest.approx(1/3,abs=1e-8)
 assert sc.differentiate_central(math.sin,.4)["value"]==pytest.approx(math.cos(.4),rel=1e-8)

def test_rk4_ode():
 assert sc.solve_ode_rk4(lambda t,y:[y[0]],0,[1],1,100)["y"][0]==pytest.approx(math.e,rel=1e-8)

def test_heat_pde_stability():
 assert sc.solve_heat_1d_explicit([0,1,0],1,.1,.002,10)["fourier_number"]==pytest.approx(.2)
 with pytest.raises(ValueError):sc.solve_heat_1d_explicit([0,1,0],1,.1,.01,10)

def test_optimisation_and_matrix():
 assert sc.golden_section_minimize(lambda x:(x-2)**2,-5,8)["x"]==pytest.approx(2,abs=1e-6)
 assert sc.matrix_multiply([[1,2],[3,4]],[[2,0],[1,2]])==[[4,4],[10,8]]

def test_uncertainty_sensitivity_and_manifest():
 f=lambda p:p["a"]+2*p["b"]
 a=sc.propagate_uncertainty_monte_carlo(f,{"a":1,"b":2},{"a":.1,"b":.2},1000,12)
 assert a==sc.propagate_uncertainty_monte_carlo(f,{"a":1,"b":2},{"a":.1,"b":.2},1000,12)
 assert sc.sensitivity_central(lambda p:p["x"]**2,{"x":3})["sensitivities"]["x"]==pytest.approx(6,rel=1e-6)
 assert sc.reproducibility_manifest("id",{"x":1},"0.7")["sha256"]==sc.reproducibility_manifest("id",{"x":1},"0.7")["sha256"]

def test_method_registry_executable_and_reference():
 x=sc.method_registry()
 assert x["executable"]>=8 and x["reference_only"]>=3

def test_provider_rights_fail_closed():
 assert {x["domain"] for x in connector_catalogue()["connectors"]}=={"land","marine","atmosphere"}
 with pytest.raises(PermissionError):fetch_provider_data("open-meteo-forecast",{"latitude":-24,"longitude":25},purpose="commercial")
 with pytest.raises(PermissionError):fetch_provider_data("gbif-occurrences",{"scientificName":"Acacia"},purpose="commercial")
 with pytest.raises(ValueError):fetch_provider_data("https://invalid.example",{})

def test_native_csv_geojson_readers(tmp_path):
 csv=tmp_path/"a.csv";csv.write_text("name,value\\nA,4\\n")
 assert read_research_file(str(csv))["records"][0]["value"]=="4"
 geo=tmp_path/"a.geojson";geo.write_text('{"type":"FeatureCollection","features":[{"type":"Feature","geometry":null,"properties":{}}]}')
 assert read_research_file(str(geo))["count"]==1
