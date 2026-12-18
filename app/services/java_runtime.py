"""Optional Java runtime discovery; never installs or executes arbitrary Java code."""
import shutil, subprocess
def java_runtime_status() -> dict:
    executable=shutil.which("java")
    if not executable:
        return {"available":False,"executable":None,"version":None,"required":False,
                "install_guidance":{"termux":"pkg update && pkg search openjdk; install a supported JRE package if available.","debian_ubuntu":"Install a supported openjdk-*-jre-headless package from your distribution.","windows_macos":"Use an official Eclipse Temurin JRE distribution."},
                "note":"Core GGE Python API does not require Java. Java is optional for selected JVM-based GIS/ETL tools."}
    try:
        result=subprocess.run([executable,"-version"],capture_output=True,text=True,timeout=5,check=False)
        lines=(result.stderr or result.stdout).strip().splitlines()
        return {"available":result.returncode==0,"executable":executable,"version":lines[0] if lines else "version_unreported","required":False,"note":"Runtime detected only; no Java applications or plugins were installed."}
    except (OSError,subprocess.TimeoutExpired):
        return {"available":False,"executable":executable,"version":None,"required":False,"note":"Java version probe failed safely."}
