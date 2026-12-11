@echo off
cd /d "%~dp0"
echo Instalando dependencias de MixingChat...
py -m pip install --upgrade pip
py -m pip install -r requirements.txt
echo.
echo Listo. Abre MixingChat con iniciar.bat
pause
