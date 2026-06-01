@echo off
chcp 65001 >nul 2>&1
setlocal enabledelayedexpansion

REM ─── Fix PATH to include PowerShell and Node ───
set "PATH=C:\Windows\System32\WindowsPowerShell\v1.0;C:\Windows\System32;C:\Windows;%PATH%"

REM ─── Navigate to project ───
cd /d "%~dp0..\vietnam-history-chatbot"

set "LOGFILE=%cd%\verification_log.txt"
echo ═══════════════════════════════════════════════════ > "%LOGFILE%"
echo   Pre-Patch 3 Runtime Verification >> "%LOGFILE%"
echo   Date: %date% %time% >> "%LOGFILE%"
echo   Directory: %cd% >> "%LOGFILE%"
echo ═══════════════════════════════════════════════════ >> "%LOGFILE%"
echo. >> "%LOGFILE%"

echo ═══════════════════════════════════════════════════
echo   Pre-Patch 3 Runtime Verification
echo   Directory: %cd%
echo ═══════════════════════════════════════════════════
echo.

set PASS_COUNT=0
set FAIL_COUNT=0

REM ─── 1. npm install ─────────────────────────────
echo [1/6] npm install ...
echo. >> "%LOGFILE%"
echo ─── [1/6] npm install ─── >> "%LOGFILE%"
call npm install >> "%LOGFILE%" 2>&1
if !ERRORLEVEL! neq 0 (
    echo   FAIL
    echo STATUS: FAIL >> "%LOGFILE%"
    set /a FAIL_COUNT+=1
    goto :summary
) else (
    echo   PASS
    echo STATUS: PASS >> "%LOGFILE%"
    set /a PASS_COUNT+=1
)

REM ─── 2. tsc --noEmit ───────────────────────────
echo [2/6] npx tsc --noEmit ...
echo. >> "%LOGFILE%"
echo ─── [2/6] npx tsc --noEmit ─── >> "%LOGFILE%"
call npx tsc --noEmit >> "%LOGFILE%" 2>&1
if !ERRORLEVEL! neq 0 (
    echo   FAIL
    echo STATUS: FAIL >> "%LOGFILE%"
    set /a FAIL_COUNT+=1
    goto :summary
) else (
    echo   PASS
    echo STATUS: PASS >> "%LOGFILE%"
    set /a PASS_COUNT+=1
)

REM ─── 3. ingest --skip-embeddings ────────────────
echo [3/6] npx tsx scripts/ingest.ts --skip-embeddings ...
echo. >> "%LOGFILE%"
echo ─── [3/6] npx tsx scripts/ingest.ts --skip-embeddings ─── >> "%LOGFILE%"
call npx tsx scripts/ingest.ts --skip-embeddings >> "%LOGFILE%" 2>&1
if !ERRORLEVEL! neq 0 (
    echo   FAIL
    echo STATUS: FAIL >> "%LOGFILE%"
    set /a FAIL_COUNT+=1
    goto :summary
) else (
    echo   PASS
    echo STATUS: PASS >> "%LOGFILE%"
    set /a PASS_COUNT+=1
)

REM ─── 4. hard-negative check ─────────────────────
echo [4/6] npx tsx scripts/run-hard-negative-check.ts ...
echo. >> "%LOGFILE%"
echo ─── [4/6] npx tsx scripts/run-hard-negative-check.ts ─── >> "%LOGFILE%"
call npx tsx scripts/run-hard-negative-check.ts >> "%LOGFILE%" 2>&1
if !ERRORLEVEL! neq 0 (
    echo   FAIL
    echo STATUS: FAIL >> "%LOGFILE%"
    set /a FAIL_COUNT+=1
    goto :summary
) else (
    echo   PASS
    echo STATUS: PASS >> "%LOGFILE%"
    set /a PASS_COUNT+=1
)

REM ─── 5. retrieval eval ──────────────────────────
echo [5/6] npx tsx scripts/run-retrieval-eval.ts ...
echo. >> "%LOGFILE%"
echo ─── [5/6] npx tsx scripts/run-retrieval-eval.ts ─── >> "%LOGFILE%"
call npx tsx scripts/run-retrieval-eval.ts >> "%LOGFILE%" 2>&1
if !ERRORLEVEL! neq 0 (
    echo   FAIL
    echo STATUS: FAIL >> "%LOGFILE%"
    set /a FAIL_COUNT+=1
    goto :summary
) else (
    echo   PASS
    echo STATUS: PASS >> "%LOGFILE%"
    set /a PASS_COUNT+=1
)

REM ─── 6. npm run build ───────────────────────────
echo [6/6] npm run build ...
echo. >> "%LOGFILE%"
echo ─── [6/6] npm run build ─── >> "%LOGFILE%"
call npm run build >> "%LOGFILE%" 2>&1
if !ERRORLEVEL! neq 0 (
    echo   FAIL
    echo STATUS: FAIL >> "%LOGFILE%"
    set /a FAIL_COUNT+=1
) else (
    echo   PASS
    echo STATUS: PASS >> "%LOGFILE%"
    set /a PASS_COUNT+=1
)

:summary
echo. >> "%LOGFILE%"
echo ═══════════════════════════════════════════════════ >> "%LOGFILE%"
echo   SUMMARY: !PASS_COUNT! PASS, !FAIL_COUNT! FAIL >> "%LOGFILE%"
if !FAIL_COUNT! equ 0 (
    echo   READY_FOR_PATCH_3: YES >> "%LOGFILE%"
) else (
    echo   READY_FOR_PATCH_3: NO >> "%LOGFILE%"
)
echo ═══════════════════════════════════════════════════ >> "%LOGFILE%"

echo.
echo ═══════════════════════════════════════════════════
echo   SUMMARY: !PASS_COUNT! PASS, !FAIL_COUNT! FAIL
echo ═══════════════════════════════════════════════════
echo.
echo Log file: %LOGFILE%
echo.
echo Please paste the content of verification_log.txt back to the chat.
echo.
pause
