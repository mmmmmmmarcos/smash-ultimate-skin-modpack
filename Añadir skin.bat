@echo off
chcp 65001 >nul
setlocal
set "PACK=%~dp0"
call :findtree || goto :end
set /p "URL=Pega el enlace de la skin en GameBanana (gamebanana.com/mods/...): "
pushd "%TREE%"
call tools\find_python.bat || (popd & goto :end)
set PYTHONIOENCODING=utf-8
%PY% "%PACK%modpack.py" add "%URL%" --tree "%CD%"
popd
:end
echo.
pause
exit /b

:findtree
set "TREE="
if exist "%PACK%..\tools\mods.py" for %%I in ("%PACK%..") do set "TREE=%%~fI"
if not defined TREE if exist "C:\Games\Opensmash\tools\mods.py" set "TREE=C:\Games\Opensmash"
if defined TREE exit /b 0
echo No encuentro la carpeta de OpenSmash.
set /p "TREE=Escribe su ruta (por ejemplo D:\Juegos\Opensmash): "
if exist "%TREE%\tools\mods.py" exit /b 0
echo Esa carpeta no es la de OpenSmash.
exit /b 1
