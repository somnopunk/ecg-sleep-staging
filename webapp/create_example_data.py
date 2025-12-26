"""
Erstellt Beispiel-Dateien zum Testen der ECG Sleep Staging Web App

ACHTUNG: Dies sind synthetische Daten nur zum Testen!
Für echte Analysen verwenden Sie echte EKG-Aufnahmen.
"""

import numpy as np
import h5py
import pandas as pd
from pathlib import Path


def create_example_h5(filename: str, n_epochs: int = 100, with_demographics: bool = True):
    """
    Erstellt eine Beispiel-H5-Datei mit synthetischen EKG-Daten.

    Args:
        filename: Ausgabedateiname
        n_epochs: Anzahl der 30-Sekunden-Epochen
        with_demographics: Ob demografische Daten hinzugefügt werden sollen
    """
    print(f"Erstelle {filename} mit {n_epochs} Epochen...")

    # Simuliere EKG-Daten (synthetisch, nur zum Testen!)
    # In der Realität würden hier gefilterte und normalisierte EKG-Daten stehen
    ecgs = np.zeros((n_epochs, 7680))

    for i in range(n_epochs):
        # Simuliere einen Basis-EKG-Verlauf mit P-QRS-T-Wellen
        t = np.linspace(0, 30, 7680)  # 30 Sekunden

        # Herzfrequenz: 60 bpm (1 Hz)
        heart_rate = 1.0 + 0.1 * np.sin(2 * np.pi * 0.01 * i)  # Leichte Variation

        # Basis-EKG-Signal
        ecg = np.zeros_like(t)

        # Simuliere Herzschläge
        for beat in range(int(30 * heart_rate)):
            beat_time = beat / heart_rate
            beat_idx = int(beat_time * 256)  # 256 Hz sampling rate

            if beat_idx + 100 < len(ecg):
                # P-Welle
                ecg[beat_idx:beat_idx+20] += 0.1 * np.sin(np.linspace(0, np.pi, 20))

                # QRS-Komplex
                ecg[beat_idx+30:beat_idx+50] += 0.8 * np.sin(np.linspace(0, np.pi, 20))

                # T-Welle
                ecg[beat_idx+60:beat_idx+90] += 0.2 * np.sin(np.linspace(0, np.pi, 30))

        # Füge etwas Rauschen hinzu
        noise = np.random.normal(0, 0.02, len(t))
        ecg += noise

        # Normalisiere auf [-1, 1]
        if ecg.max() - ecg.min() > 0:
            ecg = 2 * (ecg - ecg.min()) / (ecg.max() - ecg.min()) - 1
            ecg = ecg * 0.5  # Skaliere auf [-0.5, 0.5] für realistischere Werte

        ecgs[i] = ecg

    # Erstelle H5-Datei
    with h5py.File(filename, 'w') as f:
        f.create_dataset('ecgs', data=ecgs, compression='gzip')

        if with_demographics:
            # Beispiel: Männlich, 35 Jahre
            demographics = np.array([[1.0], [0.35]])
            f.create_dataset('demographics', data=demographics)

        # Midnight offset: 3 Uhr nachts (0.125 = 3/24)
        f.create_dataset('midnight_offset', data=0.125)

    print(f"✅ {filename} erstellt!")
    print(f"   - {n_epochs} Epochen ({n_epochs * 30 / 60:.1f} Minuten)")
    print(f"   - EKG-Datenbereich: [{ecgs.min():.3f}, {ecgs.max():.3f}]")
    if with_demographics:
        print(f"   - Mit demografischen Daten (Männlich, 35 Jahre)")
    print()


def create_example_csv(filename: str, duration_minutes: int = 50):
    """
    Erstellt eine Beispiel-CSV-Datei mit synthetischen EKG-Daten.

    Args:
        filename: Ausgabedateiname
        duration_minutes: Dauer in Minuten
    """
    print(f"Erstelle {filename} mit {duration_minutes} Minuten Aufnahme...")

    # Anzahl Samples: duration_minutes * 60 seconds * 256 Hz
    n_samples = duration_minutes * 60 * 256

    # Simuliere EKG-Signal
    t = np.linspace(0, duration_minutes * 60, n_samples)
    ecg = np.zeros_like(t)

    # Herzfrequenz: 65 bpm
    heart_rate = 65 / 60  # Hz

    # Simuliere Herzschläge
    n_beats = int(duration_minutes * 65)
    for beat in range(n_beats):
        beat_time = beat / heart_rate
        beat_idx = int(beat_time * 256)

        if beat_idx + 100 < len(ecg):
            # P-Welle
            ecg[beat_idx:beat_idx+20] += 0.1 * np.sin(np.linspace(0, np.pi, 20))

            # QRS-Komplex
            ecg[beat_idx+30:beat_idx+50] += 0.8 * np.sin(np.linspace(0, np.pi, 20))

            # T-Welle
            ecg[beat_idx+60:beat_idx+90] += 0.2 * np.sin(np.linspace(0, np.pi, 30))

    # Füge Rauschen hinzu
    noise = np.random.normal(0, 0.02, len(t))
    ecg += noise

    # Erstelle DataFrame
    df = pd.DataFrame({'ecg': ecg})

    # Speichere als CSV
    df.to_csv(filename, index=False)

    print(f"✅ {filename} erstellt!")
    print(f"   - {n_samples} Samples ({duration_minutes} Minuten @ 256 Hz)")
    print(f"   - {n_samples // 7680} Epochen")
    print()


def main():
    """Erstellt alle Beispiel-Dateien."""
    print("=" * 60)
    print("Erstelle Beispiel-Dateien für ECG Sleep Staging Web App")
    print("=" * 60)
    print()
    print("⚠️  WICHTIG: Dies sind synthetische Test-Daten!")
    print("Für echte Analysen verwenden Sie echte EKG-Aufnahmen.")
    print()

    # Erstelle example_data Verzeichnis
    output_dir = Path('example_data')
    output_dir.mkdir(exist_ok=True)

    # H5-Datei mit Demografie
    create_example_h5(
        output_dir / 'example_with_demographics.h5',
        n_epochs=100,
        with_demographics=True
    )

    # H5-Datei ohne Demografie
    create_example_h5(
        output_dir / 'example_no_demographics.h5',
        n_epochs=100,
        with_demographics=False
    )

    # CSV-Datei
    create_example_csv(
        output_dir / 'example.csv',
        duration_minutes=50
    )

    print("=" * 60)
    print("✅ Alle Beispiel-Dateien erfolgreich erstellt!")
    print()
    print("Dateien befinden sich in: ./example_data/")
    print()
    print("Verwenden Sie diese Dateien zum Testen der Web-App:")
    print("1. example_with_demographics.h5 - Für Modelle MIT Demografie")
    print("2. example_no_demographics.h5 - Für Modelle OHNE Demografie")
    print("3. example.csv - CSV-Beispiel (benötigt manuelle Demografie-Eingabe)")
    print("=" * 60)


if __name__ == '__main__':
    main()
