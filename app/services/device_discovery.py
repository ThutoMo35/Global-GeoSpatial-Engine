"""Conservative local device discovery. Does not scan networks or open device streams."""
from __future__ import annotations
import glob
import os
import platform
from datetime import datetime,timezone

def discover_local_devices()->dict:
 found=[]
 system=platform.system().lower()
 if system=="linux":
  for path in sorted(glob.glob("/dev/serial/by-id/*")):
   found.append({"device_id":os.path.basename(path),"kind":"serial_usb","path":path,"discovery":"local_device_filesystem","connection_status":"detected_not_opened"})
  for path in sorted(glob.glob("/dev/ttyUSB*")+glob.glob("/dev/ttyACM*")):
   if not any(item["path"]==path for item in found):
    found.append({"device_id":os.path.basename(path),"kind":"serial_usb","path":path,"discovery":"local_device_filesystem","connection_status":"detected_not_opened"})
  usb=sorted(glob.glob("/sys/bus/usb/devices/*"))
  for path in usb:
   vendor=os.path.join(path,"idVendor"); product=os.path.join(path,"idProduct")
   if os.path.isfile(vendor) and os.path.isfile(product):
    try:
     vid=open(vendor,encoding="ascii").read().strip(); pid=open(product,encoding="ascii").read().strip()
     found.append({"device_id":os.path.basename(path),"kind":"usb","vendor_id":vid,"product_id":pid,"discovery":"linux_sysfs","connection_status":"detected_not_opened"})
    except OSError: continue
 elif system=="windows":
  found.append({"kind":"serial_usb","discovery":"windows_device_enumeration_unavailable_without_optional_driver","connection_status":"not_scanned"})
 elif system=="darwin":
  for path in sorted(glob.glob("/dev/cu.*")):
   found.append({"device_id":os.path.basename(path),"kind":"serial","path":path,"discovery":"local_device_filesystem","connection_status":"detected_not_opened"})
 return {"host_platform":system,"devices":found,"count":len(found),
  "discovered_at":datetime.now(timezone.utc).isoformat(),
  "safety":"Passive local inventory only. No network scanning, pairing, device opening or commands sent.",
  "limitations":["Bluetooth and vendor-specific interfaces are not enumerated.","Windows requires an optional platform device-enumeration adapter.","USB presence does not establish device identity, calibration or trust."]}

def device_connection_policy()->dict:
 return {"supported_next_adapters":["USB/serial environmental probes","GNSS receivers","weather stations","water-level loggers","air-quality monitors","Bluetooth LE sensors via explicit pairing","SensorThings-compatible gateways"],
  "requirements":["explicit device trust/registration","driver allowlist","read-only default","operator approval before pairing or opening a device","bounded sampling rates and payloads","timestamp, units, CRS and calibration metadata","disconnect and emergency stop controls"],
  "network_discovery":"disabled_by_default; use an explicitly configured SensorThings/API endpoint or allowlisted gateway"}
