@echo off
rem Build the launcher (Release) into build\launcher and copy the Qt runtime next to it (docs\LAUNCHER.md).
rem Qt: QT_DIR, else external\qt\6.12.0\msvc2022_64, else the MK3D project's copy beside this repository.
rem Compiler: the VS 2026 Build Tools (VSVARS points to another vcvars64.bat).
setlocal
set "ROOT=%~dp0.."
if "%QT_DIR%"=="" if exist "%ROOT%\external\qt\6.12.0\msvc2022_64\bin\windeployqt.exe" set "QT_DIR=%ROOT%\external\qt\6.12.0\msvc2022_64"
if "%QT_DIR%"=="" if exist "%ROOT%\..\mk3d-rollback\external\qt\6.12.0\msvc2022_64\bin\windeployqt.exe" set "QT_DIR=%ROOT%\..\mk3d-rollback\external\qt\6.12.0\msvc2022_64"
rem a worktree (opfg-wt\<name>) sits one folder deeper than the main checkout
if "%QT_DIR%"=="" if exist "%ROOT%\..\..\mk3d-rollback\external\qt\6.12.0\msvc2022_64\bin\windeployqt.exe" set "QT_DIR=%ROOT%\..\..\mk3d-rollback\external\qt\6.12.0\msvc2022_64"
if "%QT_DIR%"=="" goto noqt
if not exist "%QT_DIR%\bin\windeployqt.exe" goto noqt
rem SDL 3.4.16's source: SDL_DIR, else the copy of another project on this PC (read only). Without one it would come
rem from GitHub: only with SDL_FETCH=1, so that no build downloads anything by itself.
if "%SDL_DIR%"=="" if exist "%ROOT%\..\mk-arcade-rollback\external\SDL3\CMakeLists.txt" set "SDL_DIR=%ROOT%\..\mk-arcade-rollback\external\SDL3"
if "%SDL_DIR%"=="" if exist "%ROOT%\..\..\mk-arcade-rollback\external\SDL3\CMakeLists.txt" set "SDL_DIR=%ROOT%\..\..\mk-arcade-rollback\external\SDL3"
if "%SDL_DIR%"=="" if not "%SDL_FETCH%"=="1" goto nosdl
set "SDL_ARG="
if not "%SDL_DIR%"=="" set "SDL_ARG=-DFETCHCONTENT_SOURCE_DIR_SDL3=%SDL_DIR:\=/%"
if "%VSVARS%"=="" set "VSVARS=C:\Program Files (x86)\Microsoft Visual Studio\18\BuildTools\VC\Auxiliary\Build\vcvars64.bat"
if "%OUT%"=="" set "OUT=%ROOT%\build\launcher"
call "%VSVARS%" >nul 2>&1
cmake -S "%ROOT%\launcher" -B "%OUT%" -G Ninja -DCMAKE_BUILD_TYPE=Release "-DCMAKE_PREFIX_PATH=%QT_DIR%" "%SDL_ARG%"
if errorlevel 1 exit /b 1
cmake --build "%OUT%"
if errorlevel 1 exit /b 1
"%QT_DIR%\bin\windeployqt.exe" --release --no-translations --no-system-d3d-compiler --no-opengl-sw "%OUT%\Ohera Online.exe" >nul
if errorlevel 1 exit /b 1
echo.
echo Built %OUT%\Ohera Online.exe
exit /b 0
:nosdl
echo SDL 3.4.16's source is not here. Set SDL_DIR to it, or SDL_FETCH=1 to take it from GitHub, see docs\LAUNCHER.md.
exit /b 1
:noqt
echo Qt 6 not found (%QT_DIR%). Set QT_DIR, see docs\LAUNCHER.md.
exit /b 1
