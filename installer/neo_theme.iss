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

procedure NeoFont(F: TFont; Size: Integer; Bold: Boolean);
begin
  F.Name := 'Segoe UI';
  F.Size := Size;
  F.Color := NEO_INK;
  if Bold then
    F.Style := [fsBold]
  else
    F.Style := [];
end;

procedure InitializeWizard;
var
  Prev: String;
begin
  WizardForm.Color := NEO_CREAM;
  WizardForm.WelcomePage.Color := NEO_CREAM;
  WizardForm.FinishedPage.Color := NEO_CREAM;
  WizardForm.InnerPage.Color := NEO_CREAM;
  WizardForm.MainPanel.Color := NEO_PAPER;

  NeoFont(WizardForm.WelcomeLabel1.Font, 16, True);
  NeoFont(WizardForm.WelcomeLabel2.Font, 9, False);
  NeoFont(WizardForm.FinishedHeadingLabel.Font, 16, True);
  NeoFont(WizardForm.FinishedLabel.Font, 9, False);
  NeoFont(WizardForm.PageNameLabel.Font, 10, True);
  NeoFont(WizardForm.PageDescriptionLabel.Font, 9, False);

  WizardForm.Bevel.Visible := False;
  WizardForm.Bevel1.Visible := False;
  NeoRule(WizardForm.InnerPage, WizardForm.Bevel1.Top);
  NeoRule(WizardForm, WizardForm.Bevel.Top);

  if PreviousVersion(Prev) then
  begin
    WizardForm.WelcomeLabel1.Caption := 'UPDATE badQuester';
    WizardForm.WelcomeLabel2.Caption :=
      'Upgrading v' + Prev + ' -> v{#AppVersion}.' + #13#10#13#10 +
      'Your quests, XP, streaks and achievements in %APPDATA%\badQuester are preserved.';
    WizardForm.FinishedHeadingLabel.Caption := 'UPDATE COMPLETE';
  end;
end;
