@echo off
REM Uruchom ten skrypt na systemie Windows (z zainstalowanym Pythonem), aby zbudowac jeden plik ZSZOPY_THE_GAME.exe
python -m pip install --upgrade pip pygame pyinstaller
python -m PyInstaller --clean --noconfirm ZSZOPY_THE_GAME.spec
echo.
echo Gotowy plik EXE znajduje sie w folderze: dist\ZSZOPY_THE_GAME.exe
pause
