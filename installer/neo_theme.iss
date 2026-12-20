[Code]
const
  NEO_CREAM     = $00F0F7FA;  // #FAF7F0 (Archival Cream) in Windows BGR
  NEO_PAPER     = $00FFFFFF;  // #FFFFFF (High-Contrast Paper)
  NEO_INK       = $000A0A0A;  // #0A0A0A (Primary Ink)
  NEO_YELLOW    = $0000D4FF;  // #FFD400 (Primary Yellow) in BGR
  UNINSTALL_KEY = 'Software\Microsoft\Windows\CurrentVersion\Uninstall\{#AppGuid}_is1';

function PreviousVersion(var V: String): Boolean;
begin
  Result := RegQueryStringValue(HKCU, UNINSTALL_KEY, 'DisplayVersion', V) or
            RegQueryStringValue(HKLM, UNINSTALL_KEY, 'DisplayVersion', V);
end;

procedure NeoRule(Parent: TWinControl; TopPos: Integer);
var
  P: TPanel;
begin
  P := TPanel.Create(WizardForm);
  P.Parent := Parent;
  P.BevelOuter := bvNone;
  P.ParentBackground := False;
  P.Color := NEO_INK;
  P.SetBounds(0, TopPos, Parent.ClientWidth, ScaleY(2));
  P.Anchors := [akLeft, akTop, akRight];
end;

procedure NeoFont(F: TFont; Size: Integer);
begin
  F.Name := 'Segoe UI';
  F.Size := Size;
  F.Color := NEO_INK;
  // System Arabic fallback only: the local Palestine font is not redistributable.
  F.Style := [];
end;

procedure RemoveLegacyShortcut(const LinkPath: String);
var
  Shell, Link: Variant;
  Target: String;
begin
  if not FileExists(LinkPath) then
    Exit;
  try
    Shell := CreateOleObject('WScript.Shell');
    Link := Shell.CreateShortcut(LinkPath);
    Target := Link.TargetPath;
    // Only remove this exact legacy link when it targets this installation.
    // Never resolve names with wildcards, remove directories, or touch saves.
    if CompareText(ExpandFileName(Target),
      ExpandFileName(ExpandConstant('{app}\badQuester.exe'))) = 0 then
      DeleteFile(LinkPath);
  except
    Log('Legacy shortcut could not be verified; leaving it untouched.');
  end;
end;

procedure CurStepChanged(CurStep: TSetupStep);
begin
  if CurStep = ssPostInstall then
  begin
    RemoveLegacyShortcut(ExpandConstant('{autoprograms}\badQuester.lnk'));
    RemoveLegacyShortcut(ExpandConstant('{autodesktop}\badQuester.lnk'));
  end;
end;

procedure InitializeWizard;
var
  Prev: String;
begin
  // Arabic.isl owns RTL layout. Do not flip controls or artwork a second time.
  WizardForm.Color := NEO_CREAM;
  WizardForm.WelcomePage.Color := NEO_CREAM;
  WizardForm.FinishedPage.Color := NEO_CREAM;
  WizardForm.InnerPage.Color := NEO_CREAM;
  WizardForm.MainPanel.Color := NEO_PAPER;

  NeoFont(WizardForm.WelcomeLabel1.Font, 16);
  NeoFont(WizardForm.WelcomeLabel2.Font, 9);
  NeoFont(WizardForm.FinishedHeadingLabel.Font, 16);
  NeoFont(WizardForm.FinishedLabel.Font, 9);
  NeoFont(WizardForm.PageNameLabel.Font, 10);
  NeoFont(WizardForm.PageDescriptionLabel.Font, 9);

  WizardForm.Bevel.Visible := False;
  WizardForm.Bevel1.Visible := False;
  NeoRule(WizardForm.InnerPage, WizardForm.Bevel1.Top);
  NeoRule(WizardForm, WizardForm.Bevel.Top);

  if PreviousVersion(Prev) then
  if ActiveLanguage = 'english' then
  begin
    WizardForm.WelcomeLabel1.Caption := 'Update badQuester';
    WizardForm.WelcomeLabel2.Caption :=
      'Update from ' + Prev + ' to {#AppVersion}. Your quests and progress will be preserved.';
    WizardForm.FinishedHeadingLabel.Caption := 'Update complete';
  end
  else
  begin
    WizardForm.WelcomeLabel1.Caption := 'تحديث المتخاذل';
    WizardForm.WelcomeLabel2.Caption :=
      'تحديث الإصدار ' + Prev + ' إلى {#AppVersion}.' + #13#10#13#10 +
      'ستبقى مهامك وخبراتك وسلاسل إنجازك محفوظة في %APPDATA%\badQuester.';
    WizardForm.FinishedHeadingLabel.Caption := 'اكتمل التحديث';
  end;
end;
