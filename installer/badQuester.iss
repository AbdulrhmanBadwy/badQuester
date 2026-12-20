#define AppName "المتخاذل"
#define AppGuid "{76E829A2-6FB4-4B3C-B8E7-B512D7D1E6C0}"
#ifndef AppVersion
  #define AppVersion "3.4.0"
#endif
#ifndef BundleDir
  #define BundleDir "..\dist\badQuester"
#endif
#ifdef IncludeLocalPalestine
  #if GetEnv("CI") != "" || GetEnv("GITHUB_ACTIONS") != ""
    #error Private Palestine font bundles are never permitted in CI.
  #endif
  #if !FileExists(SourcePath + "..\assets\fonts\Palestine-Regular.otf")
    #error Private build requires assets/fonts/Palestine-Regular.otf.
  #endif
#endif

[Setup]
AppId={#StringChange(AppGuid, "{", "{{")}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher=AbdulrhmanBadwy
VersionInfoVersion={#AppVersion}.0
DefaultDirName={localappdata}\Programs\badQuester
DefaultGroupName={#AppName}
DisableProgramGroupPage=yes
DisableWelcomePage=no
UsePreviousAppDir=yes
UsePreviousTasks=yes
CloseApplications=force
CloseApplicationsFilter=badQuester.exe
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

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"
Name: "arabic"; MessagesFile: "compiler:Languages\Arabic.isl"

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Additional shortcuts:"; Flags: unchecked; Languages: english
Name: "desktopicon"; Languages: arabic; Description: "إنشاء اختصار على سطح المكتب"; GroupDescription: "اختصارات إضافية:"; Flags: unchecked

[Files]
; Only the three bundled Stitch faces are included in public packages.
Source: "{#BundleDir}\*"; DestDir: "{app}"; Excludes: "Palestine-Regular.otf,*.otf,*.ttc,*.woff,*.woff2"; Flags: ignoreversion recursesubdirs createallsubdirs
#ifdef IncludeLocalPalestine
; Explicit private opt-in: only this author-supplied source, never system fonts.
Source: "..\assets\fonts\Palestine-Regular.otf"; DestDir: "{app}\_internal\assets\fonts"; Flags: ignoreversion
#endif

[Icons]
Name: "{autoprograms}\{#AppName}"; Filename: "{app}\badQuester.exe"; AppUserModelID: "AbdulrhmanBadwy.badQuester"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\badQuester.exe"; Tasks: desktopicon; AppUserModelID: "AbdulrhmanBadwy.badQuester"

[Messages]
arabic.SetupWindowTitle=تثبيت المتخاذل
arabic.UninstallAppFullTitle=إزالة المتخاذل
arabic.WelcomeLabel1=تثبيت المتخاذل
arabic.WelcomeLabel2=مركز مهامك الشخصي.%n%nتُحفظ مهامك وخبراتك وسلاسل إنجازك محليًا في %%APPDATA%%\badQuester.
arabic.FinishedHeadingLabel=المتخاذل جاهز
arabic.FinishedLabel=اكتمل تثبيت المتخاذل. يمكنك الآن بدء مهامك.
arabic.ConfirmUninstall=هل تريد إزالة المتخاذل ومكوناته؟ ستبقى بياناتك الشخصية محفوظة.
arabic.UninstalledAll=تمت إزالة المتخاذل. لم تُحذف بياناتك الشخصية.

[Run]
Filename: "{app}\badQuester.exe"; Description: "Launch badQuester"; Flags: nowait postinstall skipifsilent; Languages: english
Filename: "{app}\badQuester.exe"; Description: "تشغيل المتخاذل"; Languages: arabic; Flags: nowait postinstall skipifsilent

#include "neo_theme.iss"
