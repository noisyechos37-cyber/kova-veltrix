; Kova Veltrix — Inno Setup Script
; Builds a Windows .exe installer that handles everything automatically.
; Compile with: iscc kova_veltrix.iss
; Or let GitHub Actions build it automatically.

#define AppName "Kova Veltrix"
#define AppVersion "0.1.0"
#define AppPublisher "Kova Veltrix Contributors"
#define AppURL "https://github.com/noisyechos37-cyber/kova-veltrix"
#define AppExeName "KovaVeltrix.exe"
#define PythonVersion "3.11.9"
#define PythonURL "https://www.python.org/ftp/python/3.11.9/python-3.11.9-amd64.exe"
#define OllamaURL "https://ollama.ai/download/OllamaSetup.exe"

[Setup]
AppId={{A1B2C3D4-E5F6-7890-ABCD-EF1234567890}
AppName={#AppName}
AppVersion={#AppVersion}
AppVerName={#AppName} {#AppVersion}
AppPublisher={#AppPublisher}
AppPublisherURL={#AppURL}
AppSupportURL={#AppURL}/issues
AppUpdatesURL={#AppURL}/releases
DefaultDirName={autopf}\KovaVeltrix
DefaultGroupName={#AppName}
AllowNoIcons=yes
LicenseFile=..\..\LICENSE
OutputDir=..\..\dist\windows
OutputBaseFilename=KovaVeltrix-{#AppVersion}-Windows-Setup
SetupIconFile=..\..\assets\icon.ico
Compression=lzma2/ultra64
SolidCompression=yes
WizardStyle=modern
WizardImageFile=..\..\assets\installer_banner.bmp
WizardSmallImageFile=..\..\assets\installer_icon.bmp
UninstallDisplayIcon={app}\assets\icon.ico
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
ArchitecturesAllowed=x64
ArchitecturesInstallIn64BitMode=x64
MinVersion=10.0.17763
DisableDirPage=no
DisableProgramGroupPage=yes

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"
Name: "spanish"; MessagesFile: "compiler:Languages\Spanish.isl"
Name: "french"; MessagesFile: "compiler:Languages\French.isl"
Name: "german"; MessagesFile: "compiler:Languages\German.isl"
Name: "portuguese"; MessagesFile: "compiler:Languages\Portuguese.isl"
Name: "italian"; MessagesFile: "compiler:Languages\Italian.isl"
Name: "russian"; MessagesFile: "compiler:Languages\Russian.isl"
Name: "polish"; MessagesFile: "compiler:Languages\Polish.isl"
Name: "dutch"; MessagesFile: "compiler:Languages\Dutch.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"
Name: "quicklaunchicon"; Description: "{cm:CreateQuickLaunchIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
; Main application files
Source: "..\..\core\*"; DestDir: "{app}\core"; Flags: ignoreversion recursesubdirs
Source: "..\..\plugin\*"; DestDir: "{app}\plugin"; Flags: ignoreversion recursesubdirs
Source: "..\..\languages\*"; DestDir: "{app}\languages"; Flags: ignoreversion recursesubdirs
Source: "..\..\scripts\*"; DestDir: "{app}\scripts"; Flags: ignoreversion recursesubdirs
Source: "..\..\requirements.txt"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\..\LICENSE"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\..\README.md"; DestDir: "{app}"; Flags: ignoreversion

; Launcher scripts
Source: "launch.bat"; DestDir: "{app}"; Flags: ignoreversion
Source: "setup_env.bat"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\{#AppName}"; Filename: "{app}\launch.bat"; IconFilename: "{app}\assets\icon.ico"
Name: "{group}\{cm:UninstallProgram,{#AppName}}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\launch.bat"; IconFilename: "{app}\assets\icon.ico"; Tasks: desktopicon

[Run]
; Run the setup script after installation (installs Python deps + Ollama)
Filename: "{cmd}"; Parameters: "/c ""{app}\setup_env.bat"""; \
    WorkingDir: "{app}"; \
    Flags: runhidden waituntilterminated; \
    StatusMsg: "Setting up Kova Veltrix (this may take a few minutes)..."

[UninstallRun]
Filename: "{cmd}"; Parameters: "/c rmdir /s /q ""{app}\.venv"""; Flags: runhidden

[Code]
// ── Check prerequisites ──────────────────────────────────────────────────────

function IsPythonInstalled(): Boolean;
var
  Version: String;
begin
  Result := RegQueryStringValue(HKLM, 'SOFTWARE\Python\PythonCore\3.11\InstallPath', '', Version) or
            RegQueryStringValue(HKCU, 'SOFTWARE\Python\PythonCore\3.11\InstallPath', '', Version) or
            RegQueryStringValue(HKLM, 'SOFTWARE\Python\PythonCore\3.12\InstallPath', '', Version) or
            RegQueryStringValue(HKCU, 'SOFTWARE\Python\PythonCore\3.12\InstallPath', '', Version);
end;

function IsOllamaInstalled(): Boolean;
begin
  Result := FileExists(ExpandConstant('{localappdata}\Programs\Ollama\ollama.exe')) or
            FileExists('C:\Program Files\Ollama\ollama.exe');
end;

procedure InitializeWizard();
begin
  WizardForm.WelcomeLabel2.Caption :=
    'This will install Kova Veltrix ' + '{#AppVersion}' + ' on your computer.' + #13#10 + #13#10 +
    'Kova Veltrix is an AI-powered game development studio for Godot 4. ' +
    'It includes a full team of AI characters — Kova, Rynn, Flux, Drek, Morro, Vale, ' +
    'Sona, Vox, Fray, Zhen, Luma, and Cog — each with their own voice and specialty.' + #13#10 + #13#10 +
    'Click Next to continue.';
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  ResultCode: Integer;
  PythonInstaller, OllamaInstaller: String;
begin
  Result := '';

  // Download and install Python if not present.
  if not IsPythonInstalled() then
  begin
    if MsgBox('Python 3.11 is required but not installed.' + #13#10 +
              'The installer will download and install it now (about 25MB).' + #13#10 + #13#10 +
              'Click OK to download Python automatically.',
              mbConfirmation, MB_OKCANCEL) = IDOK then
    begin
      PythonInstaller := ExpandConstant('{tmp}\python_installer.exe');
      if not DownloadTemporaryFile('{#PythonURL}', 'python_installer.exe', '', nil) then
      begin
        Result := 'Failed to download Python. Please install it manually from python.org/downloads';
        Exit;
      end;
      Exec(PythonInstaller,
           '/quiet InstallAllUsers=0 PrependPath=1 Include_test=0 Include_pip=1',
           '', SW_SHOW, ewWaitUntilTerminated, ResultCode);
      if ResultCode <> 0 then
      begin
        Result := 'Python installation failed. Please install Python 3.11+ manually.';
        Exit;
      end;
    end else begin
      Result := 'Python is required. Please install Python 3.11+ from python.org/downloads and run this installer again.';
      Exit;
    end;
  end;

  // Download and install Ollama if not present.
  if not IsOllamaInstalled() then
  begin
    if MsgBox('Ollama (the local AI engine) is required but not installed.' + #13#10 +
              'The installer will download and install it now (about 50MB).' + #13#10 + #13#10 +
              'Click OK to download Ollama automatically.',
              mbConfirmation, MB_OKCANCEL) = IDOK then
    begin
      OllamaInstaller := ExpandConstant('{tmp}\ollama_installer.exe');
      if not DownloadTemporaryFile('{#OllamaURL}', 'ollama_installer.exe', '', nil) then
      begin
        Result := 'Failed to download Ollama. Please install it manually from ollama.ai';
        Exit;
      end;
      Exec(OllamaInstaller, '/S', '', SW_SHOW, ewWaitUntilTerminated, ResultCode);
      if ResultCode <> 0 then
      begin
        Result := 'Ollama installation failed. Please install it manually from ollama.ai';
        Exit;
      end;
    end else begin
      Result := 'Ollama is required. Please install it from ollama.ai and run this installer again.';
      Exit;
    end;
  end;
end;
