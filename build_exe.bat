@echo off
cd /d "%~dp0"
echo Building TableGames.exe ... please wait a few minutes.
py -3.13 -m pip install --upgrade pygame numpy websockets sounddevice accessible_output2 arabic-reshaper python-bidi pyinstaller pyogg==0.6.14a1
py -3.13 -m pip install --no-deps pyrnnoise
py -3.13 -m PyInstaller --noconfirm --clean --onefile --windowed --name TableGames ^
  --add-data "bear_sounds.zip;." ^
  --hidden-import bear_view --hidden-import games --hidden-import server --hidden-import arena ^
  --collect-all accessible_output2 --collect-all sounddevice --collect-all arabic_reshaper --collect-binaries pyogg --collect-binaries pyrnnoise --exclude-module pkg_resources ^
  bear_rush.py
echo.
if exist "dist\TableGames.exe" (
  echo DONE. The file is in the dist folder: TableGames.exe
) else (
  echo ERROR. Copy the last lines above and send them.
)
pause
