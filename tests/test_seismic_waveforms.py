import pytest

from app.services.seismic_waveforms import analyse_waveform_bytes


def test_waveform_upload_rejects_empty_content():
    with pytest.raises(ValueError, match="empty"):
        analyse_waveform_bytes(b"", "station.mseed")


def test_waveform_upload_rejects_unsupported_extension():
    with pytest.raises(ValueError, match="Supported waveform extensions"):
        analyse_waveform_bytes(b"not seismic", "notes.txt")


def test_waveform_upload_enforces_size_limit_before_optional_parser():
    with pytest.raises(ValueError, match="50 MiB"):
        analyse_waveform_bytes(b"x" * (50 * 1024 * 1024 + 1), "large.mseed")
