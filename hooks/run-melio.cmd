: << 'CMDBLOCK'
@echo off
set "HOOK_DIR=%~dp0"
set "MELIO_PY=%HOOK_DIR%..\scripts\melio.py"
where python >nul 2>nul
if %ERRORLEVEL% equ 0 (
    python "%MELIO_PY%" %*
    exit /b %ERRORLEVEL%
)
where py >nul 2>nul
if %ERRORLEVEL% equ 0 (
    py -3 "%MELIO_PY%" %*
    exit /b %ERRORLEVEL%
)
exit /b 0
CMDBLOCK

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
MELIO_PY="${SCRIPT_DIR}/../scripts/melio.py"
if command -v python3 >/dev/null 2>&1; then
    exec python3 "${MELIO_PY}" "$@"
elif command -v python >/dev/null 2>&1; then
    exec python "${MELIO_PY}" "$@"
fi
exit 0
