; -- installer.iss --
; Creates icon in the Programs folder of the Start Menu and creates a desktop icon.

; Read from the bundled asset so local-disk staging retains the shared identity.
#define IdentityFile FileOpen("dist\HyRAM\assets\windows_app_id.txt")
#define WindowsAppId Trim(FileRead(IdentityFile))
#expr FileClose(IdentityFile)
#if WindowsAppId == ""
    #error "The bundled Windows application identity must not be empty"
#endif

[Setup]
WizardStyle=modern
ArchitecturesInstallIn64BitMode=x64compatible
AppName=HyRAM+
AppVersion=7.0.0
AppCopyright=Copyright 2015-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).\n
AppPublisher=Sandia National Laboratories
AppPublisherURL=https://hyram.sandia.gov/
SignTool=Yubikey $f
UninstallDisplayName=HyRAM+

WizardSmallImageFile=icon55.bmp
WizardImageFile=icon410x797.bmp
WizardSizePercent=140, 120

DefaultDirName={autopf}\Sandia National Laboratories\HyRAM
UsePreviousAppDir=yes
DisableDirPage=auto
LicenseFile=license_win.rtf
AllowNoIcons=yes

DefaultGroupName=Sandia National Laboratories\HyRAM
DisableProgramGroupPage=auto

UninstallDisplayIcon={app}\HyRAM.exe
Compression=lzma2
SolidCompression=yes
OutputDir=installer
SetupIconFile=icon.ico

[Files]
Source: "dist\HyRAM\*"; DestDir: "{app}"; Excludes: "*.pyc"; Flags: ignoreversion recursesubdirs;
; Source: "MyProg.chm"; DestDir: "{app}"
; Source: "Readme.txt"; DestDir: "{app}"; Flags: isreadme

[Icons]
Name: "{group}\HyRAM"; Filename: "{app}\HyRAM.exe"; WorkingDir: "{app}"; IconFilename: "{app}\assets\logo\icon.ico"; IconIndex: 0; AppUserModelID: "{#WindowsAppId}"
Name: "{autodesktop}\HyRAM"; Filename: "{app}\HyRAM.exe"; WorkingDir: "{app}"; IconFilename: "{app}\assets\logo\icon.ico"; IconIndex: 0; AppUserModelID: "{#WindowsAppId}"
