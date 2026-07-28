@echo off
echo ===================================================
echo   INICIANDO DATA LAKE (SERVIDOR MINIO)
echo ===================================================
echo.
echo Abre tu navegador y ve a: http://localhost:9002
echo.
echo Usuario: minioadmin
echo Clave:   minioadmin
echo.
echo Mantenga esta ventana abierta mientras use Pentaho.
echo ===================================================
.\minio.exe server .\minio_data --address ":9000" --console-address ":9002"
pause
