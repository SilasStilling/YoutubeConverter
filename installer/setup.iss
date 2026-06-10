; Inno Setup script for YouTube Converter.
; Packages the PyInstaller onedir output (dist\YouTube Converter\) — which
; already contains the bundled ffmpeg/ffprobe — into a single installer .exe.
;
; Compile:  iscc installer\setup.iss   (run from the repo root, or via build.ps1)

#define MyAppName "YouTube Converter"
#define MyAppVersion "1.0.0"
#define MyAppPublisher "L7 Consulting"
#define MyAppExeName "YouTube Converter.exe"
#define SrcDir "..\dist\YouTube Converter"

[Setup]
; Stable AppId so upgrades/uninstall track the same product.
AppId={{A3D5E7F1-2B4C-4D6E-8F90-1A2B3C4D5E6F}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
OutputDir=..\dist
OutputBaseFilename=YouTubeConverter-Setup
SetupIconFile=..\assets\app.ico
UninstallDisplayIcon={app}\{#MyAppExeName}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
Source: "{#SrcDir}\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs ignoreversion

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{group}\Uninstall {#MyAppName}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#StringChange(MyAppName, '&', '&&')}}"; Flags: nowait postinstall skipifsilent
