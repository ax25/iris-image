; Inno Setup 6.  ISCC /DVersion=1.0.0 instalador\iris.iss
#ifndef Version
  #error Falta /DVersion
#endif
[Setup]
AppId={{6E0B4E9C-51B1-4C39-9A53-7F3C0D6B2A11}
AppName=IRIS IMAGE
AppVersion={#Version}
AppVerName=IRIS IMAGE {#Version}
AppPublisher=EA3GNU
AppPublisherURL=https://github.com/ax25/iris-image
AppSupportURL=https://github.com/ax25/iris-image/issues
VersionInfoVersion={#Version}
DefaultDirName={autopf}\IRIS IMAGE
; sin administrador: se instala para este usuario, y asi se puede actualizar sin preguntar
PrivilegesRequired=lowest
DisableProgramGroupPage=yes
DisableDirPage=auto
DisableReadyPage=yes
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0.17763
LicenseFile=..\LICENSE
SetupIconFile=..\web\iris.ico
UninstallDisplayIcon={app}\IRIS IMAGE.exe
WizardStyle=modern
Compression=lzma2/max
SolidCompression=yes
CloseApplications=force
RestartApplications=no
SetupMutex=iris_image_setup
OutputDir=..\dist
OutputBaseFilename=IRIS-IMAGE-Setup-{#Version}

[Tasks]
Name: desktopicon; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[InstallDelete]
; lo de la version anterior: que no queden mezcladas
Type: filesandordirs; Name: "{app}\_internal"

[Files]
Source: "..\dist\IRIS IMAGE\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\IRIS IMAGE"; Filename: "{app}\IRIS IMAGE.exe"
Name: "{autodesktop}\IRIS IMAGE"; Filename: "{app}\IRIS IMAGE.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\IRIS IMAGE.exe"; Description: "{cm:LaunchProgram,IRIS IMAGE}"; Flags: nowait postinstall skipifsilent
Filename: "{app}\IRIS IMAGE.exe"; Flags: nowait; Check: Reabre

[Code]
function Reabre: Boolean;
begin
  Result := WizardSilent and (ExpandConstant('{param:REABRE|0}') = '1');
end;

{ El programa lanza la actualizacion y se cierra: hay que esperarle }
function InitializeSetup: Boolean;
var
  I: Integer;
begin
  Result := True;
  for I := 1 to 120 do
  begin
    if not CheckForMutexes('iris_image_installed') then Exit;
    if (I = 8) and not WizardSilent then
      if SuppressibleMsgBox('IRIS IMAGE is open. Close it to continue.', mbInformation, MB_OKCANCEL, IDOK) = IDCANCEL then
      begin
        Result := False;
        Exit;
      end;
    Sleep(250);
  end;
  Result := False;
end;
