#!/usr/bin/env sh
set -eu
if command -v java >/dev/null 2>&1; then
  java -version
else
  echo "Java runtime not found. GGE core does not require Java."
  echo "Termux: pkg update && pkg search openjdk"
  echo "Debian/Ubuntu: install a supported openjdk-*-jre-headless package."
  exit 1
fi
