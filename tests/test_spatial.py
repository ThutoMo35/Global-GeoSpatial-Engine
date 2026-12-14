import pytest

from app.services.spatial import geodesic_distance_m


def test_geodesic_distance_is_positive():
    assert geodesic_distance_m(25.9, -24.6, 26.0, -24.6) > 0


def test_geodesic_distance_rejects_invalid_coordinates():
    with pytest.raises(ValueError):
        geodesic_distance_m(200, 0, 0, 0)
