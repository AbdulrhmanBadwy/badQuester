#define AppName "badQuester"
#define AppGuid "{76E829A2-6FB4-4B3C-B8E7-B512D7D1E6C0}"
#ifndef AppVersion
  #define AppVersion "3.2.0"
#endif

[Setup]
AppId={#StringChange(AppGuid, "{", "{{")}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher=AbdulrhmanBadwy
VersionInfoVersion={#AppVersion}.0
DefaultDirName={localappdata}\Programs\badQuester
DefaultGroupName=badQuester
DisableProgramGroupPage=yes
DisableWelcomePage=no
UsePreviousAppDir=yes
UsePreviousTasks=yes
CloseApplications=force
CloseApplicationsFilter=*.exe
AppMutex=AbdulrhmanBadwy.badQuester.Mutex
RestartApplications=no
PrivilegesRequired=lowest
OutputDir=..\dist\installer
OutputBaseFilename=badQuester-setup-{#AppVersion}
SetupIconFile=..\assets\icons\badquester.ico
UninstallDisplayIcon={app}\badQuester.exe
WizardStyle=modern
WizardImageFile=generated\wizard-100.bmp,generated\wizard-125.bmp,generated\wizard-150.bmp,generated\wizard-175.bmp,generated\wizard-200.bmp,generated\wizard-225.bmp,generated\wizard-250.bmp
WizardSmallImageFile=generated\small-100.bmp,generated\small-125.bmp,generated\small-150.bmp,generated\small-175.bmp,generated\small-200.bmp,generated\small-225.bmp,generated\small-250.bmp
WizardImageStretch=no
ArchitecturesInstallIn64BitMode=x64compatible

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Additional shortcuts:"; Flags: unchecked

[InstallDelete]
; Clean stale runtime DLLs from older onedir builds (user data lives safely in %APPDATA%\badQuester)
Type: filesandordirs; Name: "{app}\_internal"

[Files]
Source: "..\dist\badQuester\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\badQuester"; Filename: "{app}\badQuester.exe"; AppUserModelID: "AbdulrhmanBadwy.badQuester"
Name: "{autodesktop}\badQuester"; Filename: "{app}\badQuester.exe"; Tasks: desktopicon; AppUserModelID: "AbdulrhmanBadwy.badQuester"

[Messages]
WelcomeLabel1=INSTALL badQuester
WelcomeLabel2=Your personal quest command center.%n%nQuests, XP, streaks and achievements are stored locally in %%APPDATA%%\badQuester.
FinishedHeadingLabel=MISSION READY

[Run]
Filename: "{app}\badQuester.exe"; Description: "Launch badQuester"; Flags: nowait postinstall skipifsilent

#include "neo_theme.iss"
