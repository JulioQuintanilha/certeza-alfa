; ============================================================================
;  Instalador do Certeza & Alfa para Windows
;
;  Gerado pelo build.bat (etapa 4) com o Inno Setup 6, que e gratuito:
;  https://jrsoftware.org/isdl.php . O Inno Setup so e usado por quem gera o
;  instalador; quem instala o programa nao precisa dele.
;
;  O instalador:
;    - nao pede senha de administrador (instala so para o usuario atual);
;    - mostra a licenca (arquivo LICENSE), quando ela existir;
;    - cria o atalho no menu Iniciar e, se a pessoa quiser, na area de trabalho;
;    - pode ser desinstalado pelas Configuracoes do Windows. As analises salvas
;      em Documentos\Certeza & Alfa NAO sao apagadas ao desinstalar.
; ============================================================================

#ifndef Versao
  #define Versao "1.0.0"
#endif

[Setup]
; Identificador fixo do programa: nao mude, senao as atualizacoes viram outro programa
AppId={{8C3D6F2A-4B7E-4C1D-9E5A-2F6B1A7C9D30}
AppName=Certeza & Alfa
AppVersion={#Versao}
AppVerName=Certeza & Alfa {#Versao}
DefaultDirName={autopf}\Certeza & Alfa
DefaultGroupName=Certeza & Alfa
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
OutputDir=instalador
OutputBaseFilename=Instalar_CertezaAlfa_{#Versao}
SetupIconFile=recursos\icone.ico
UninstallDisplayIcon={app}\CertezaAlfa.exe
UninstallDisplayName=Certeza & Alfa
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
#if FileExists(SourcePath + "LICENSE")
LicenseFile=LICENSE
#endif

[Languages]
Name: "brazilianportuguese"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[Files]
Source: "dist\CertezaAlfa\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\Certeza & Alfa"; Filename: "{app}\CertezaAlfa.exe"
Name: "{autodesktop}\Certeza & Alfa"; Filename: "{app}\CertezaAlfa.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\CertezaAlfa.exe"; Description: "{cm:LaunchProgram,Certeza & Alfa}"; Flags: nowait postinstall skipifsilent
