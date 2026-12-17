import json
import zipfile

import pytest

from app.services import data_connectors
from app.services.data_connectors import connector_catalogue, fetch_provider_data
from app.services.research_readers import read_research_file


def test_connector_catalogue_does_not_claim_live_verification():
    result = connector_catalogue()
    assert {item["status"] for item in result["connectors"]} == {
        "implemented_not_live_verified"
    }


@pytest.mark.parametrize(
    "connector_id,parameters",
    [
        ("open-meteo-forecast", {"latitude": -24.6, "longitude": 25.9}),
        ("open-meteo-marine", {"latitude": -24.6, "longitude": 25.9}),
        ("gbif-occurrences", {"scientificName": "Acacia"}),
        ("nasa-cmr-search", {"short_name": "SRTMGL1"}),
    ],
)
def test_commercial_provider_requests_fail_before_network_access(
    monkeypatch, connector_id, parameters
):
    def unexpected_client(**kwargs):
        pytest.fail("Commercial rights preflight must run before network access")

    monkeypatch.setattr(data_connectors.httpx, "Client", unexpected_client)
    with pytest.raises(PermissionError):
        fetch_provider_data(
            connector_id,
            parameters,
            purpose="commercial",
            declared_licence="CC-BY-4.0",
        )


def test_ambiguous_internal_purpose_is_not_treated_as_noncommercial():
    with pytest.raises(ValueError, match="purpose"):
        fetch_provider_data(
            "open-meteo-forecast",
            {"latitude": -24.6, "longitude": 25.9},
            purpose="internal",
        )


def test_gbif_noncommercial_response_retains_record_level_rights(monkeypatch):
    body = json.dumps(
        {
            "results": [
                {
                    "gbifID": 123,
                    "license": "CC_BY_4_0",
                    "rightsHolder": "Publisher A",
                    "datasetKey": "dataset-a",
                },
                {
                    "gbifID": 456,
                    "license": "CC_BY_NC_4_0",
                    "rightsHolder": "Publisher B",
                    "datasetKey": "dataset-b",
                },
            ]
        }
    ).encode()

    class FakeResponse:
        status_code = 200
        headers = {
            "content-length": str(len(body)),
            "content-type": "application/json",
        }

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def raise_for_status(self):
            return None

        def iter_bytes(self):
            yield body

    class FakeClient:
        def __init__(self, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def stream(self, method, url, params):
            assert method == "GET"
            assert url == data_connectors.CONNECTORS["gbif-occurrences"]["url"]
            return FakeResponse()

    monkeypatch.setattr(data_connectors.httpx, "Client", FakeClient)
    result = fetch_provider_data(
        "gbif-occurrences",
        {"scientificName": "Acacia", "limit": 2},
    )
    rights = result["provenance"]["rights"]
    assert rights["record_count"] == 2
    assert rights["licence_counts"] == {
        "CC_BY_4_0": 1,
        "CC_BY_NC_4_0": 1,
    }
    assert rights["status"] == "record_level_rights_retained_not_independently_verified"
    assert result["provenance"]["operator_declared_licence_verified"] is False
    assert result["provenance"]["rights_gate"] == "noncommercial_policy_preflight_only"


def test_gbif_page_size_and_offset_limits_are_enforced():
    with pytest.raises(ValueError, match="paging"):
        fetch_provider_data(
            "gbif-occurrences",
            {"scientificName": "Acacia", "limit": 301},
        )
    with pytest.raises(ValueError, match="paging"):
        fetch_provider_data(
            "gbif-occurrences",
            {"scientificName": "Acacia", "limit": 300, "offset": 99_800},
        )


def test_provider_response_size_is_bounded(monkeypatch):
    class FakeResponse:
        status_code = 200
        headers = {"content-type": "application/json"}

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def raise_for_status(self):
            return None

        def iter_bytes(self):
            yield b"x" * (data_connectors.MAX_RESPONSE_BYTES + 1)

    class FakeClient:
        def __init__(self, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def stream(self, method, url, params):
            return FakeResponse()

    monkeypatch.setattr(data_connectors.httpx, "Client", FakeClient)
    with pytest.raises(ValueError, match="10 MiB"):
        fetch_provider_data(
            "gbif-occurrences",
            {"scientificName": "Acacia"},
        )


def _zip_file(path, entries):
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for name, content in entries:
            archive.writestr(name, content)


@pytest.mark.parametrize(
    "member",
    [
        "../roads.shp",
        "C:/roads.shp",
        "folder/../roads.shp",
        "folder\\roads.shp",
        "/roads.shp",
    ],
)
def test_shapefile_zip_rejects_traversal_and_absolute_paths(tmp_path, member):
    archive = tmp_path / "unsafe.zip"
    _zip_file(
        archive,
        [
            (member, b"shape"),
            ("roads.shx", b"index"),
            ("roads.dbf", b"attributes"),
        ],
    )
    with pytest.raises(ValueError, match="Unsafe ZIP member path"):
        read_research_file(archive)


def test_shapefile_zip_rejects_high_compression_ratio(tmp_path):
    archive = tmp_path / "compressed.zip"
    _zip_file(
        archive,
        [
            ("roads.shp", b"\x00" * (1024 * 1024)),
            ("roads.shx", b"index"),
            ("roads.dbf", b"attributes"),
        ],
    )
    with pytest.raises(ValueError, match="compression ratio"):
        read_research_file(archive)


def test_shapefile_zip_requires_one_layer_and_sidecars(tmp_path):
    archive = tmp_path / "incomplete.zip"
    _zip_file(archive, [("roads.shp", b"shape")])
    with pytest.raises(ValueError, match="include matching"):
        read_research_file(archive)


def test_shapefile_zip_rejects_symlink_entries(tmp_path):
    archive = tmp_path / "symlink.zip"
    with zipfile.ZipFile(archive, "w") as handle:
        info = zipfile.ZipInfo("roads.shp")
        info.create_system = 3
        info.external_attr = (0o120777 << 16)
        handle.writestr(info, b"target")
        handle.writestr("roads.shx", b"index")
        handle.writestr("roads.dbf", b"attributes")
    with pytest.raises(ValueError, match="symlinks"):
        read_research_file(archive)


def test_research_reader_rejects_invalid_record_limit(tmp_path):
    source = tmp_path / "empty.csv"
    source.write_text("a\n1\n", encoding="utf-8")
    with pytest.raises(ValueError, match="max_records"):
        read_research_file(source, max_records=0)
