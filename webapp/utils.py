"""
Utility functions for ECG Sleep Staging Web App
Handles data processing for .h5 and .csv file formats
"""

import numpy as np
import h5py
import pandas as pd
from typing import Dict, Tuple, Optional
import io


def process_h5_file(file_content: bytes) -> Dict[str, np.ndarray]:
    """
    Process uploaded .h5 file and extract required datasets.

    Args:
        file_content: Raw bytes from uploaded file

    Returns:
        Dictionary containing ecgs, demographics (optional), and midnight_offset
    """
    data = {}

    with h5py.File(io.BytesIO(file_content), 'r') as f:
        # Required: ECG data
        if 'ecgs' not in f:
            raise ValueError("H5 file must contain 'ecgs' dataset")

        data['ecgs'] = f['ecgs'][:]

        # Validate ECG shape (epochs × 7680)
        if len(data['ecgs'].shape) != 2 or data['ecgs'].shape[1] != 7680:
            raise ValueError(f"ECG data must have shape (epochs, 7680), got {data['ecgs'].shape}")

        # Validate ECG range [-1, 1]
        if data['ecgs'].min() < -1.5 or data['ecgs'].max() > 1.5:
            raise ValueError(f"ECG data should be in range [-1, 1], got [{data['ecgs'].min()}, {data['ecgs'].max()}]")

        # Optional: Demographics (sex, age)
        if 'demographics' in f:
            data['demographics'] = f['demographics'][:]
        else:
            data['demographics'] = None

        # Required: Midnight offset
        if 'midnight_offset' in f:
            data['midnight_offset'] = float(f['midnight_offset'][()])
        else:
            # Default to 0 if not provided
            data['midnight_offset'] = 0.0

    return data


def process_csv_file(file_content: bytes, sampling_rate: int = 256,
                     has_demographics: bool = False,
                     sex: Optional[int] = None,
                     age: Optional[float] = None,
                     midnight_offset: Optional[float] = None) -> Dict[str, np.ndarray]:
    """
    Process uploaded .csv file containing ECG data.

    Args:
        file_content: Raw bytes from uploaded CSV file
        sampling_rate: Expected sampling rate (default: 256 Hz)
        has_demographics: Whether demographics are provided
        sex: Sex (0=female, 1=male)
        age: Age in years
        midnight_offset: Time offset to midnight

    Returns:
        Dictionary containing ecgs, demographics (optional), and midnight_offset
    """
    # Read CSV
    try:
        df = pd.read_csv(io.BytesIO(file_content))
    except Exception as e:
        raise ValueError(f"Failed to read CSV file: {str(e)}")

    # Assume first column is ECG data (or column named 'ecg', 'ECG', 'signal', etc.)
    ecg_column = None
    for col in ['ecg', 'ECG', 'signal', 'Signal', 'ekg', 'EKG']:
        if col in df.columns:
            ecg_column = col
            break

    if ecg_column is None:
        # Use first column
        ecg_column = df.columns[0]

    ecg_signal = df[ecg_column].values

    # Split into 30-second epochs (7680 samples at 256 Hz)
    epoch_length = 30 * sampling_rate  # 7680 samples
    n_epochs = len(ecg_signal) // epoch_length

    if n_epochs == 0:
        raise ValueError(f"CSV file too short. Need at least {epoch_length} samples for one epoch.")

    # Truncate to complete epochs
    ecg_signal = ecg_signal[:n_epochs * epoch_length]

    # Reshape into epochs
    ecgs = ecg_signal.reshape(n_epochs, epoch_length)

    # Normalize to [-1, 1] range
    ecgs = normalize_ecg(ecgs)

    data = {'ecgs': ecgs}

    # Add demographics if provided
    if has_demographics and sex is not None and age is not None:
        data['demographics'] = np.array([[sex], [age / 100.0]])
    else:
        data['demographics'] = None

    # Add midnight offset
    data['midnight_offset'] = midnight_offset if midnight_offset is not None else 0.0

    return data


def normalize_ecg(ecg_data: np.ndarray) -> np.ndarray:
    """
    Normalize ECG data to [-1, 1] range with median ~0.

    Args:
        ecg_data: Raw ECG data (epochs × samples)

    Returns:
        Normalized ECG data
    """
    # Remove DC offset (center around 0)
    ecg_centered = ecg_data - np.median(ecg_data)

    # Find the 99th percentile for robust normalization
    p99 = np.percentile(np.abs(ecg_centered), 99)

    if p99 > 0:
        # Normalize to approximately [-1, 1]
        ecg_normalized = ecg_centered / p99

        # Clip to ensure range
        ecg_normalized = np.clip(ecg_normalized, -1.0, 1.0)
    else:
        ecg_normalized = ecg_centered

    return ecg_normalized.astype(np.float32)


def calculate_sleep_statistics(predictions: np.ndarray, epoch_duration: int = 30) -> Dict[str, any]:
    """
    Calculate sleep statistics from predictions.

    Args:
        predictions: Array of predicted sleep stages (0=Wake, 1=N1, 2=N2, 3=N3, 4=REM)
        epoch_duration: Duration of each epoch in seconds (default: 30)

    Returns:
        Dictionary containing sleep statistics
    """
    total_epochs = len(predictions)
    total_minutes = (total_epochs * epoch_duration) / 60.0
    total_hours = total_minutes / 60.0

    # Count epochs per stage
    stage_names = ['Wake', 'N1', 'N2', 'N3', 'REM']
    stage_counts = {}
    stage_minutes = {}
    stage_hours = {}
    stage_percentages = {}

    for stage_idx, stage_name in enumerate(stage_names):
        count = np.sum(predictions == stage_idx)
        minutes = (count * epoch_duration) / 60.0
        hours = minutes / 60.0
        percentage = (count / total_epochs) * 100.0 if total_epochs > 0 else 0.0

        stage_counts[stage_name] = int(count)
        stage_minutes[stage_name] = round(minutes, 2)
        stage_hours[stage_name] = round(hours, 2)
        stage_percentages[stage_name] = round(percentage, 2)

    # Calculate sleep metrics
    total_sleep_epochs = total_epochs - stage_counts['Wake']
    total_sleep_minutes = (total_sleep_epochs * epoch_duration) / 60.0
    total_sleep_hours = total_sleep_minutes / 60.0

    # Sleep efficiency (total sleep time / total recording time)
    sleep_efficiency = (total_sleep_epochs / total_epochs * 100.0) if total_epochs > 0 else 0.0

    # NREM sleep (N1 + N2 + N3)
    nrem_epochs = stage_counts['N1'] + stage_counts['N2'] + stage_counts['N3']
    nrem_minutes = (nrem_epochs * epoch_duration) / 60.0
    nrem_hours = nrem_minutes / 60.0

    # Deep sleep (N3)
    deep_sleep_epochs = stage_counts['N3']
    deep_sleep_minutes = (deep_sleep_epochs * epoch_duration) / 60.0
    deep_sleep_hours = deep_sleep_minutes / 60.0

    # REM sleep
    rem_epochs = stage_counts['REM']
    rem_minutes = (rem_epochs * epoch_duration) / 60.0
    rem_hours = rem_minutes / 60.0

    # Percentage of total sleep (excluding wake)
    sleep_stage_percentages = {}
    for stage_name in ['N1', 'N2', 'N3', 'REM']:
        if total_sleep_epochs > 0:
            sleep_stage_percentages[stage_name] = round(
                (stage_counts[stage_name] / total_sleep_epochs) * 100.0, 2
            )
        else:
            sleep_stage_percentages[stage_name] = 0.0

    return {
        'total': {
            'epochs': total_epochs,
            'minutes': round(total_minutes, 2),
            'hours': round(total_hours, 2)
        },
        'total_sleep': {
            'epochs': total_sleep_epochs,
            'minutes': round(total_sleep_minutes, 2),
            'hours': round(total_sleep_hours, 2)
        },
        'stage_counts': stage_counts,
        'stage_minutes': stage_minutes,
        'stage_hours': stage_hours,
        'stage_percentages': stage_percentages,
        'sleep_stage_percentages': sleep_stage_percentages,
        'sleep_efficiency': round(sleep_efficiency, 2),
        'nrem': {
            'epochs': nrem_epochs,
            'minutes': round(nrem_minutes, 2),
            'hours': round(nrem_hours, 2)
        },
        'deep_sleep': {
            'epochs': deep_sleep_epochs,
            'minutes': round(deep_sleep_minutes, 2),
            'hours': round(deep_sleep_hours, 2)
        },
        'rem': {
            'epochs': rem_epochs,
            'minutes': round(rem_minutes, 2),
            'hours': round(rem_hours, 2)
        }
    }


def create_hypnogram_data(predictions: np.ndarray) -> Dict[str, list]:
    """
    Create data for hypnogram visualization.

    Args:
        predictions: Array of predicted sleep stages

    Returns:
        Dictionary with x and y coordinates for plotting
    """
    # Stage mapping for visualization (higher = more awake)
    stage_to_y = {
        0: 4,  # Wake
        4: 3,  # REM
        1: 2,  # N1
        2: 1,  # N2
        3: 0   # N3
    }

    x_coords = list(range(len(predictions)))
    y_coords = [stage_to_y[int(p)] for p in predictions]

    return {
        'x': x_coords,
        'y': y_coords,
        'labels': ['N3', 'N2', 'N1', 'REM', 'Wake']
    }
