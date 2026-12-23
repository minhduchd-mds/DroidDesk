#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
kotlinc app/src/main/java/com/droiddesk/workspace/ValidationRules.kt app/src/test/java/com/droiddesk/workspace/ValidationRulesChecks.kt -include-runtime -d "$work/rules.jar"
java -jar "$work/rules.jar"
