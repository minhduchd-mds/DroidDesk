#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
command -v gradle >/dev/null || { echo 'Install Gradle 8.9 and put it on PATH (README.md).'; exit 1; }
gradle --version
gradle --no-daemon :app:testDebugUnitTest :app:assembleDebug :app:lintDebug
printf 'APK: app/build/outputs/apk/debug/app-debug.apk\n'
