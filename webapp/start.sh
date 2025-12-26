#!/bin/bash
# Startskript für die ECG Sleep Staging Web App

echo "========================================"
echo "ECG Sleep Staging Web Application"
echo "========================================"
echo ""

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "⚠️  Virtuelle Umgebung nicht gefunden."
    echo "Erstelle virtuelle Umgebung..."
    python3 -m venv venv
    if [ $? -ne 0 ]; then
        echo "❌ Fehler beim Erstellen der virtuellen Umgebung."
        exit 1
    fi
    echo "✅ Virtuelle Umgebung erstellt."
    echo ""
fi

# Activate virtual environment
echo "Aktiviere virtuelle Umgebung..."
source venv/bin/activate

# Check if requirements are installed
if ! python -c "import flask" 2>/dev/null; then
    echo "⚠️  Abhängigkeiten nicht installiert."
    echo "Installiere Abhängigkeiten..."
    pip install -r requirements.txt
    if [ $? -ne 0 ]; then
        echo "❌ Fehler beim Installieren der Abhängigkeiten."
        exit 1
    fi
    echo "✅ Abhängigkeiten installiert."
    echo ""
fi

# Start the application
echo "Starte Web-App..."
echo "========================================"
python app.py
