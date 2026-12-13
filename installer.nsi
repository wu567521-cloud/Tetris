!include "MUI2.nsh"

Name "Tetris Mutant"
OutFile "C:\Users\CSDD168\Desktop\python專題\Tetris\dist\Tetris-Mutant-Setup.exe"
InstallDir "$LOCALAPPDATA\Tetris Mutant"
InstallDirRegKey HKCU "Software\Tetris Mutant" "InstallDir"
RequestExecutionLevel user

!define MUI_ABORTWARNING
!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "English"

Section "MainSection" SEC01
  SetOutPath "$INSTDIR"
  File "C:\Users\CSDD168\Desktop\python專題\Tetris\dist\Tetris Mutant.exe"

  WriteRegStr HKCU "Software\Tetris Mutant" "InstallDir" "$INSTDIR"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\Tetris Mutant" "DisplayName" "Tetris Mutant"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\Tetris Mutant" "DisplayIcon" "$INSTDIR\Tetris Mutant.exe"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\Tetris Mutant" "UninstallString" '"$INSTDIR\Uninstall.exe"'
  WriteRegDWORD HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\Tetris Mutant" "NoModify" 1
  WriteRegDWORD HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\Tetris Mutant" "NoRepair" 1

  CreateDirectory "$SMPROGRAMS\Tetris Mutant"
  CreateShortCut "$SMPROGRAMS\Tetris Mutant\Tetris Mutant.lnk" "$INSTDIR\Tetris Mutant.exe"
  CreateShortCut "$SMPROGRAMS\Tetris Mutant\Uninstall Tetris Mutant.lnk" "$INSTDIR\Uninstall.exe"
  CreateShortCut "$DESKTOP\Tetris Mutant.lnk" "$INSTDIR\Tetris Mutant.exe"
  WriteUninstaller "$INSTDIR\Uninstall.exe"
SectionEnd

Section "Uninstall"
  Delete "$INSTDIR\Tetris Mutant.exe"
  Delete "$INSTDIR\Uninstall.exe"
  RMDir "$INSTDIR"
  Delete "$SMPROGRAMS\Tetris Mutant\Tetris Mutant.lnk"
  Delete "$SMPROGRAMS\Tetris Mutant\Uninstall Tetris Mutant.lnk"
  RMDir "$SMPROGRAMS\Tetris Mutant"
  Delete "$DESKTOP\Tetris Mutant.lnk"
  DeleteRegKey HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\Tetris Mutant"
  DeleteRegKey HKCU "Software\Tetris Mutant"
SectionEnd
