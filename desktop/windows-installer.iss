; Instalador do Thonkytype para Windows (Inno Setup 6).
; Compilar a partir da raiz do repositório, depois do PyInstaller:
;   ISCC.exe /DAppVersion=1.0.0 desktop\windows-installer.iss
; Instala só para o usuário atual (sem pedir administrador).

#ifndef AppVersion
  #error Passe a versão: ISCC /DAppVersion=x.y.z
#endif

[Setup]
AppId={{8C1F3F5E-6C2B-4C51-9B7E-3D3A8E1C1A11}
AppName=Thonkytype
AppVersion={#AppVersion}
AppPublisher=Renan Leitão
AppPublisherURL=https://github.com/Lobbyboya/thonkytype
AppSupportURL=https://github.com/Lobbyboya/thonkytype/issues
DefaultDirName={autopf}\Thonkytype
DisableProgramGroupPage=yes
DisableDirPage=auto
PrivilegesRequired=lowest
OutputDir=..\dist
OutputBaseFilename=Thonkytype-{#AppVersion}-windows-x64-setup
SetupIconFile=..\assets\icon.ico
UninstallDisplayIcon={app}\Thonkytype.exe
UninstallDisplayName=Thonkytype
LicenseFile=..\LICENSE
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
CloseApplications=force

[Languages]
Name: "brazilianportuguese"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
Source: "..\dist\Thonkytype\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\Thonkytype"; Filename: "{app}\Thonkytype.exe"
Name: "{autodesktop}\Thonkytype"; Filename: "{app}\Thonkytype.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\Thonkytype.exe"; Description: "{cm:LaunchProgram,Thonkytype}"; Flags: nowait postinstall skipifsilent

[UninstallRun]
; Fecha o Thonkytype (ele fica na bandeja) antes de apagar os arquivos.
Filename: "{sys}\taskkill.exe"; Parameters: "/F /IM Thonkytype.exe"; Flags: runhidden; RunOnceId: "FecharThonkytype"

[Registry]
; Se o usuário ligou "Iniciar com o sistema", a desinstalação desfaz isso.
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: none; ValueName: "Thonkytype"; Flags: uninsdeletevalue dontcreatekey
