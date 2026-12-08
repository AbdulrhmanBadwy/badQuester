#define AppName "badQuester"
#define AppVersion "1.1.0"

[Setup]
AppId={{76E829A2-6FB4-4B3C-B8E7-B512D7D1E6C0}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher=AbdulrhmanBadwy
VersionInfoVersion={#AppVersion}.0
DefaultDirName={localappdata}\Programs\badQuester
DefaultGroupName=badQuester
DisableProgramGroupPage=yes
UsePreviousAppDir=yes
UsePreviousTasks=yes
CloseApplications=force
CloseApplicationsFilter=*.exe
RestartApplications=no
PrivilegesRequired=lowest
OutputDir=..\dist\installer
OutputBaseFilename=badQuester-setup-{#AppVersion}
SetupIconFile=..\assets\icons\badquester.ico
UninstallDisplayIcon={app}\badQuester.exe
WizardStyle=modern
ArchitecturesInstallIn64BitMode=x64compatible

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Additional shortcuts:"; Flags: unchecked

[Files]
Source: "..\dist\badQuester.exe"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\badQuester"; Filename: "{app}\badQuester.exe"
Name: "{autodesktop}\badQuester"; Filename: "{app}\badQuester.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\badQuester.exe"; Description: "Launch badQuester"; Flags: nowait postinstall skipifsilent
