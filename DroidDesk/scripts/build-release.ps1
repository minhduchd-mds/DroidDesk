# DroidDesk - build ban phat hanh (release) da ky bang khoa rieng.
# Chay trong PowerShell:  powershell -ExecutionPolicy Bypass -File scripts\build-release.ps1
# - Lan dau: tao khoa ky o DroidDesk-MXUI\signing\droiddesk-release.jks (keytool hoi mat khau).
# - Moi lan: hoi mat khau (an), build + test, chep APK ra DroidDesk-MXUI\DroidDesk-v<phien ban>.apk.
# Mat khau chi nam trong bien moi truong cua lan chay nay, khong ghi ra tep.
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot                     # ...\DroidDesk-v0.22.5-src\DroidDesk
$out = (Resolve-Path (Join-Path $root '..\..')).Path         # ...\DroidDesk-MXUI
$signDir = Join-Path $out 'signing'
$keystore = Join-Path $signDir 'droiddesk-release.jks'

if (-not $env:JAVA_HOME -or -not (Test-Path (Join-Path $env:JAVA_HOME 'bin\keytool.exe'))) { $env:JAVA_HOME = 'C:\Program Files\Java\jdk-17' }
$keytool = Join-Path $env:JAVA_HOME 'bin\keytool.exe'
$gradle = Get-ChildItem (Join-Path $env:USERPROFILE '.gradle\wrapper\dists\gradle-8.14.3-all') -Recurse -Filter 'gradle.bat' | Select-Object -First 1
if (-not $gradle) { throw 'Khong thay Gradle 8.14.3 trong %USERPROFILE%\.gradle\wrapper\dists' }
$buildTools = Get-ChildItem (Join-Path $env:LOCALAPPDATA 'Android\Sdk\build-tools') | Sort-Object Name -Descending | Select-Object -First 1
$apksigner = Join-Path $buildTools.FullName 'apksigner.bat'

if (-not (Test-Path $keystore)) {
    Write-Host 'Chua co khoa ky. Tao khoa moi (RSA 4096, CN=DroidDesk). Hay dat mat khau manh va GHI LAI.' -ForegroundColor Yellow
    New-Item -ItemType Directory -Force $signDir | Out-Null
    & $keytool -genkeypair -v -keystore $keystore -storetype PKCS12 -alias droiddesk -keyalg RSA -keysize 4096 -validity 10000 -dname 'CN=DroidDesk'
    if ($LASTEXITCODE -ne 0) { throw 'Tao khoa that bai.' }
    Write-Host "Da tao khoa: $keystore  -> SAO LUU sang o khac / USB. Mat khoa = khong cai de duoc ban sau." -ForegroundColor Yellow
}

$secure = Read-Host 'Mat khau khoa ky' -AsSecureString
$bstr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure)
try {
    $env:DROIDDESK_KEYSTORE = $keystore
    $env:DROIDDESK_STORE_PASSWORD = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($bstr)
    Push-Location $root
    try { & $gradle.FullName --no-daemon :app:testDebugUnitTest :app:assembleRelease } finally { Pop-Location }
    if ($LASTEXITCODE -ne 0) { throw 'Build that bai (sai mat khau hoac test loi). Xem thong bao phia tren.' }
} finally {
    [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($bstr)
    Remove-Item Env:DROIDDESK_STORE_PASSWORD -ErrorAction SilentlyContinue
    Remove-Item Env:DROIDDESK_KEYSTORE -ErrorAction SilentlyContinue
}

$apk = Join-Path $root 'app\build\outputs\apk\release\app-release.apk'
if (-not (Test-Path $apk)) { throw 'Khong thay APK da ky. Kiem tra mat khau khoa.' }
$version = (Select-String -Path (Join-Path $root 'app\build.gradle.kts') -Pattern 'versionName = "(.+)"').Matches[0].Groups[1].Value
$dest = Join-Path $out "DroidDesk-v$version.apk"
Copy-Item $apk $dest -Force
& $apksigner verify --print-certs $dest
if ($LASTEXITCODE -ne 0) { throw 'APK khong qua kiem tra chu ky.' }
Write-Host ''
Write-Host "APK: $dest" -ForegroundColor Green
Write-Host ("SHA-256 APK: " + (Get-FileHash $dest -Algorithm SHA256).Hash.ToLower())
