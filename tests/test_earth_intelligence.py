import pytest
from app.services.earth_intelligence import catalogue, detect_patterns

def test_catalogue_contains_sdg_law_and_aspects():
 result=catalogue()
 ids={p["id"] for p in result["providers"]}
 assert {"unsd_sdg","open_meteo","macrostrat_v2","usgs_water","hydrosheds"} <= ids
 assert any(x["id"]=="air" for x in result["environmental_aspects"])
 assert any(x["id"]=="BW_ENV_ASSESSMENT" for x in result["legislation"])

def test_pattern_engine_detects_spike_without_mutation():
 values=[10.0]*20+[40.0]
 before=list(values)
 result=detect_patterns(values,window=5,z_threshold=2.0)
 assert result["anomaly_indices"]==[20]
 assert values==before
 assert result["observations_modified"] is False

def test_pattern_engine_rejects_short_or_nonfinite_series():
 with pytest.raises(ValueError): detect_patterns([1,2,3])
 with pytest.raises(ValueError): detect_patterns([1,2,3,4,5,6,7,float("nan")])

def test_pattern_engine_rolling_mean_and_cusum():
 result=detect_patterns([1,1,1,1,1,1,5,5,5,5,5,5],window=3)
 assert len(result["rolling_mean"])==10
 assert isinstance(result["cusum_change_signal_indices"],list)

def test_spatial_density_clustering_groups_nearby_points_and_preserves_noise():
 from app.services.earth_intelligence import cluster_spatial_points
 pts=[{"latitude":-24.65,"longitude":25.91},{"latitude":-24.651,"longitude":25.911},
      {"latitude":-24.649,"longitude":25.909},{"latitude":-20.0,"longitude":24.0}]
 result=cluster_spatial_points(pts,epsilon_km=1,min_samples=2)
 assert result["clusters"][0]["count"]==3
 assert result["noise_indices"]==[3]

def test_spatial_clustering_rejects_invalid_coordinates():
 from app.services.earth_intelligence import cluster_spatial_points
 with pytest.raises(ValueError):
  cluster_spatial_points([{"latitude":100,"longitude":0}])
