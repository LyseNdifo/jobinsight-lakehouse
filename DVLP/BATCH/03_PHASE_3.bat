@echo off
REM PHASE 3 - Entrepot de donnees : chargement, transformation et tests avec dbt, puis export CSV
REM Lance dbt build (seeds + modeles + tests), dbt docs generate, puis PHASE_3_EXPORT_CSV.py, et s'arrete a la premiere erreur.
REM Le catalogue de l'entrepot (documentation dbt en un seul fichier HTML) est copie dans DOCS.

cd /d C:\TD_DATALAKE
set PYTHON=C:\TD_DATALAKE\.venv\Scripts\python.exe
set DBT=C:\TD_DATALAKE\.venv\Scripts\dbt.exe

echo ===== PHASE 3 : CONSTRUCTION ET TESTS DE L'ENTREPOT (DBT BUILD) =====
cd /d C:\TD_DATALAKE\ETL\jobinsight
"%DBT%" build
if errorlevel 1 (
    echo ERREUR pendant la construction ou les tests de l'entrepot. Voir ETL\jobinsight\logs\dbt.log
    exit /b 1
)

echo.
echo ===== PHASE 3 : DOCUMENTATION ET LIGNAGE (DBT DOCS) =====
"%DBT%" docs generate --static
if errorlevel 1 (
    echo ERREUR pendant la generation de la documentation.
    exit /b 1
)
if not exist C:\TD_DATALAKE\DOCS mkdir C:\TD_DATALAKE\DOCS
copy /Y target\static_index.html C:\TD_DATALAKE\DOCS\catalogue_entrepot.html >nul
echo Catalogue de l'entrepot : DOCS\catalogue_entrepot.html

echo.
echo ===== PHASE 3 : EXPORT DE L'ENTREPOT EN CSV (PRODUCTION ZONE) =====
cd /d C:\TD_DATALAKE
"%PYTHON%" DVLP\PYTHON\PHASE_3_EXPORT_CSV.py
if errorlevel 1 (
    echo ERREUR pendant l'export CSV. Voir le journal dans LOGFILES.
    exit /b 1
)

echo.
echo Phase 3 terminee : entrepot construit, teste et exporte en CSV.
exit /b 0