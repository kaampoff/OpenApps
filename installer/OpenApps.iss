#ifndef MyAppVersion
  #define MyAppVersion "1.4"
#endif

#define MyAppName "OpenApps"
#define MyAppExeName "OpenApps.exe"

[Setup]
AppId={{8E2A4C6D-4F21-4B8E-9A3D-9D3F2A1C7E11}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
DefaultDirName={localappdata}\Programs\{#MyAppName}
DefaultGroupName={#MyAppName}
PrivilegesRequired=admin
CloseApplications=yes
OutputDir=Output
OutputBaseFilename=OpenAppsSetup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern

#if FileExists("..\src\resources\app.ico")
SetupIconFile=..\src\resources\app.ico
#endif

[Dirs]
Name: "{app}\config"

[Languages]
Name: "russian"; MessagesFile: "compiler:Languages\Russian.isl"

[Tasks]
Name: "desktopicon"; Description: "Создать ярлык на рабочем столе"; GroupDescription: "Ярлыки:"
Name: "autostart"; Description: "Автозапуск с Windows (без UAC)"; GroupDescription: "Автозапуск:"

[Files]
Source: "..\dist\OpenApps\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Запустить {#MyAppName}"; Flags: nowait postinstall
Filename: "schtasks.exe"; Parameters: "/Create /F /TN ""OpenApps"" /TR """"{app}\{#MyAppExeName}"""" /SC ONLOGON /RL HIGHEST"; Flags: runhidden; Tasks: autostart

[UninstallRun]
Filename: "schtasks.exe"; Parameters: "/Delete /TN ""OpenApps"" /F"; Flags: runhidden