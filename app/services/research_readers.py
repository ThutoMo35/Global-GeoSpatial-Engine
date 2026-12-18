"""Native, bounded research readers. Heavy scientific readers are optional extras."""
from pathlib import Path
import csv,json
MAX_BYTES=500*1024*1024
def read_research_file(path,max_records=100000):
 p=Path(path);ext=p.suffix.lower()
 if not p.is_file() or p.stat().st_size>MAX_BYTES:raise ValueError("Missing file or exceeds 500 MiB")
 if ext in {".csv",".tsv"}:
  with p.open(newline="",encoding="utf-8-sig") as f:
   reader=csv.DictReader(f,delimiter="\t" if ext==".tsv" else ",");rows=[]
   for i,row in enumerate(reader):
    if i>=max_records:raise ValueError("Record limit exceeded")
    rows.append(row)
  return {"format":ext[1:],"columns":reader.fieldnames or [],"records":rows,"count":len(rows)}
 if ext in {".json",".geojson"}:
  data=json.loads(p.read_text(encoding="utf-8"))
  if ext==".geojson":
   if data.get("type")=="FeatureCollection":return {"format":"geojson","records":data.get("features",[])[:max_records],"count":min(len(data.get("features",[])),max_records),"crs":data.get("crs")}
   if data.get("type")=="Feature":return {"format":"geojson","records":[data],"count":1}
   raise ValueError("Unsupported GeoJSON object")
  return {"format":"json","data":data}
 if ext==".pdf":
  try:from pypdf import PdfReader
  except ImportError as e:raise RuntimeError("Install research-pdf extra: pypdf") from e
  r=PdfReader(str(p),strict=True);return {"format":"pdf","pages":[x.extract_text() or "" for x in r.pages[:max_records]],"page_count":len(r.pages)}
 if ext in {".nc",".netcdf"}:
  try:import xarray as xr
  except ImportError as e:raise RuntimeError("Install research-netcdf extra: xarray and netCDF4") from e
  with xr.open_dataset(p) as d:return {"format":"netcdf","variables":list(d.data_vars),"dimensions":dict(d.sizes),"attributes":dict(d.attrs)}
 if ext in {".tif",".tiff"}:
  try:import rasterio
  except ImportError as e:raise RuntimeError("Install research-raster extra: rasterio") from e
  with rasterio.open(p) as d:return {"format":"geotiff","crs":str(d.crs) if d.crs else None,"bounds":list(d.bounds),"width":d.width,"height":d.height,"bands":d.count,"dtypes":list(d.dtypes),"nodata":d.nodata}
 if ext==".zip":
  import zipfile,tempfile
  with zipfile.ZipFile(p) as archive:
   entries=archive.infolist()
   if len(entries)>1000:raise ValueError("Archive contains too many files")
   total=sum(x.file_size for x in entries)
   if total>MAX_BYTES*2:raise ValueError("Expanded archive exceeds safety limit")
   for item in entries:
    name=Path(item.filename)
    if name.is_absolute() or ".." in name.parts or item.is_dir() and name.is_absolute():raise ValueError("Unsafe archive path")
    if (item.external_attr>>16)&0o170000==0o120000:raise ValueError("Archive symlinks are not accepted")
   with tempfile.TemporaryDirectory(prefix="gge-research-") as folder:
    archive.extractall(folder)
    shp=list(Path(folder).rglob("*.shp"))
    if not shp:raise ValueError("ZIP archive contains no shapefile")
    try:import geopandas as gpd
    except ImportError as e:raise RuntimeError("Install research-vector extra: geopandas and pyogrio") from e
    d=gpd.read_file(shp[0],rows=max_records)
    return {"format":"shapefile_archive","crs":str(d.crs) if d.crs else None,"geometry_types":sorted(str(x) for x in d.geom_type.unique()),"columns":list(d.columns),"count":len(d),"preview":json.loads(d.head(100).to_json())}
 if ext in {".gpkg",".shp"}:
  try:import geopandas as gpd
  except ImportError as e:raise RuntimeError("Install research-vector extra: geopandas and pyogrio") from e
  d=gpd.read_file(p,rows=max_records);return {"format":"geopackage" if ext==".gpkg" else "shapefile","crs":str(d.crs) if d.crs else None,"geometry_types":sorted(str(x) for x in d.geom_type.unique()),"columns":list(d.columns),"count":len(d),"preview":json.loads(d.head(100).to_json())}
 if ext in {".xlsx",".xls"}:
  try:import pandas as pd
  except ImportError as e:raise RuntimeError("Install research-spreadsheet extra: pandas and openpyxl/xlrd") from e
  d=pd.read_excel(p,nrows=max_records);return {"format":"spreadsheet","columns":list(d.columns.astype(str)),"records":d.where(d.notna(),None).to_dict("records"),"count":len(d)}
 raise ValueError("No native reader registered for "+ext)
