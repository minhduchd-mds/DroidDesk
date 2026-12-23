$ErrorActionPreference = 'Stop'
Set-Location (Split-Path -Parent $PSScriptRoot)
if (-not (Get-Command gradle -ErrorAction SilentlyContinue)) { throw 'Install Gradle 8.9 and add its bin directory to PATH (see README.md).' }
& gradle --version
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
& gradle --no-daemon :app:testDebugUnitTest :app:assembleDebug :app:lintDebug
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
Write-Host 'APK: app/build/outputs/apk/debug/app-debug.apk'
