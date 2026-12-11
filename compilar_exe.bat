@echo off
cd /d "%~dp0"
py -m pip install pyinstaller
py -m PyInstaller --noconfirm --clean --onefile --windowed --name MixingChat ^
  --icon "mixingchat\assets\icon.ico" ^
  --add-data "mixingchat\assets;mixingchat\assets" ^
  MixingChat.pyw
echo.
echo El ejecutable quedo en dist\MixingChat.exe (con su icono)
pause
