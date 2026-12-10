@echo off
setlocal enabledelayedexpansion

echo ========================================
echo  VERIFICA DIPENDENZE PER comprimi_video.py
echo ========================================
echo.

REM Percorso dello script Python (stessa cartella di questo file .bat)
set "SCRIPT_DIR=%~dp0"
set "PYTHON_SCRIPT=%SCRIPT_DIR%comprimi_video.py"

REM Verifica che lo script Python esista
if not exist "%PYTHON_SCRIPT%" (
    echo ERRORE: File %PYTHON_SCRIPT% non trovato.
    echo Assicurati che comprimi_video.py si trovi nella stessa cartella.
    goto :errore
)

REM ----------------------------------------------------------------------
REM 1. Verifica Python
REM ----------------------------------------------------------------------
echo [1/3] Verifica Python...
where /q python >nul 2>&1
if %errorlevel% neq 0 (
    echo ATTENZIONE: Python non trovato nel PATH di sistema.
    echo Scaricalo e installalo da: https://www.python.org/downloads/
    echo Durante l'installazione spunta "Add Python to PATH".
    goto :errore
)
echo   Python trovato:
python --version
echo.

REM ----------------------------------------------------------------------
REM 2. Verifica ffmpeg (e ffprobe)
REM ----------------------------------------------------------------------
echo [2/3] Verifica ffmpeg...
where /q ffmpeg >nul 2>&1
if %errorlevel% neq 0 (
    echo ATTENZIONE: ffmpeg non trovato.
    echo Tentativo di installazione automatica con winget...
    where /q winget >nul 2>&1
    if %errorlevel% equ 0 (
        winget install --id Gyan.FFmpeg -e --silent >nul 2>&1
        where /q ffmpeg >nul 2>&1
        if %errorlevel% equ 0 (
            echo   ffmpeg installato con successo.
        ) else (
            echo   Installazione automatica fallita.
            echo   Installa ffmpeg manualmente da: https://ffmpeg.org/download.html
            echo   Oppure usa: winget install ffmpeg
            goto :errore
        )
    ) else (
        echo   winget non disponibile su questo sistema.
        echo   Installa ffmpeg manualmente da: https://ffmpeg.org/download.html
        goto :errore
    )
) else (
    echo   ffmpeg trovato:
    ffmpeg -version | findstr /i "ffmpeg version"
)

echo [3/3] Verifica ffprobe...
ffprobe -version >nul 2>nul
if %errorlevel% neq 0 goto :errore
echo   ffprobe trovato.

echo.
echo ========================================
echo  Tutte le dipendenze sono soddisfatte.
echo  Avvio dello script Python...
echo ========================================
echo.

REM Esegue lo script Python passando tutti gli argomenti ricevuti (%*)
python "%PYTHON_SCRIPT%" %*

echo.
echo ========================================
echo  Operazione terminata.
echo  Premi un tasto qualsiasi per chiudere questa finestra.
echo ========================================
goto :fine

:errore
echo.
echo ========================================
echo  Verifica fallita.
echo  Premi un tasto qualsiasi per chiudere questa finestra.
echo ========================================
pause >nul
exit /b 1

:fine
pause >nul
endlocal
exit /b 0
