"""Native, bounded research readers. Heavy scientific readers are optional extras."""
from __future__ import annotations

import csv
import json
import shutil
import stat
import tempfile
import zipfile
from pathlib import Path, PurePosixPath, PureWindowsPath

MAX_BYTES = 500 * 1024 * 1024
MAX_ARCHIVE_MEMBER_BYTES = 250 * 1024 * 1024
MAX_ARCHIVE_COMPRESSION_RATIO = 200


def _validated_shapefile_members(archive: zipfile.ZipFile) -> list[zipfile.ZipInfo]:
    entries = archive.infolist()
    if not entries or len(entries) > 1000:
        raise ValueError("Archive must contain between 1 and 1000 entries")

    names: set[str] = set()
    total_uncompressed = 0
    shapefiles: list[zipfile.ZipInfo] = []

    for item in entries:
        raw_name = item.filename
        if not raw_name or "\\" in raw_name or "\x00" in raw_name:
            raise ValueError("Unsafe ZIP member path")

        normalized = raw_name[:-1] if item.is_dir() and raw_name.endswith("/") else raw_name
        parts = normalized.split("/")
        if (
            not normalized
            or normalized.startswith("/")
            or PurePosixPath(normalized).is_absolute()
            or PureWindowsPath(normalized).drive
            or any(part in {"", ".", ".."} for part in parts)
        ):
            raise ValueError("Unsafe ZIP member path")

        folded = normalized.casefold()
        if folded in names:
            raise ValueError("ZIP member paths must be unique, including case variants")
        names.add(folded)

        unix_mode = item.external_attr >> 16
        file_type = stat.S_IFMT(unix_mode)
        if stat.S_ISLNK(unix_mode) or file_type not in {
            0, stat.S_IFREG, stat.S_IFDIR
        }:
            raise ValueError("ZIP symlinks and special files are not accepted")
        if item.flag_bits & 0x1:
            raise ValueError("Encrypted ZIP members are not accepted")

        if item.is_dir():
            continue
        if item.file_size > MAX_ARCHIVE_MEMBER_BYTES:
            raise ValueError("ZIP member exceeds the 250 MiB per-file limit")
        total_uncompressed += item.file_size
        if total_uncompressed > MAX_BYTES:
            raise ValueError("ZIP expanded size exceeds the 500 MiB limit")
        if item.file_size and item.compress_size == 0:
            raise ValueError("Invalid ZIP compression metadata")
        if item.compress_size and item.file_size / item.compress_size > MAX_ARCHIVE_COMPRESSION_RATIO:
            raise ValueError("ZIP compression ratio exceeds the safety limit")

        if PurePosixPath(normalized).suffix.lower() == ".shp":
            shapefiles.append(item)

    if len(shapefiles) != 1:
        raise ValueError("ZIP archive must contain exactly one shapefile")
    shp_path = PurePosixPath(shapefiles[0].filename)
    base = str(shp_path.with_suffix("")).casefold()
    required = {base + ".shx", base + ".dbf"}
    if not required.issubset(names):
        raise ValueError("Shapefile archive must include matching .shx and .dbf files")

    return entries


def _extract_zip_safely(archive: zipfile.ZipFile, entries: list[zipfile.ZipInfo], folder: str) -> None:
    root = Path(folder).resolve()
    actual_total = 0
    for item in entries:
        if item.is_dir():
            continue
        relative = PurePosixPath(item.filename)
        target = root.joinpath(*relative.parts)
        if not target.resolve().is_relative_to(root):
            raise ValueError("ZIP member escapes the temporary extraction directory")
        target.parent.mkdir(parents=True, exist_ok=True)

        actual_member = 0
        with archive.open(item, "r") as source, target.open("xb") as destination:
            while True:
                chunk = source.read(1024 * 1024)
                if not chunk:
                    break
                actual_member += len(chunk)
                actual_total += len(chunk)
                if actual_member > MAX_ARCHIVE_MEMBER_BYTES or actual_total > MAX_BYTES:
                    raise ValueError("ZIP expanded data exceeds the configured safety limit")
                destination.write(chunk)

        if actual_member != item.file_size:
            raise ValueError("ZIP member size does not match its directory metadata")


def read_research_file(path, max_records=100000):
    p = Path(path)
    ext = p.suffix.lower()
    if (
        isinstance(max_records, bool)
        or not isinstance(max_records, int)
        or not 1 <= max_records <= 100000
    ):
        raise ValueError("max_records must be between 1 and 100000")
    if not p.is_file() or p.stat().st_size > MAX_BYTES:
        raise ValueError("Missing file or exceeds 500 MiB")

    if ext in {".csv", ".tsv"}:
        with p.open(newline="", encoding="utf-8-sig") as handle:
            reader = csv.DictReader(handle, delimiter="\t" if ext == ".tsv" else ",")
            rows = []
            for index, row in enumerate(reader):
                if index >= max_records:
                    raise ValueError("Record limit exceeded")
                rows.append(row)
        return {
            "format": ext[1:],
            "columns": reader.fieldnames or [],
            "records": rows,
            "count": len(rows),
        }

    if ext in {".json", ".geojson"}:
        data = json.loads(p.read_text(encoding="utf-8"))
        if ext == ".geojson":
            if not isinstance(data, dict):
                raise ValueError("GeoJSON root must be an object")
            if data.get("type") == "FeatureCollection":
                features = data.get("features", [])
                if not isinstance(features, list):
                    raise ValueError("GeoJSON features must be an array")
                return {
                    "format": "geojson",
                    "records": features[:max_records],
                    "count": min(len(features), max_records),
                    "crs": data.get("crs"),
                }
            if data.get("type") == "Feature":
                return {"format": "geojson", "records": [data], "count": 1}
            raise ValueError("Unsupported GeoJSON object")
        return {"format": "json", "data": data}

    if ext == ".pdf":
        try:
            from pypdf import PdfReader
        except ImportError as exc:
            raise RuntimeError("Install research-pdf extra: pypdf") from exc
        reader = PdfReader(str(p), strict=True)
        return {
            "format": "pdf",
            "pages": [page.extract_text() or "" for page in reader.pages[:max_records]],
            "page_count": len(reader.pages),
        }

    if ext in {".nc", ".netcdf"}:
        try:
            import xarray as xr
        except ImportError as exc:
            raise RuntimeError("Install research-netcdf extra: xarray and netCDF4") from exc
        with xr.open_dataset(p) as dataset:
            return {
                "format": "netcdf",
                "variables": list(dataset.data_vars),
                "dimensions": dict(dataset.sizes),
                "attributes": dict(dataset.attrs),
            }

    if ext in {".tif", ".tiff"}:
        try:
            import rasterio
        except ImportError as exc:
            raise RuntimeError("Install research-raster extra: rasterio") from exc
        with rasterio.open(p) as dataset:
            return {
                "format": "geotiff",
                "crs": str(dataset.crs) if dataset.crs else None,
                "bounds": list(dataset.bounds),
                "width": dataset.width,
                "height": dataset.height,
                "bands": dataset.count,
                "dtypes": list(dataset.dtypes),
                "nodata": dataset.nodata,
            }

    if ext == ".zip":
        try:
            with zipfile.ZipFile(p) as archive:
                entries = _validated_shapefile_members(archive)
                with tempfile.TemporaryDirectory(prefix="gge-research-") as folder:
                    _extract_zip_safely(archive, entries, folder)
                    shapefiles = [
                        candidate
                        for candidate in Path(folder).rglob("*")
                        if candidate.is_file() and candidate.suffix.lower() == ".shp"
                    ]
                    if len(shapefiles) != 1:
                        raise ValueError("ZIP archive must contain exactly one shapefile")
                    try:
                        import geopandas as gpd
                    except ImportError as exc:
                        raise RuntimeError(
                            "Install research-vector extra: geopandas and pyogrio"
                        ) from exc
                    frame = gpd.read_file(shapefiles[0], rows=max_records)
                    return {
                        "format": "shapefile_archive",
                        "crs": str(frame.crs) if frame.crs else None,
                        "geometry_types": sorted(str(value) for value in frame.geom_type.unique()),
                        "columns": list(frame.columns),
                        "count": len(frame),
                        "preview": json.loads(frame.head(100).to_json()),
                    }
        except zipfile.BadZipFile as exc:
            raise ValueError("Invalid ZIP archive") from exc

    if ext in {".gpkg", ".shp"}:
        try:
            import geopandas as gpd
        except ImportError as exc:
            raise RuntimeError("Install research-vector extra: geopandas and pyogrio") from exc
        frame = gpd.read_file(p, rows=max_records)
        return {
            "format": "geopackage" if ext == ".gpkg" else "shapefile",
            "crs": str(frame.crs) if frame.crs else None,
            "geometry_types": sorted(str(value) for value in frame.geom_type.unique()),
            "columns": list(frame.columns),
            "count": len(frame),
            "preview": json.loads(frame.head(100).to_json()),
        }

    if ext in {".xlsx", ".xls"}:
        try:
            import pandas as pd
        except ImportError as exc:
            raise RuntimeError(
                "Install research-spreadsheet extra: pandas and openpyxl/xlrd"
            ) from exc
        frame = pd.read_excel(p, nrows=max_records)
        return {
            "format": "spreadsheet",
            "columns": list(frame.columns.astype(str)),
            "records": frame.where(frame.notna(), None).to_dict("records"),
            "count": len(frame),
        }

    raise ValueError("No native reader registered for " + ext)
