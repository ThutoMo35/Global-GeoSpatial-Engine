# Hardware compatibility and adaptive execution

## Compatibility model
GGE is designed as a portable web/API application rather than a device-specific executable. Supported host classes include Linux, Windows, macOS, Android-hosted Python environments, containers, virtual machines and cloud instances, subject to Python 3.11+, dependency and OS-driver requirements.

## Separate client and server detection
- Browser capability hints are read locally for responsive presentation: viewport, touch support, online state, reduced-motion preference, logical CPU hint and optional device-memory hint.
- Browser hints are deliberately not uploaded. Browser APIs do not reliably expose full device specifications, drivers, or GPU compute readiness.
- Server/container hardware is detected independently. The protected hardware endpoint reports OS family/architecture, effective CPU count, container-aware memory, disk capacity, optional scientific modules and advisory GPU interfaces.
- No hostname, serial, MAC address, device ID or user files are collected.

## Adaptive resource policy
A conservative profile (compact, balanced, performance) is selected from effective CPU and available memory. The detected profile is cached for the process lifetime and initialized into FastAPI application state as `app.state.hardware_profile` and `app.state.resource_budget`, giving workload adapters one shared budget contract instead of each feature probing hardware independently. The resource budget bounds worker recommendations and caps suggested memory allocation at 25% of detected memory. Linux cgroup CPU/memory limits are respected where available. Missing probes degrade gracefully.

GPU detection is advisory only. Device nodes and installed Python packages do not prove a usable accelerator. Workloads must validate the driver/runtime before enabling GPU execution; CPU processing remains the safe fallback. GGE does not install packages, change drivers, overclock, or reconfigure devices automatically.

## API
- `GET /api/v1/system/capabilities`: public, non-fingerprinting support manifest.
- `GET /api/v1/system/hardware`: detailed server/container profile; requires `X-GGE-Maintenance-Token`.

## Validation boundary
Unit tests cover adaptive tiers/resource bounds, container memory limits, CPU quota fallback and manifest limitations. CI remains the authoritative full test/lint result. Hardware support does not imply every peripheral has a driver: USB, Bluetooth, GNSS, sensors and specialist devices still need compatible OS permissions, drivers and provider adapters.