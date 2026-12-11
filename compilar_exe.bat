@echo off
cd /d "%~dp0"
py -m pip install pyinstaller
py -m PyInstaller --noconfirm --onefile --windowed --name MixingChat MixingChat.pyw
echo.
echo El ejecutable quedo en dist\MixingChat.exe
pause
