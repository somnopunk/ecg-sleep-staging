# ECG Sleep Staging Web Application 🫀💤

Eine vollständig funktionsfähige Web-Applikation für Expert-Level Schlafstadien-Klassifikation aus EKG-Daten (Cardiosomnography).

## 🌟 Features

- ✅ **Datei-Upload**: Unterstützt .h5 und .csv Dateien mit EKG-Daten
- ✅ **Modell-Auswahl**: Wähle zwischen 3 vortrainierten Modellen
- ✅ **Automatische Analyse**: Vollständige Schlafstadien-Klassifikation (Wake, N1, N2, N3, REM)
- ✅ **Detaillierte Statistiken**: Stunden, Minuten, Prozente für jedes Schlafstadium
- ✅ **Visualisierungen**: Hypnogramm und Verteilungsdiagramme
- ✅ **Export**: Ergebnisse als JSON herunterladen
- ✅ **Browser-basiert**: Moderne, responsive Web-Oberfläche

## 📋 Voraussetzungen

- Python 3.12 oder höher
- CUDA-fähige GPU (optional, für schnellere Verarbeitung)

## 🚀 Installation

### 1. Repository klonen

```bash
cd ecg-sleep-staging/webapp
```

### 2. Virtuelle Umgebung erstellen (empfohlen)

```bash
python -m venv venv

# Linux/Mac
source venv/bin/activate

# Windows
venv\Scripts\activate
```

### 3. Abhängigkeiten installieren

**Für CPU:**
```bash
pip install -r requirements.txt
```

**Für GPU (CUDA 12.1):**
```bash
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu121
pip install -r requirements.txt
```

### 4. Web-App starten

```bash
python app.py
```

Die Anwendung läuft nun auf: **http://localhost:5000**

## 📖 Verwendung

### 1. Datei hochladen

**H5-Dateien (.h5 / .hdf5):**
- Die Datei muss folgende Datasets enthalten:
  - `ecgs`: (epochs × 7680) - EKG-Daten, normalisiert auf [-1, 1]
  - `midnight_offset`: Zeitversatz zu Mitternacht (optional)
  - `demographics`: [sex, age/100] - Nur für Modelle mit Demografie (optional)

**CSV-Dateien (.csv):**
- Eine Spalte mit EKG-Rohdaten
- Wird automatisch in 30-Sekunden-Epochen aufgeteilt (7680 Samples @ 256 Hz)
- Automatische Normalisierung auf [-1, 1]

### 2. Modell auswählen

**Primary Model (ohne Demografie)** - κ=0.718 ⭐ Empfohlen
- Beste Performance ohne demografische Daten
- Benötigt nur EKG-Daten

**Primary Model (mit Demografie)** - κ=0.724
- Höchste Genauigkeit
- Benötigt Alter und Geschlecht

**Real-time Model** - κ=0.703
- Optimiert für Streaming-Daten
- Etwas niedrigere Genauigkeit

### 3. Demografische Daten (optional)

Wenn das gewählte Modell Demografie benötigt:
- **Geschlecht**: Weiblich (0) oder Männlich (1)
- **Alter**: In Jahren (z.B. 35)

### 4. CSV-Optionen (nur bei CSV-Upload)

- **Sampling Rate**: Standard 256 Hz (EKG-Abtastrate)
- **Midnight Offset**: Zeitversatz zu Mitternacht
  - 0 = Mitternacht
  - -0.125 = 21:00 Uhr (3h vor Mitternacht)
  - +0.125 = 03:00 Uhr (3h nach Mitternacht)

### 5. Analyse starten

Klicke auf **"Analyse starten"** und warte, bis die Verarbeitung abgeschlossen ist.

## 📊 Ergebnisse

Die Web-App liefert folgende Analysen:

### Zusammenfassung
- Verwendetes Modell und Genauigkeit (Cohen's Kappa)
- Gesamtaufzeichnungszeit
- Gesamtschlafzeit
- Schlafeffizienz (%)

### Hypnogramm
- Grafische Darstellung des Schlafverlaufs über die Nacht
- Zeigt Wechsel zwischen Schlafstadien

### Schlafstadien-Tabelle
Für jedes Stadium (Wake, N1, N2, N3, REM):
- Anzahl Epochen
- Dauer in Stunden
- Dauer in Minuten
- Prozent der Gesamtaufzeichnung
- Prozent des Gesamtschlafes

### Zusätzliche Metriken
- **NREM Schlaf**: N1 + N2 + N3
- **Tiefschlaf**: N3 (Slow Wave Sleep)
- **REM Schlaf**: Rapid Eye Movement
- **Wachzeit**: Wake

### Verteilungsdiagramm
- Pie Chart mit prozentualer Verteilung aller Schlafstadien

## 🗂️ Projektstruktur

```
webapp/
├── app.py                    # Flask Backend
├── utils.py                  # Datenverarbeitungs-Utilities
├── requirements.txt          # Python-Abhängigkeiten
├── README.md                 # Diese Datei
├── templates/
│   └── index.html           # HTML-Frontend
└── static/
    ├── css/
    │   └── style.css        # Styling
    └── js/
        └── app.js           # JavaScript-Logik
```

## 🔧 API-Endpunkte

Die Web-App stellt folgende REST-API Endpunkte bereit:

### `GET /api/models`
Liste aller verfügbaren Modelle

### `POST /api/predict`
Führt Schlafstadien-Vorhersage durch

**Form Data:**
- `file`: Hochgeladene Datei (.h5 oder .csv)
- `model`: Modell-Key (primary, primary_no_demographics, realtime)
- `sex`: Geschlecht (0/1, optional)
- `age`: Alter in Jahren (optional)
- `sampling_rate`: Sampling Rate für CSV (Standard: 256)
- `midnight_offset`: Zeitversatz (Standard: 0)

**Antwort:**
```json
{
  "success": true,
  "model": "Primary Model (no demographics)",
  "model_kappa": 0.718,
  "statistics": {
    "total": {...},
    "total_sleep": {...},
    "stage_counts": {...},
    "stage_hours": {...},
    "stage_minutes": {...},
    "stage_percentages": {...},
    ...
  },
  "hypnogram": {...},
  "predictions": [...]
}
```

### `GET /api/health`
Health Check Endpunkt

## 📝 Beispiel-Daten

### CSV-Format (Beispiel)
```csv
ecg
0.123
0.156
0.189
...
```

Die CSV sollte mindestens 7680 Zeilen für eine Epoche (30 Sekunden) enthalten.

### H5-Format (Python)
```python
import h5py
import numpy as np

# Erstelle H5-Datei
with h5py.File('example.h5', 'w') as f:
    # EKG-Daten (z.B. 100 Epochen)
    ecgs = np.random.randn(100, 7680) * 0.5  # Normalisiert
    f.create_dataset('ecgs', data=ecgs)

    # Demografie (optional)
    demographics = np.array([[1], [0.35]])  # Männlich, 35 Jahre
    f.create_dataset('demographics', data=demographics)

    # Midnight Offset (optional)
    f.create_dataset('midnight_offset', data=0.0)
```

## 🛠️ Fehlerbehebung

### Problem: Modell nicht gefunden
**Lösung**: Stelle sicher, dass du im `ecg-sleep-staging` Verzeichnis bist und die Modelle unter `your_own_data/` existieren.

### Problem: CUDA out of memory
**Lösung**:
- Verwende CPU-Modus (PyTorch erkennt automatisch)
- Reduziere die Anzahl der Epochen in deiner Datei
- Verwende kleinere Batch-Sizes

### Problem: CSV wird nicht korrekt gelesen
**Lösung**:
- Überprüfe das CSV-Format (eine Spalte mit EKG-Werten)
- Stelle sicher, dass die Sampling Rate korrekt ist (Standard: 256 Hz)
- Datei sollte mindestens 7680 Zeilen haben

### Problem: "ECG data should be in range [-1, 1]"
**Lösung**: Die automatische Normalisierung sollte dies beheben. Wenn der Fehler weiterhin auftritt, prüfe ob die EKG-Daten plausible Werte haben.

## ⚠️ Wichtige Hinweise

- **Nur für Forschungszwecke**: Diese Anwendung ist nicht für klinische Diagnosen validiert
- **Datenqualität**: Die Genauigkeit hängt stark von der Qualität der EKG-Daten ab
- **Normalisierung**: EKG-Daten müssen gefiltert und normalisiert sein
- **Epochenlänge**: Fest auf 30 Sekunden @ 256 Hz (7680 Samples)

## 📚 Referenzen

Jones et al., "Expert-level sleep staging using an electrocardiography-only feed-forward neural network"
*Computers in Biology and Medicine*, 2024

## 📄 Lizenz

GNU Affero General Public License v3.0 (siehe LICENSE im Hauptverzeichnis)

## 🤝 Unterstützung

Bei Fragen oder Problemen, siehe:
- Haupt-README im Repository-Root
- Original-Publikation für technische Details
- Issues im GitHub Repository

---

**Entwickelt für das ECG Sleep Staging Repository**
