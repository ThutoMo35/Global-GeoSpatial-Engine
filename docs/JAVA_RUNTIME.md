# Optional Java Runtime

Copyright © 2026 ACM Studios Botswana. All Rights Reserved.

Java is optional. The core GGE API, spatial helpers and Python-based services do not require a JRE. A JRE may support selected Java-based GIS, ETL and research tools, but each application must be individually selected, licensed and tested.

Eclipse Temurin 25 is a current LTS distribution. Prefer a supported JRE package rather than a JDK when only runtime execution is needed. Check platform and architecture support before installation.

- Termux: run pkg update then pkg search openjdk; install only a package actually offered by configured repositories. Package names and architecture support vary.
- Debian/Ubuntu: install a supported openjdk-*-jre-headless package available in the OS repositories.
- Windows/macOS: use an official Eclipse Temurin JRE distribution.

Verify with java -version. GGE exposes read-only status and does not install Java automatically. Do not execute untrusted JARs. Pin/checksum packages, monitor updates, use least privilege and isolate third-party JVM tools.
