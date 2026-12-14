@echo off
REM ============================================================================
REM  Certeza ^& Alfa - gera o programa para Windows (CertezaAlfa.exe)
REM
REM  Como usar: clique duas vezes neste arquivo. Ele:
REM    1. instala as bibliotecas do requirements.txt;
REM    2. roda os testes (os calculos precisam bater com o notebook);
REM    3. gera o programa na pasta dist\CertezaAlfa com o PyInstaller;
REM    4. gera o instalador (instalador\Instalar_CertezaAlfa_X.exe) com o
REM       Inno Setup 6, se ele estiver instalado (gratis: jrsoftware.org/isdl.php).
REM  Precisa do Python 3.11 ou mais novo instalado (python.org).
REM ============================================================================
setlocal
cd /d "%~dp0"

echo.
echo === Certeza ^& Alfa: gerando o programa ===
echo.

where python >nul 2>nul
if errorlevel 1 (
    echo O Python nao foi encontrado neste computador.
    echo Instale pelo site python.org e marque a opcao "Add python.exe to PATH".
    goto erro
)

echo [1/4] Instalando as bibliotecas (pode demorar alguns minutos na primeira vez)...
python -m pip install --disable-pip-version-check -r requirements.txt
if errorlevel 1 goto erro

echo [2/4] Rodando os testes...
set QT_QPA_PLATFORM=offscreen
python -m unittest discover -s testes
if errorlevel 1 (
    echo.
    echo Algum teste falhou: o programa NAO foi gerado, para nao distribuir calculos errados.
    goto erro
)
set QT_QPA_PLATFORM=

echo [3/4] Gerando o programa com o PyInstaller...
REM A licenca vai junto com o programa (o "Como usar" mostra o texto), se o arquivo existir
set "LICENCA="
if exist LICENSE set "LICENCA=--add-data=LICENSE;."
python -m PyInstaller --noconfirm --clean --windowed %LICENCA% ^
    --name CertezaAlfa ^
    --icon recursos\icone.ico ^
    --add-data "recursos;recursos" ^
    --exclude-module tkinter ^
    --exclude-module IPython ^
    --exclude-module pkg_resources ^
    --exclude-module PySide6.QtWebEngineCore ^
    --exclude-module PySide6.QtWebEngineWidgets ^
    --exclude-module PySide6.QtQml ^
    --exclude-module PySide6.QtQuick ^
    --exclude-module PySide6.QtPdf ^
    --exclude-module PySide6.QtMultimedia ^
    --exclude-module PySide6.Qt3DCore ^
    main.py
if errorlevel 1 goto erro

echo [4/4] Gerando o instalador...
set "ISCC="
for %%P in ("%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe" "%ProgramFiles%\Inno Setup 6\ISCC.exe" "%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe") do if exist "%%~P" set "ISCC=%%~P"
if not defined ISCC goto sem_inno
set "VERSAO="
for /f "delims=" %%V in ('python -c "import nucleo; print(nucleo.VERSAO)"') do set "VERSAO=%%V"
"%ISCC%" /Qp /DVersao=%VERSAO% instalador.iss
if errorlevel 1 goto erro

echo.
echo ============================================================================
echo  Pronto!
echo  Instalador para distribuir: instalador\Instalar_CertezaAlfa_%VERSAO%.exe
echo  (o programa sem instalador continua em dist\CertezaAlfa)
echo ============================================================================
explorer "instalador"
pause
exit /b 0

:sem_inno
echo.
echo ============================================================================
echo  O programa esta pronto em: dist\CertezaAlfa\CertezaAlfa.exe
echo.
echo  O INSTALADOR nao foi gerado porque o Inno Setup 6 nao esta instalado.
echo  Para ter o instalador: instale o Inno Setup 6 (gratis) pelo site
echo  https://jrsoftware.org/isdl.php e rode este build.bat de novo.
echo  Sem o instalador, compacte a pasta dist\CertezaAlfa inteira em um .zip.
echo ============================================================================
explorer "dist\CertezaAlfa"
pause
exit /b 0

:erro
echo.
echo Algo deu errado. Leia as mensagens acima ou envie esta janela para quem cuida do programa.
pause
exit /b 1
