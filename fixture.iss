; Inert test. No payload, install target, shortcuts or uninstaller.
#if GetSHA256OfFile(SourcePath + "Anamorph-EULA.txt") != "@DIGEST@"
  #error Missing or mismatched installer agreement
#endif

[Setup]
AppName=Offline wizard check
AppVersion=Fixture
PrivilegesRequired=lowest
CreateAppDir=no
Uninstallable=no
UsePreviousAppDir=no
DisableWelcomePage=yes
DisableProgramGroupPage=yes
DisableReadyPage=no
DisableStartupPrompt=yes
OutputBaseFilename=Check
WizardStyle=modern
LicenseFile={#SourcePath}Anamorph-EULA.txt

[Code]
function InitializeSetup(): Boolean;
begin
  Result := not WizardSilent;
  if not Result then
    Log('An interactive licence decision is required.');
end;

procedure CancelButtonClick(CurPageID: Integer; var Cancel, Confirm: Boolean);
begin
  Confirm := False;
  Cancel := True;
end;

procedure CurPageChanged(CurPageID: Integer);
begin
  if CurPageID = wpWelcome then
  begin
    { InitializeWizard calls SetCurPage(wpWelcome) even with the panel disabled. }
    Log('OBS:init-welcome');
    Exit;
  end;
  if CurPageID = wpLicense then
  begin
    Log('OBS:page');
    if Pos('ANAMORPH-TEST-ONLY', WizardForm.LicenseMemo.Lines.Text) > 0 then
      Log('OBS:text');
    if (not WizardForm.LicenseAcceptedRadio.Checked) and (not WizardForm.NextButton.Enabled) then
      Log('OBS:initial-closed');
    { BM_CLICK is sent only to the built-in controls of THIS wizard. }
    SendMessage(WizardForm.LicenseAcceptedRadio.Handle, $00F5, 0, 0);
    if WizardForm.LicenseAcceptedRadio.Checked and WizardForm.NextButton.Enabled then
      Log('OBS:accept-enabled');
    SendMessage(WizardForm.LicenseNotAcceptedRadio.Handle, $00F5, 0, 0);
    if (not WizardForm.LicenseAcceptedRadio.Checked) and (not WizardForm.NextButton.Enabled) then
      Log('OBS:decline-closed');
    if ExpandConstant('{param:TrialCase|Cancel}') = 'Advance' then
    begin
      SendMessage(WizardForm.LicenseAcceptedRadio.Handle, $00F5, 0, 0);
      Log('OBS:second-accept');
      PostMessage(WizardForm.NextButton.Handle, $00F5, 0, 0);
      Exit;
    end;
  end
  else if CurPageID = wpReady then
    Log('OBS:ready')
  else
    Log('OBS:other-page');
  PostMessage(WizardForm.Handle, $0010, 0, 0);
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
begin
  Log('OBS:unexpected-install');
  Result := 'Fixture never installs.';
end;
