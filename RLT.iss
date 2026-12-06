[Setup]
AppId=RocksmithLifetimeTracker
AppName=Rocksmith Lifetime Tracker
AppVersion=0.12.6
DefaultDirName={localappdata}\Programs\RocksmithLifetimeTracker
DefaultGroupName=Rocksmith Lifetime Tracker
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=installer-output
OutputBaseFilename=RocksmithLifetimeTracker_Setup
SetupIconFile=rlt.ico
Compression=lzma2
SolidCompression=yes
CloseApplications=yes
RestartApplications=no
UninstallDisplayIcon={app}\RocksmithLifetimeTracker.exe
[Tasks]
Name: desktopicon; Description: "Create a desktop shortcut"; Flags: unchecked
Name: autostart; Description: "Start RLT with Windows"; Flags: unchecked
[Files]
Source: "dist\RocksmithLifetimeTracker\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "installer-deps\RockSniffer\*"; DestDir: "{localappdata}\RocksmithLifetimeTracker\RockSniffer"; Flags: onlyifdoesntexist recursesubdirs createallsubdirs uninsneveruninstall
Source: "installer-deps\dotnet-runtime.exe"; DestDir: "{tmp}"; Flags: deleteafterinstall
Source: "installer-deps\webview2.exe"; DestDir: "{tmp}"; Flags: deleteafterinstall
[Icons]
Name: "{group}\Rocksmith Lifetime Tracker"; Filename: "{app}\RocksmithLifetimeTracker.exe"
Name: "{userdesktop}\Rocksmith Lifetime Tracker"; Filename: "{app}\RocksmithLifetimeTracker.exe"; Tasks: desktopicon
Name: "{userstartup}\Rocksmith Lifetime Tracker"; Filename: "{app}\RocksmithLifetimeTracker.exe"; Tasks: autostart
[Run]
Filename: "{tmp}\webview2.exe"; Parameters: "/silent /install"; StatusMsg: "Installing Microsoft Edge WebView2 Runtime..."; Flags: waituntilterminated; Check: NeedsWebView
Filename: "{tmp}\dotnet-runtime.exe"; Parameters: "/install /quiet /norestart"; StatusMsg: "Installing Microsoft .NET 8 runtime..."; Verb: runas; Flags: shellexec waituntilterminated; Check: NeedsRuntime
Filename: "{app}\RocksmithLifetimeTracker.exe"; Description: "Launch Rocksmith Lifetime Tracker"; Flags: nowait postinstall skipifsilent
Filename: "{app}\RocksmithLifetimeTracker.exe"; Flags: nowait skipifnotsilent; Check: IsRLTUpdate
[Code]
function NeedsWebView: Boolean;
var V: String;
begin
  Result := True;
  if RegQueryStringValue(HKLM32, 'SOFTWARE\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}', 'pv', V) then
    if (V <> '') and (V <> '0.0.0.0') then Result := False;
  if RegQueryStringValue(HKCU, 'SOFTWARE\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}', 'pv', V) then
    if (V <> '') and (V <> '0.0.0.0') then Result := False;
end;
function IsRLTUpdate: Boolean;
begin
  Result := ExpandConstant('{param:RLTUPDATE|0}') = '1';
end;
function NeedsRuntime: Boolean;
var Names: TArrayOfString; I: Integer;
begin
  Result := True;
  if RegGetValueNames(HKLM64, 'SOFTWARE\dotnet\Setup\InstalledVersions\x64\sharedfx\Microsoft.NETCore.App', Names) then
    for I := 0 to GetArrayLength(Names)-1 do
      if Pos('8.0.', Names[I]) = 1 then Result := False;
end;
