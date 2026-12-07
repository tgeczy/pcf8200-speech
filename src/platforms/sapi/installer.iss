; BraiLab SAPI -- the BraiLab voices as SAPI 5 voices, for any Windows screen reader or program that speaks through
; SAPI: the BraiLab PC's own program on an emulated 8086 through a model of its speech chip, the Philips PCF8200
; (plain, furcsa and bright), and the software reconstruction where the stage was built with its plug-in.
;
; It carries the engine DLLs, the native voices beside each (talkhun.dll, run inside the program that speaks), the
; BraiLab PC's program (data\TALKHUN0.COM: its authors' work, carried unmodified -- licenses\NOTICE.md says what
; they agreed to) and the licences.  No Python and no helper process.  There is no settings dialog yet.
; A fork of ssi263-speech's sapi/installer.iss.
;
; Build:  python src\talkhun_emu\csrc\build_native.py
;         powershell -ExecutionPolicy Bypass -File src\platforms\sapi\build.ps1
;         python src\platforms\sapi\test\check_stage.py build\sapi
;         ISCC src\platforms\sapi\installer.iss            (/DAppVer=x.y.z names the version)
#ifndef StageDir
#define StageDir "..\..\..\build\sapi"
#endif
#ifndef AppVer
#define AppVer "0.1.0"
#endif
#if FileExists(AddBackslash(SourcePath) + AddBackslash(StageDir) + "DEVELOPMENT.txt") || FileExists(AddBackslash(StageDir) + "DEVELOPMENT.txt")
#error This is the development stage (build.ps1 -Dev). It is never installed: build the stage without -Dev.
#endif

[Setup]
AppId={{1E5DA857-AB68-4074-A6FC-D0A3199FA7F7}
AppName=BraiLab SAPI voices
AppVersion={#AppVer}
AppPublisher=PCF8200 speech project
AppSupportURL=https://github.com/tgeczy/pcf8200-speech
DefaultDirName={autopf}\BraiLab SAPI
; 32- and 64-bit Windows (ARM64 through its x64 emulation): the x86 engine everywhere, the x64 one on a 64-bit Windows
ArchitecturesInstallIn64BitMode=x64compatible
PrivilegesRequired=admin
Compression=lzma2
SolidCompression=yes
OutputDir={#StageDir}\out
OutputBaseFilename=brailab-sapi-{#AppVer}-setup
DisableProgramGroupPage=yes
UninstallDisplayName=BraiLab SAPI voices {#AppVer}

[Files]
; each width's folder whole: the engine, the voices, and a plug-in's library and data files when the stage has them
Source: "{#StageDir}\x86\*"; DestDir: "{app}\x86"; Flags: ignoreversion
Source: "{#StageDir}\x64\*"; DestDir: "{app}\x64"; Flags: ignoreversion; Check: Is64BitInstallMode
Source: "{#StageDir}\data\*"; DestDir: "{app}\data"; Flags: ignoreversion
Source: "{#StageDir}\licenses\*"; DestDir: "{app}\licenses"; Flags: ignoreversion
Source: "{#StageDir}\voices.txt"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#StageDir}\register.ps1"; DestDir: "{app}"; Flags: ignoreversion

[InstallDelete]
; replaced whole: a plug-in an earlier installation carried is not left beside an engine that would load it, nor
; its notice among the licences
Type: filesandordirs; Name: "{app}\x86"
Type: filesandordirs; Name: "{app}\x64"
Type: filesandordirs; Name: "{app}\licenses"

[Run]
; regsvr32 for both registry views, then one token per voice in voices.txt: the voices this installation can make
Filename: "powershell.exe"; Parameters: "-NoProfile -ExecutionPolicy Bypass -File ""{app}\register.ps1"" -Register"; StatusMsg: "Registering the BraiLab voices..."; Flags: runhidden

[UninstallRun]
Filename: "powershell.exe"; Parameters: "-NoProfile -ExecutionPolicy Bypass -File ""{app}\register.ps1"" -Unregister"; RunOnceId: "UnregisterBraiLabSapi"; Flags: runhidden
