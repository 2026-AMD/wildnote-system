@echo off
setlocal EnableExtensions EnableDelayedExpansion

REM ============================================================================
REM  Wildnote System - Stop All Services (stop.bat)
REM  Stops:
REM    1. All Wildnote windows (wn-auth, wn-ai-vision, wn-biodiversity,
REM       wn-community, wn-chatbot, wn-gateway, wn-admin, wn-expo, wn-ngrok)
REM    2. Any remaining processes listening on ports:
REM       8000, 8010, 8012, 8013, 8014, 8015, 5173, 8081
REM    3. ngrok tunnel processes
REM    4. Docker containers (wildnote-postgres, wildnote-pgadmin) if --db is passed
REM ============================================================================

cd /d "%~dp0"
set "STOP_DB=0"
set "NO_PAUSE=0"

for %%A in (%*) do (
    if /I "%%~A"=="--db" set "STOP_DB=1"
    if /I "%%~A"=="--nopause" set "NO_PAUSE=1"
)

echo ========================================================================
echo   WILDNOTE SYSTEM - STOPPING ALL SERVICES
echo ========================================================================
echo.

REM ----------------------------------------------------------------------------
REM 1. Close named service windows (wn-*)
REM ----------------------------------------------------------------------------
echo [1/4] Closing Wildnote terminal windows...
for %%W in (wn-expo wn-admin wn-ngrok wn-gateway wn-auth wn-ai-vision wn-biodiversity wn-community wn-chatbot) do (
    taskkill /FI "WINDOWTITLE eq %%W*" /T /F >nul 2>&1
)
echo       [OK] Closed wn-* service windows.

REM ----------------------------------------------------------------------------
REM 2. Kill any process still listening on Wildnote ports
REM ----------------------------------------------------------------------------
echo.
echo [2/4] Releasing ports ^(8000, 8010, 8012, 8013, 8014, 8015, 5173, 8081^)...
for %%P in (8000 8010 8012 8013 8014 8015 5173 8081) do (
    for /F "tokens=2,4,5" %%A in ('netstat -ano') do (
        if /I "%%B"=="LISTENING" (
            set "_ADDR=%%A"
            if "!_ADDR:*:%%P=!"=="" (
                if not "%%C"=="0" (
                    echo       Stopping PID %%C on port %%P...
                    taskkill /PID %%C /T /F >nul 2>&1
                )
            )
        )
    )
)
echo       [OK] All application ports are free.

REM ----------------------------------------------------------------------------
REM 3. Stop ngrok if running
REM ----------------------------------------------------------------------------
echo.
echo [3/4] Stopping tunnel processes...
taskkill /IM ngrok.exe /F >nul 2>&1
echo       [OK] Tunnel processes stopped.

REM ----------------------------------------------------------------------------
REM 4. Stop Docker containers (optional with --db, or keep DB warm by default)
REM ----------------------------------------------------------------------------
echo.
if "%STOP_DB%"=="1" (
    echo [4/4] Stopping Docker containers ^(wildnote-postgres, wildnote-pgadmin^)...
    where docker >nul 2>&1
    if !ERRORLEVEL! EQU 0 (
        docker stop wildnote-postgres wildnote-pgadmin >nul 2>&1
        echo       [OK] Stopped wildnote-postgres and wildnote-pgadmin.
    )
) else (
    echo [4/4] Keeping PostgreSQL ^& pgAdmin containers running ^(pass --db to stop them^).
)

echo.
echo ========================================================================
echo   ALL WILDNOTE SERVICES HAVE BEEN STOPPED.
echo ========================================================================

if "%NO_PAUSE%"=="0" pause
exit /b 0
