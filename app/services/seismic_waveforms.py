"""Optional waveform-file analysis using ObsPy without retaining raw uploads."""
from __future__ import annotations

from io import BytesIO
from typing import Any


def analyse_waveform_bytes(content: bytes, filename: str) -> dict[str, Any]:
    if not content:
        raise ValueError("Waveform file is empty")
    if len(content) > 50 * 1024 * 1024:
        raise ValueError("Waveform upload exceeds the 50 MiB limit")
    allowed = (".mseed", ".miniseed", ".ms", ".sac", ".sgy", ".segy")
    if not filename.lower().endswith(allowed):
        raise ValueError("Supported waveform extensions: MiniSEED, SAC and SEG-Y")
    try:
        from obspy import read
    except ImportError as exc:
        raise RuntimeError("Waveform analysis requires the optional 'seismic' extra (ObsPy).") from exc

    try:
        stream = read(BytesIO(content), format=None)
    except Exception as exc:
        raise ValueError(f"Waveform parser rejected the file: {type(exc).__name__}") from exc
    traces = []
    for trace in stream:
        data = trace.data
        if len(data) == 0:
            continue
        # ObsPy data are counts unless instrument response has been removed.
        values = data.astype("float64", copy=False)
        peak = float(abs(values).max())
        rms = float((float((values * values).mean())) ** 0.5)
        trace_result = {
            "network": trace.stats.get("network", ""),
            "station": trace.stats.get("station", ""),
            "location": trace.stats.get("location", ""),
            "channel": trace.stats.get("channel", ""),
            "start_time": trace.stats.starttime.isoformat(),
            "end_time": trace.stats.endtime.isoformat(),
            "sampling_rate_hz": float(trace.stats.sampling_rate),
            "sample_count": int(trace.stats.npts),
            "duration_seconds": float(trace.stats.npts / trace.stats.sampling_rate),
            "peak_absolute_amplitude_counts": peak,
            "rms_amplitude_counts": rms,
            "peak_to_peak_counts": float(values.max() - values.min()),
            "mean_counts": float(values.mean()),
            "standard_deviation_counts": float(values.std()),
            "units_notice": "Raw counts unless instrument response correction and calibration metadata are applied.",
        }
        traces.append(trace_result)
    if not traces:
        raise ValueError("No non-empty seismic traces were found")
    return {
        "status":"waveform_file_analysed",
        "filename":filename,
        "bytes_received":len(content),
        "format":"ObsPy auto-detected",
        "trace_count":len(traces),
        "traces":traces,
        "raw_waveform_retained":False,
        "notice":"This is basic trace QC and amplitude summarisation, not a validated earthquake detector, phase picker, magnitude solution or ground-motion product.",
    }
