@echo off
setlocal EnableExtensions EnableDelayedExpansion

REM ============================================================================
REM  Wildnote System - Start All Services (start.bat)
REM  Starts:
REM    1. PostgreSQL + pgAdmin (Docker containers :5433 / :5050 or Local :5432)
REM    2. 5 Backend Microservices (:8010, :8012, :8013, :8014, :8015) + Gateway (:8000)
REM    3. Ngrok Static Tunnel (:8000 -> unexcessive-previsible-susie.ngrok-free.dev) if installed
REM    4. Admin Web Console (:5173)
REM    5. Frontend App + Expo Tunnel (:8081, accessible from outside networks / 4G)
REM ============================================================================

cd /d "%~dp0"
set "ROOT=%CD%"
set "NO_OPEN=0"
set "NO_PAUSE=0"

for %%A in (%*) do (
    if /I "%%~A"=="--noopen" set "NO_OPEN=1"
    if /I "%%~A"=="--nopause" set "NO_PAUSE=1"
)

echo ========================================================================
echo   WILDNOTE SYSTEM - STARTING ALL SERVICES
echo   Workspace: %ROOT%
echo ========================================================================
echo.

REM ----------------------------------------------------------------------------
REM 1. Database (PostgreSQL :5433 Docker or :5432 Local)
REM ----------------------------------------------------------------------------
echo [1/5] Checking PostgreSQL database...
call :ensure_database

REM ----------------------------------------------------------------------------
REM 2. Backend Microservices (:8010, :8012, :8013, :8014, :8015) + Gateway (:8000)
REM ----------------------------------------------------------------------------
echo.
echo [2/5] Starting 6 Backend Services...

set "GW_PY=.venv\Scripts\python.exe"
if not exist "%ROOT%\backend_services\gateway\.venv\Scripts\python.exe" (
    set "GW_PY=..\service_auth\.venv\Scripts\python.exe"
)

call :start_backend "wn-auth"         8010 "%ROOT%\backend_services\service_auth"         ".venv\Scripts\python.exe" "app.main:app" "127.0.0.1"
call :start_backend "wn-ai-vision"    8012 "%ROOT%\backend_services\service_ai_vision"    ".venv\Scripts\python.exe" "app.main:app" "127.0.0.1"
call :start_backend "wn-biodiversity" 8013 "%ROOT%\backend_services\service_biodiversity" ".venv\Scripts\python.exe" "app.main:app" "127.0.0.1"
call :start_backend "wn-community"    8014 "%ROOT%\backend_services\service_community"    ".venv\Scripts\python.exe" "app.main:app" "127.0.0.1"
call :start_backend "wn-chatbot"      8015 "%ROOT%\backend_services\service_chatbot"      ".venv\Scripts\python.exe" "app.main:app" "127.0.0.1"
call :start_backend "wn-gateway"      8000 "%ROOT%\backend_services\gateway"              "%GW_PY%"                  "main:app"     "0.0.0.0"

REM ----------------------------------------------------------------------------
REM 3. Optional Ngrok Public Tunnel for API Gateway (:8000)
REM ----------------------------------------------------------------------------
echo.
echo [3/5] Checking API Gateway Public Tunnel ^(ngrok^)...
call :ensure_ngrok

REM ----------------------------------------------------------------------------
REM 4. Desktop Admin Web (:5173)
REM ----------------------------------------------------------------------------
echo.
echo [4/5] Starting Desktop Admin Web ^(:5173^)...
call :is_listening 5173
if "!LISTENING!"=="1" (
    echo       [OK] Admin Web is already running on port 5173.
) else (
    start "wn-admin" /D "%ROOT%\admin" /MIN cmd /k "title wn-admin && npm run dev -- --host 0.0.0.0 --port 5173"
    echo       [STARTED] Admin Web launching at http://localhost:5173
)

REM ----------------------------------------------------------------------------
REM 5. Frontend App (:8081) with Expo Tunnel (--tunnel) for external networks
REM ----------------------------------------------------------------------------
echo.
echo [5/5] Starting Frontend App ^(:8081^) in TUNNEL mode...
call :is_listening 8081
if "!LISTENING!"=="1" (
    echo       [OK] Frontend App is already running on port 8081.
) else (
    REM Keep wn-expo window visible so developer can scan the QR code & see the tunnel URL
    start "wn-expo" /D "%ROOT%\frontend_app" cmd /k "title wn-expo && npx expo start --tunnel ngrok --go -c --port 8081"
    echo       [STARTED] Expo Tunnel window opened ^(scan QR code in the "wn-expo" window^).
)

REM ----------------------------------------------------------------------------
REM Health Check & Browser Launch
REM ----------------------------------------------------------------------------
echo.
echo Waiting for API Gateway ^(:8000^) to come online...
for /L %%I in (1,1,15) do (
    call :is_listening 8000
    if "!LISTENING!"=="1" goto :gateway_up
    ping 127.0.0.1 -n 2 >nul
)
:gateway_up
ping 127.0.0.1 -n 2 >nul

echo.
echo ========================================================================
echo   WILDNOTE SYSTEM IS UP!
echo   - API Gateway   : http://localhost:8000/health
echo   - Admin Console : http://localhost:5173
echo   - Customer Web  : http://localhost:8081
echo   - Mobile Tunnel : Check the "wn-expo" terminal window for QR ^& URL
echo   - pgAdmin 4     : http://localhost:5050
echo   To stop everything, run: stop.bat
echo ========================================================================

if "%NO_OPEN%"=="0" (
    start "" "http://localhost:5173"
    start "" "http://localhost:8081"
)

if "%NO_PAUSE%"=="0" pause
exit /b 0

REM ============================================================================
REM Helper Subroutines
REM ============================================================================
:is_listening
set "LISTENING=0"
for /F "tokens=2,4" %%A in ('netstat -ano') do (
    if /I "%%B"=="LISTENING" (
        set "_ADDR=%%A"
        if "!_ADDR:*:%~1=!"=="" set "LISTENING=1"
    )
)
exit /b 0

:ensure_database
call :is_listening 5433
if "!LISTENING!"=="1" (
    echo       [OK] PostgreSQL is already running on port 5433.
    exit /b 0
)
call :is_listening 5432
if "!LISTENING!"=="1" (
    echo       [OK] PostgreSQL is already running on port 5432.
    exit /b 0
)
where docker >nul 2>&1
if !ERRORLEVEL! NEQ 0 (
    echo       [WARN] Docker not found in PATH. Make sure PostgreSQL is running.
    exit /b 0
)
docker info >nul 2>&1
if !ERRORLEVEL! EQU 0 goto :start_db_containers

echo       Starting Docker Desktop...
if exist "%LOCALAPPDATA%\Programs\DockerDesktop\Docker Desktop.exe" (
    start "" "%LOCALAPPDATA%\Programs\DockerDesktop\Docker Desktop.exe"
) else if exist "%ProgramFiles%\Docker\Docker\Docker Desktop.exe" (
    start "" "%ProgramFiles%\Docker\Docker\Docker Desktop.exe"
)
echo       Waiting for Docker Engine to become ready...
for /L %%I in (1,1,30) do (
    docker info >nul 2>&1
    if !ERRORLEVEL! EQU 0 goto :start_db_containers
    ping 127.0.0.1 -n 3 >nul
)

:start_db_containers
docker start wildnote-postgres wildnote-pgadmin >nul 2>&1
echo       [OK] Started Docker containers: wildnote-postgres ^(:5433^) and wildnote-pgadmin ^(:5050^).
ping 127.0.0.1 -n 3 >nul
exit /b 0

:ensure_ngrok
set "NGROK_DOMAIN=observant-virtual-oval.ngrok-free.dev"
if exist "%ROOT%\backend_services\service_auth\.env" (
    for /F "usebackq tokens=1,* delims==" %%K in ("%ROOT%\backend_services\service_auth\.env") do (
        if /I "%%K"=="OAUTH_PUBLIC_URL" (
            set "_RAW_URL=%%L"
            set "_RAW_URL=!_RAW_URL:https://=!"
            set "_RAW_URL=!_RAW_URL:http://=!"
            set "_RAW_URL=!_RAW_URL:/=!"
            if not "!_RAW_URL!"=="" set "NGROK_DOMAIN=!_RAW_URL!"
        )
    )
)
set "NGROK_EXE="
where ngrok >nul 2>&1
if !ERRORLEVEL! EQU 0 (
    set "NGROK_EXE=ngrok"
) else if exist "%LOCALAPPDATA%\Microsoft\WinGet\Packages\Ngrok.Ngrok_Microsoft.Winget.Source_8wekyb3d8bbwe\ngrok.exe" (
    set "NGROK_EXE=%LOCALAPPDATA%\Microsoft\WinGet\Packages\Ngrok.Ngrok_Microsoft.Winget.Source_8wekyb3d8bbwe\ngrok.exe"
)
if "!NGROK_EXE!"=="" (
    echo       [SKIP] ngrok not installed on this machine ^(skipping gateway tunnel^).
    exit /b 0
)
tasklist /FI "IMAGENAME eq ngrok.exe" 2>nul | find /I "ngrok.exe" >nul
if !ERRORLEVEL! EQU 0 (
    echo       [OK] ngrok is already running.
    exit /b 0
)
echo       Starting ngrok tunnel: https://%NGROK_DOMAIN% -^> http://localhost:8000
start "wn-ngrok" /D "%ROOT%" /MIN cmd /k "title wn-ngrok && "!NGROK_EXE!" http 8000 --domain=%NGROK_DOMAIN%"
exit /b 0

:start_backend
set "WIN_TITLE=%~1"
set "PORT=%~2"
set "SVC_DIR=%~3"
set "PY_REL=%~4"
set "APP_TARGET=%~5"
set "BIND_HOST=%~6"

call :is_listening %PORT%
if "!LISTENING!"=="1" (
    echo       [OK] %WIN_TITLE% is already listening on port %PORT%.
    exit /b 0
)
if not exist "%SVC_DIR%\%PY_REL%" (
    echo       [ERROR] Python venv not found: %SVC_DIR%\%PY_REL%
    exit /b 1
)
start "%WIN_TITLE%" /D "%SVC_DIR%" /MIN cmd /k "title %WIN_TITLE% && %PY_REL% -m uvicorn %APP_TARGET% --host %BIND_HOST% --port %PORT%"
echo       [STARTED] %WIN_TITLE% on %BIND_HOST%:%PORT%
exit /b 0
