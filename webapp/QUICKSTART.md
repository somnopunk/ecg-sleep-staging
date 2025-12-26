# 🚀 Schnellstart-Anleitung

## Installation & Start in 3 Schritten

### 1️⃣ Abhängigkeiten installieren

```bash
cd ecg-sleep-staging/webapp
pip install -r requirements.txt
```

**Oder mit virtuellem Environment (empfohlen):**

```bash
# Linux/Mac
./start.sh

# Windows
start.bat
```

### 2️⃣ Web-App starten

```bash
python app.py
```

Die App läuft auf: **http://localhost:5000**

### 3️⃣ Beispiel-Daten erstellen (optional)

```bash
python create_example_data.py
```

Dies erstellt Testdaten in `./example_data/`

## 📝 Erste Schritte

1. **Browser öffnen**: Gehe zu http://localhost:5000
2. **Datei hochladen**:
   - Wähle eine .h5 oder .csv Datei mit EKG-Daten
   - Verwende die erstellten Beispiel-Dateien zum Testen
3. **Modell wählen**:
   - Empfohlen: "Primary Model (ohne Demografie)" für beste Ergebnisse ohne zusätzliche Daten
4. **Analyse starten**: Klicke auf "Analyse starten"
5. **Ergebnisse ansehen**:
   - Hypnogramm
   - Detaillierte Statistiken
   - Schlafstadien-Verteilung

## 🎯 Beispiel-Workflow

### Mit H5-Datei (einfachste Option)

```bash
# 1. Beispiel-Daten erstellen
python create_example_data.py

# 2. In der Web-App:
# - Datei auswählen: example_data/example_no_demographics.h5
# - Modell: "Primary Model (ohne Demografie)"
# - Klick auf "Analyse starten"
```

### Mit CSV-Datei

```bash
# 1. Beispiel-Daten erstellen
python create_example_data.py

# 2. In der Web-App:
# - Datei auswählen: example_data/example.csv
# - Modell: "Primary Model (ohne Demografie)"
# - CSV Optionen:
#   * Sampling Rate: 256 Hz
#   * Midnight Offset: 0
# - Klick auf "Analyse starten"
```

### Mit eigenen Daten

**Voraussetzungen für EKG-Daten:**
- Sampling Rate: 256 Hz
- Normalisiert auf [-1, 1]
- Gefiltert (Baseline-Drift entfernt)
- Epochenlänge: 30 Sekunden = 7680 Samples

**H5-Format:**
```python
import h5py
import numpy as np

with h5py.File('my_data.h5', 'w') as f:
    f.create_dataset('ecgs', data=your_ecg_array)  # Shape: (n_epochs, 7680)
    f.create_dataset('midnight_offset', data=0.0)
```

**CSV-Format:**
- Eine Spalte mit EKG-Werten
- Wird automatisch in Epochen aufgeteilt
- Automatische Normalisierung

## 🔧 GPU-Unterstützung aktivieren

Für schnellere Verarbeitung mit CUDA:

```bash
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu121
```

Die App erkennt automatisch verfügbare GPUs.

## 📊 Was bekomme ich?

### Für jedes Schlafstadium (Wake, N1, N2, N3, REM):

- ⏰ **Stunden** und **Minuten**
- 📈 **Prozent der Gesamtaufzeichnung**
- 💤 **Prozent des Gesamtschlafes**

### Zusätzliche Metriken:

- 🌙 **Gesamtschlafzeit**
- 🎯 **Schlafeffizienz**
- 🌊 **Tiefschlaf (N3)**
- 💭 **REM-Schlaf**
- 😴 **NREM-Schlaf** (N1 + N2 + N3)

### Visualisierungen:

- 📈 **Hypnogramm**: Schlafverlauf über die Nacht
- 🥧 **Verteilungsdiagramm**: Prozentuale Verteilung der Stadien

## ❓ Häufige Fragen

### Welches Modell soll ich verwenden?

- **Ohne demografische Daten**: "Primary Model (ohne Demografie)" - κ=0.718
- **Mit Alter & Geschlecht**: "Primary Model (mit Demografie)" - κ=0.724
- **Für Echtzeit**: "Real-time Model" - κ=0.703

### Was bedeutet κ (Kappa)?

Cohen's Kappa ist ein Maß für die Übereinstimmung:
- **κ = 0.724**: Übereinstimmung mit Experten-Scoring (sehr gut!)
- Werte über 0.60 gelten als substanzielle Übereinstimmung

### Meine Datei wird nicht akzeptiert

**Für H5-Dateien:**
- Prüfe ob 'ecgs' Dataset vorhanden ist
- Shape muss (epochs, 7680) sein
- Werte sollten in [-1, 1] liegen

**Für CSV-Dateien:**
- Mindestens 7680 Zeilen benötigt (eine Epoche)
- Eine Spalte mit EKG-Werten
- Automatische Normalisierung wird angewendet

### Die Analyse dauert lange

- **CPU-Modus**: Kann einige Minuten dauern
- **GPU-Modus**: Deutlich schneller (Sekunden)
- **Große Dateien**: Proportional zur Anzahl der Epochen

## 🎓 Nächste Schritte

1. ✅ Teste mit Beispiel-Daten
2. ✅ Lade eigene EKG-Daten hoch
3. ✅ Vergleiche verschiedene Modelle
4. ✅ Exportiere Ergebnisse als JSON
5. ✅ Lies das vollständige README für Details

## 📞 Hilfe

Bei Problemen:
1. Prüfe die Konsolen-Ausgabe des Servers
2. Sieh dir das vollständige README.md an
3. Prüfe die Browser-Konsole (F12) für Frontend-Fehler

---

**Viel Erfolg mit der ECG Sleep Staging App! 🫀💤**
