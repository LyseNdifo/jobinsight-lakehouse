@echo off
REM PHASE 2 - Extraction des metadonnees descriptives en Curated Zone puis controle qualite
REM Lance PHASE_2_EMP.py, PHASE_2_SOC.py, PHASE_2_AVI.py, puis PHASE_2_CONTROLE_QUALITE.py, et s'arrete a la premiere erreur.

cd /d C:\TD_DATALAKE
set PYTHON=C:\TD_DATALAKE\.venv\Scripts\python.exe

echo ===== PHASE 2 : EXTRACTION DES OFFRES D'EMPLOI =====
"%PYTHON%" DVLP\PYTHON\PHASE_2_EMP.py
if errorlevel 1 (
    echo ERREUR pendant l'extraction des offres. Arret du traitement.
    exit /b 1
)

echo.
echo ===== PHASE 2 : EXTRACTION DES FICHES ENTREPRISES =====
"%PYTHON%" DVLP\PYTHON\PHASE_2_SOC.py
if errorlevel 1 (
    echo ERREUR pendant l'extraction des fiches entreprises. Arret du traitement.
    exit /b 1
)

echo.
echo ===== PHASE 2 : EXTRACTION DES AVIS =====
"%PYTHON%" DVLP\PYTHON\PHASE_2_AVI.py
if errorlevel 1 (
    echo ERREUR pendant l'extraction des avis. Arret du traitement.
    exit /b 1
)

echo.
echo ===== PHASE 2 : CONTROLE QUALITE DE LA CURATED ZONE =====
"%PYTHON%" DVLP\PYTHON\PHASE_2_CONTROLE_QUALITE.py
if errorlevel 1 (
    echo Curated Zone NON CONFORME. Voir le rapport dans LOGFILES.
    exit /b 1
)

echo.
echo Phase 2 terminee : Curated Zone conforme.
exit /b 0