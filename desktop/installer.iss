; CsvDoctor 免管理员安装器脚本（Inno Setup 6）
#define AppName "CsvDoctor"
#define AppVersion "0.3.0"

[Setup]
AppId={{CsvDoctor-0F2A-4C6E-9B31-8A7D2E1F3B44}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher=CsvDoctor
DefaultDirName={localappdata}\CsvDoctor
DefaultGroupName={#AppName}
PrivilegesRequired=lowest
DisableProgramGroupPage=yes
OutputDir=..\dist
OutputBaseFilename=CsvDoctor-Setup-{#AppVersion}
SetupIconFile=icon.ico
Compression=lzma2
SolidCompression=yes
UninstallDisplayIcon={app}\icon.ico
WizardStyle=modern

[Files]
Source: "CsvDoctor.cmd"; DestDir: "{app}"; Flags: ignoreversion
Source: "index.html"; DestDir: "{app}"; Flags: ignoreversion
Source: "icon.ico"; DestDir: "{app}"; Flags: ignoreversion
Source: "icon.png"; DestDir: "{app}"; Flags: ignoreversion
Source: "README.txt"; DestDir: "{app}"; Flags: ignoreversion
Source: "LICENSE.txt"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{autodesktop}\CsvDoctor"; Filename: "{app}\CsvDoctor.cmd"; IconFilename: "{app}\icon.ico"; Comment: "CSV / Excel 数据体检"
Name: "{group}\CsvDoctor"; Filename: "{app}\CsvDoctor.cmd"; IconFilename: "{app}\icon.ico"
Name: "{group}\卸载 CsvDoctor"; Filename: "{uninstallexe}"; IconFilename: "{app}\icon.ico"
