; Provisional independent 1.1 installation. To upgrade 1.0 in place,
; reuse its AppId, installation scope and directory before release.
[Setup]
LicenseFile=..\LICENSE
AppId=MagmaViscoLab.Desktop.1.1
AppName=MagmaViscoLab
AppVersion=1.1
AppVerName=MagmaViscoLab 1.1
AppPublisher=Gabriele Lanzafame
DefaultDirName={localappdata}\Programs\MagmaViscoLab 1.1
DefaultGroupName=MagmaViscoLab 1.1
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=output
OutputBaseFilename=MagmaViscoLab_1.1_Setup
SetupIconFile=MagmaViscoLab.ico
UninstallDisplayIcon={app}\MagmaViscoLab.exe
UninstallDisplayName=MagmaViscoLab 1.1
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
VersionInfoVersion=1.1.0.0
VersionInfoProductVersion=1.1.0.0
VersionInfoProductTextVersion=1.1

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Additional icons:"; Flags: unchecked

[Files]
Source: "..\LICENSE"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\THIRD_PARTY_LICENSES.txt"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\licenses\*"; DestDir: "{app}\licenses"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "..\dist\MagmaViscoLab\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\MagmaViscoLab 1.1"; Filename: "{app}\MagmaViscoLab.exe"; WorkingDir: "{app}"
Name: "{autodesktop}\MagmaViscoLab 1.1"; Filename: "{app}\MagmaViscoLab.exe"; WorkingDir: "{app}"; Tasks: desktopicon

[Run]
Filename: "{app}\MagmaViscoLab.exe"; Description: "Launch MagmaViscoLab 1.1"; Flags: nowait postinstall skipifsilent
