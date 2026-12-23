; DroidDesk Windows installer (per-user, no admin rights needed)
Unicode true
SetCompressor /SOLID lzma
RequestExecutionLevel user
ManifestDPIAware true

!define APPNAME "DroidDesk"
!define APPVER "0.22.0"
!define REGKEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\DroidDesk"

Name "${APPNAME}"
OutFile "/tmp/inst/out/DroidDesk-Setup-${APPVER}.exe"
InstallDir "$LOCALAPPDATA\Programs\DroidDesk"
InstallDirRegKey HKCU "Software\DroidDesk" "InstallDir"
BrandingText "DroidDesk ${APPVER}"

VIProductVersion "0.20.0.0"
VIAddVersionKey "ProductName" "DroidDesk"
VIAddVersionKey "FileDescription" "DroidDesk Setup"
VIAddVersionKey "FileVersion" "${APPVER}"
VIAddVersionKey "ProductVersion" "${APPVER}"
VIAddVersionKey "LegalCopyright" "DroidDesk"

!include "MUI2.nsh"
!define MUI_ICON "/tmp/inst/stage/DroidDesk.ico"
!define MUI_UNICON "/tmp/inst/stage/DroidDesk.ico"
!define MUI_WELCOMEFINISHPAGE_BITMAP "/tmp/inst/build/wizard.bmp"
!define MUI_UNWELCOMEFINISHPAGE_BITMAP "/tmp/inst/build/wizard.bmp"
!define MUI_HEADERIMAGE
!define MUI_HEADERIMAGE_RIGHT
!define MUI_HEADERIMAGE_BITMAP "/tmp/inst/build/header.bmp"
!define MUI_ABORTWARNING

!define MUI_WELCOMEPAGE_TITLE "Cài đặt DroidDesk"
!define MUI_WELCOMEPAGE_TEXT "Biến điện thoại Android thành máy tính để bàn, hiển thị ngay trên màn hình Windows.$\r$\n$\r$\nBộ cài đã có sẵn mọi thứ cần dùng (Python, ADB, DroidDesk Engine). Không cần quyền quản trị, không cài thêm gì khác.$\r$\n$\r$\nBấm Tiếp để tiếp tục."
!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
!define MUI_FINISHPAGE_TITLE "Đã cài xong DroidDesk"
!define MUI_FINISHPAGE_TEXT "Cắm điện thoại bằng cáp USB (đã bật Gỡ lỗi USB). DroidDesk sẽ tự mở Desktop Android."
!define MUI_FINISHPAGE_RUN
!define MUI_FINISHPAGE_RUN_TEXT "Mở DroidDesk ngay"
!define MUI_FINISHPAGE_RUN_FUNCTION LaunchApp
!insertmacro MUI_PAGE_FINISH

!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES

!insertmacro MUI_LANGUAGE "Vietnamese"

Function LaunchApp
  ExecShell "" "$INSTDIR\runtime\pythonw.exe" '"$INSTDIR\app\DroidDesk.pyw"'
FunctionEnd

Section "DroidDesk" SecMain
  SectionIn RO
  ; DroidDesk đang chạy thì Windows khoá tệp Python: nhắc đóng trước khi thay tệp.
  retry_running:
  ClearErrors
  IfFileExists "$INSTDIR\runtime\python312.dll" 0 not_running
  Rename "$INSTDIR\runtime\python312.dll" "$INSTDIR\runtime\python312.dll.old"
  IfErrors 0 not_running
  MessageBox MB_RETRYCANCEL|MB_ICONEXCLAMATION "DroidDesk đang chạy.$\r$\nHãy đóng cửa sổ DroidDesk và Desktop Android, rồi bấm Retry." IDRETRY retry_running
  Abort
  not_running:
  ; Stop a running copy's adb server before files are replaced.
  IfFileExists "$INSTDIR\app\tools\adb.exe" 0 +2
    nsExec::Exec '"$INSTDIR\app\tools\adb.exe" kill-server'
  RMDir /r "$INSTDIR\app"
  RMDir /r "$INSTDIR\runtime"
  SetOutPath "$INSTDIR"
  File "/tmp/inst/stage/DroidDesk.ico"
  File "/tmp/inst/stage/THIRD-PARTY.txt"
  File /r "/tmp/inst/stage/runtime"
  File /r "/tmp/inst/stage/app"

  SetOutPath "$INSTDIR\app"
  CreateShortCut "$DESKTOP\DroidDesk.lnk" "$INSTDIR\runtime\pythonw.exe" '"$INSTDIR\app\DroidDesk.pyw"' "$INSTDIR\DroidDesk.ico" 0 SW_SHOWNORMAL "" "DroidDesk - Desktop Android trên máy tính"
  CreateDirectory "$SMPROGRAMS\DroidDesk"
  CreateShortCut "$SMPROGRAMS\DroidDesk\DroidDesk.lnk" "$INSTDIR\runtime\pythonw.exe" '"$INSTDIR\app\DroidDesk.pyw"' "$INSTDIR\DroidDesk.ico" 0 SW_SHOWNORMAL "" "DroidDesk - Desktop Android trên máy tính"
  CreateShortCut "$SMPROGRAMS\DroidDesk\Gỡ cài đặt DroidDesk.lnk" "$INSTDIR\Uninstall.exe"

  WriteUninstaller "$INSTDIR\Uninstall.exe"
  WriteRegStr HKCU "Software\DroidDesk" "InstallDir" "$INSTDIR"
  WriteRegStr HKCU "${REGKEY}" "DisplayName" "DroidDesk"
  WriteRegStr HKCU "${REGKEY}" "DisplayVersion" "${APPVER}"
  WriteRegStr HKCU "${REGKEY}" "Publisher" "DroidDesk"
  WriteRegStr HKCU "${REGKEY}" "DisplayIcon" "$INSTDIR\DroidDesk.ico"
  WriteRegStr HKCU "${REGKEY}" "InstallLocation" "$INSTDIR"
  WriteRegStr HKCU "${REGKEY}" "UninstallString" '"$INSTDIR\Uninstall.exe"'
  WriteRegStr HKCU "${REGKEY}" "QuietUninstallString" '"$INSTDIR\Uninstall.exe" /S'
  WriteRegDWORD HKCU "${REGKEY}" "NoModify" 1
  WriteRegDWORD HKCU "${REGKEY}" "NoRepair" 1
  WriteRegDWORD HKCU "${REGKEY}" "EstimatedSize" 72000
SectionEnd

Section "Uninstall"
  IfFileExists "$INSTDIR\app\tools\adb.exe" 0 +2
    nsExec::Exec '"$INSTDIR\app\tools\adb.exe" kill-server'
  Delete "$DESKTOP\DroidDesk.lnk"
  RMDir /r "$SMPROGRAMS\DroidDesk"
  RMDir /r "$INSTDIR\app"
  RMDir /r "$INSTDIR\runtime"
  Delete "$INSTDIR\DroidDesk.ico"
  Delete "$INSTDIR\THIRD-PARTY.txt"
  Delete "$INSTDIR\Uninstall.exe"
  RMDir "$INSTDIR"
  DeleteRegKey HKCU "${REGKEY}"
  DeleteRegKey HKCU "Software\DroidDesk"
SectionEnd
