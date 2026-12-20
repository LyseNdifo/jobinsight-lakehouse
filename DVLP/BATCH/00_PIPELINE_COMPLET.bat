@echo off
REM PIPELINE COMPLET - Enchaine les trois phases du datalake, de la source a l'entrepot de donnees
REM Lance 01_PHASE_1.bat (ingestion), 02_PHASE_2.bat (extraction), puis 03_PHASE_3.bat (entrepot et export CSV).
REM Chaque phase verifie sa propre qualite ; le pipeline s'arrete a la premiere phase non conforme.

cd /d C:\TD_DATALAKE

echo ################################################################
echo #  PIPELINE JOBINSIGHT - PHASE 1 : INGESTION EN LANDING ZONE   #
echo ################################################################
call DVLP\BATCH\01_PHASE_1.bat
if errorlevel 1 goto ERREUR

echo.
echo ################################################################
echo #  PIPELINE JOBINSIGHT - PHASE 2 : EXTRACTION EN CURATED ZONE  #
echo ################################################################
call DVLP\BATCH\02_PHASE_2.bat
if errorlevel 1 goto ERREUR

echo.
echo ################################################################
echo #  PIPELINE JOBINSIGHT - PHASE 3 : ENTREPOT DE DONNEES         #
echo ################################################################
call DVLP\BATCH\03_PHASE_3.bat
if errorlevel 1 goto ERREUR

echo.
echo Pipeline complet termine : les trois phases sont conformes.
exit /b 0

:ERREUR
echo.
echo Pipeline arrete : la derniere phase lancee n'est pas conforme. Voir les messages ci-dessus et le dossier LOGFILES.
exit /b 1