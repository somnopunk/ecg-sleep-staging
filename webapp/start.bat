@echo off
REM Startskript für die ECG Sleep Staging Web App (Windows)

echo ========================================
echo ECG Sleep Staging Web Application
echo ========================================
echo.

REM Check if virtual environment exists
if not exist "venv" (
    echo ⚠️  Virtuelle Umgebung nicht gefunden.
    echo Erstelle virtuelle Umgebung...
    python -m venv venv
    if errorlevel 1 (
        echo ❌ Fehler beim Erstellen der virtuellen Umgebung.
        pause
        exit /b 1
    )
    echo ✅ Virtuelle Umgebung erstellt.
    echo.
)

REM Activate virtual environment
echo Aktiviere virtuelle Umgebung...
call venv\Scripts\activate.bat

REM Check if requirements are installed
python -c "import flask" 2>nul
if errorlevel 1 (
    echo ⚠️  Abhängigkeiten nicht installiert.
    echo Installiere Abhängigkeiten...
    pip install -r requirements.txt
    if errorlevel 1 (
        echo ❌ Fehler beim Installieren der Abhängigkeiten.
        pause
        exit /b 1
    )
    echo ✅ Abhängigkeiten installiert.
    echo.
)

REM Start the application
echo Starte Web-App...
echo ========================================
python app.py

pause
