@echo off
setlocal enabledelayedexpansion

set "ADDON_PATH=%~dp0blender_addon.py"
if not exist "%ADDON_PATH%" (
    echo [ERROR] blender_addon.py not found next to this script: "%ADDON_PATH%"
    pause
    exit /b 1
)

set "BLENDER_EXE="

:: 1. Check if passed as argument
if not "%~1"=="" (
    if exist "%~1\blender.exe" set "BLENDER_EXE=%~1\blender.exe"
    if exist "%~1" if /i "%~x1"==".exe" set "BLENDER_EXE=%~1"
)

:: 2. Check PATH
if not defined BLENDER_EXE (
    for /f "delims=" %%I in ('where blender.exe 2^>nul') do (
        set "BLENDER_EXE=%%I"
        goto :found_blender
    )
)

:: 3. Check standard Blender Foundation install folders (newest version first)
if not defined BLENDER_EXE (
    for /f "delims=" %%D in ('dir /b /ad /o-n "C:\Program Files\Blender Foundation\Blender*" 2^>nul') do (
        if exist "C:\Program Files\Blender Foundation\%%D\blender.exe" (
            set "BLENDER_EXE=C:\Program Files\Blender Foundation\%%D\blender.exe"
            goto :found_blender
        )
    )
)

:found_blender
if defined BLENDER_EXE (
    echo Detected Blender: "%BLENDER_EXE%"
    set /p "CUSTOM_PATH=Press ENTER to use this, or paste your Blender folder / blender.exe path: "
    if not "!CUSTOM_PATH!"=="" (
        set "CLEAN_PATH=!CUSTOM_PATH:"=!"
        if exist "!CLEAN_PATH!\blender.exe" (
            set "BLENDER_EXE=!CLEAN_PATH!\blender.exe"
        ) else (
            set "BLENDER_EXE=!CLEAN_PATH!"
        )
    )
) else (
    set /p "CUSTOM_PATH=Enter your Blender folder or blender.exe path: "
    set "CLEAN_PATH=!CUSTOM_PATH:"=!"
    if exist "!CLEAN_PATH!\blender.exe" (
        set "BLENDER_EXE=!CLEAN_PATH!\blender.exe"
    ) else (
        set "BLENDER_EXE=!CLEAN_PATH!"
    )
)

if not exist "%BLENDER_EXE%" (
    echo [ERROR] Could not find blender.exe at: "%BLENDER_EXE%"
    pause
    exit /b 1
)

echo.
echo Installing and enabling blender_addon.py in Blender...
set "ADDON_PY=%ADDON_PATH:\=/%"
"%BLENDER_EXE%" --background --python-expr "import bpy; bpy.ops.preferences.addon_install(filepath=r'%ADDON_PY%', overwrite=True); bpy.ops.preferences.addon_enable(module='blender_addon'); bpy.ops.wm.save_userpref(); print('[BlenderMCP] Addon installed, enabled, and preferences saved!')"

if errorlevel 1 (
    echo.
    echo [ERROR] Blender addon installation failed.
    pause
    exit /b 1
)

echo.
echo [OK] Blender MCP addon is updated and enabled! Restart Blender if it was already open.
pause
