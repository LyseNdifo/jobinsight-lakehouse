@echo off
REM PHASE 1 - Ingestion en Landing Zone puis controle qualite
REM Lance PHASE_1.py, puis PHASE_1_CONTROLE_QUALITE.py, et s'arrete a la premiere erreur.

cd /d C:\TD_DATALAKE
set PYTHON=C:\TD_DATALAKE\.venv\Scripts\python.exe

echo ===== PHASE 1 : INGESTION EN LANDING ZONE =====
"%PYTHON%" DVLP\PYTHON\PHASE_1.py
if errorlevel 1 (
    echo ERREUR pendant l'ingestion. Arret du traitement.
    exit /b 1
)

echo.
echo ===== PHASE 1 : CONTROLE QUALITE DE LA LANDING ZONE =====
"%PYTHON%" DVLP\PYTHON\PHASE_1_CONTROLE_QUALITE.py
if errorlevel 1 (
    echo Landing Zone NON CONFORME. Voir le rapport dans LOGFILES.
    exit /b 1
)

echo.
echo Phase 1 terminee : Landing Zone conforme.
exit /b 0