"""
ECG Sleep Staging Web Application
Flask backend for running sleep staging inference
"""

import os
import sys
import json
from pathlib import Path
from flask import Flask, render_template, request, jsonify
from werkzeug.utils import secure_filename
import numpy as np
import torch

# Add parent directory to path to import sleepnet modules
sys.path.insert(0, str(Path(__file__).parent.parent / 'your_own_data' / 'primary_model'))

from sleepnet import SleepNet
from utils import (
    process_h5_file,
    process_csv_file,
    calculate_sleep_statistics,
    create_hypnogram_data
)

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 500 * 1024 * 1024  # 500MB max file size
app.config['UPLOAD_FOLDER'] = '/tmp/ecg_uploads'

# Create upload folder if it doesn't exist
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Global variables for loaded models
MODELS = {}
AVAILABLE_MODELS = {
    'primary': {
        'name': 'Primary Model (with demographics)',
        'path': '../your_own_data/primary_model',
        'checkpoint': 'epoch_0647_kappa_0.724.pt',
        'kappa': 0.724,
        'requires_demographics': True,
        'description': 'Best performance (κ=0.724), requires age and sex'
    },
    'primary_no_demographics': {
        'name': 'Primary Model (no demographics)',
        'path': '../your_own_data/primary_model_no_demographics',
        'checkpoint': 'epoch_0552_kappa_0.718.pt',
        'kappa': 0.718,
        'requires_demographics': False,
        'description': 'Near-best performance (κ=0.718), no demographics needed'
    },
    'realtime': {
        'name': 'Real-time Model',
        'path': '../your_own_data/real-time_model',
        'checkpoint': 'epoch_0637_kappa_0.703.pt',
        'kappa': 0.703,
        'requires_demographics': True,
        'description': 'Optimized for streaming (κ=0.703)'
    }
}


def load_model(model_key: str):
    """Load a model if not already loaded."""
    if model_key in MODELS:
        return MODELS[model_key]

    if model_key not in AVAILABLE_MODELS:
        raise ValueError(f"Unknown model: {model_key}")

    model_info = AVAILABLE_MODELS[model_key]
    model_path = Path(__file__).parent / model_info['path']

    # Load network parameters
    net_params_file = model_path / 'net_params.json'
    if not net_params_file.exists():
        raise FileNotFoundError(f"Network parameters not found: {net_params_file}")

    with open(net_params_file, 'r') as f:
        net_params = json.load(f)

    # Create model
    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    model = SleepNet(
        cnn_params=net_params['cnn_params'],
        dense_params=net_params['dense_params'],
        tcn_params=net_params['tcn_params']
    )

    # Load checkpoint
    checkpoint_file = model_path / model_info['checkpoint']
    if not checkpoint_file.exists():
        raise FileNotFoundError(f"Checkpoint not found: {checkpoint_file}")

    checkpoint = torch.load(checkpoint_file, map_location=device, weights_only=True)
    model.load_state_dict(checkpoint['model_state_dict'])
    model.to(device)
    model.eval()

    MODELS[model_key] = {
        'model': model,
        'device': device,
        'info': model_info
    }

    return MODELS[model_key]


def prepare_batch(data: dict, device: torch.device) -> dict:
    """
    Prepare data batch for model inference.

    Args:
        data: Dictionary with ecgs, demographics, midnight_offset
        device: PyTorch device

    Returns:
        Dictionary with tensors ready for model
    """
    ecgs = torch.from_numpy(data['ecgs']).float().unsqueeze(0)  # Add batch dimension
    n_epochs = ecgs.shape[1]

    # Create demographic features
    if data['demographics'] is not None:
        sex = float(data['demographics'][0][0])
        age_normalized = float(data['demographics'][1][0])
        demographics = torch.tensor([[sex, age_normalized]]).float()
        demographics = demographics.repeat(1, n_epochs, 1)
    else:
        # Use dummy values if no demographics
        demographics = torch.zeros(1, n_epochs, 2).float()

    # Create temporal features
    midnight_offset = data['midnight_offset']

    # Night progress: 0 to 1 from start to end
    night_progress = torch.linspace(0, 1, n_epochs).unsqueeze(0).unsqueeze(-1)

    # Midnight offset: cyclic feature
    midnight_offset_tensor = torch.full((1, n_epochs, 1), midnight_offset).float()

    # Combine additional features
    additional_features = torch.cat([
        demographics,
        night_progress,
        midnight_offset_tensor
    ], dim=2)

    # Move to device
    ecgs = ecgs.to(device)
    additional_features = additional_features.to(device)

    # Create padding mask (no padding for single subject)
    padding_mask = torch.ones(1, n_epochs, dtype=torch.bool, device=device)

    return {
        'ecgs': ecgs,
        'additional_features': additional_features,
        'padding_mask': padding_mask
    }


def run_inference(model_data: dict, data: dict) -> np.ndarray:
    """
    Run sleep stage prediction.

    Args:
        model_data: Loaded model data
        data: Input data dictionary

    Returns:
        Array of predicted sleep stages
    """
    model = model_data['model']
    device = model_data['device']

    # Prepare batch
    batch = prepare_batch(data, device)

    # Run inference
    with torch.no_grad():
        output = model(
            batch['ecgs'],
            batch['additional_features'],
            batch['padding_mask']
        )

        # Get predictions (argmax of softmax)
        predictions = torch.argmax(output, dim=2).cpu().numpy()[0]

    return predictions


@app.route('/')
def index():
    """Render main page."""
    return render_template('index.html', models=AVAILABLE_MODELS)


@app.route('/api/models', methods=['GET'])
def get_models():
    """Get available models."""
    return jsonify({
        'models': AVAILABLE_MODELS,
        'device': 'cuda' if torch.cuda.is_available() else 'cpu'
    })


@app.route('/api/predict', methods=['POST'])
def predict():
    """
    Handle sleep staging prediction request.

    Expected form data:
    - file: ECG data file (.h5 or .csv)
    - model: Model selection key
    - sex: (optional) 0=female, 1=male
    - age: (optional) Age in years
    - midnight_offset: (optional) Time offset to midnight
    - sampling_rate: (optional, for CSV) Sampling rate in Hz
    """
    try:
        # Check if file was uploaded
        if 'file' not in request.files:
            return jsonify({'error': 'No file uploaded'}), 400

        file = request.files['file']
        if file.filename == '':
            return jsonify({'error': 'No file selected'}), 400

        # Get model selection
        model_key = request.form.get('model', 'primary_no_demographics')
        if model_key not in AVAILABLE_MODELS:
            return jsonify({'error': f'Invalid model: {model_key}'}), 400

        # Load model
        try:
            model_data = load_model(model_key)
        except Exception as e:
            return jsonify({'error': f'Failed to load model: {str(e)}'}), 500

        # Read file content
        file_content = file.read()
        filename = secure_filename(file.filename)
        file_ext = os.path.splitext(filename)[1].lower()

        # Process file based on extension
        if file_ext == '.h5' or file_ext == '.hdf5':
            try:
                data = process_h5_file(file_content)
            except Exception as e:
                return jsonify({'error': f'Failed to process H5 file: {str(e)}'}), 400

        elif file_ext == '.csv':
            # Get optional parameters
            sex = request.form.get('sex', type=int)
            age = request.form.get('age', type=float)
            midnight_offset = request.form.get('midnight_offset', type=float, default=0.0)
            sampling_rate = request.form.get('sampling_rate', type=int, default=256)

            has_demographics = sex is not None and age is not None

            try:
                data = process_csv_file(
                    file_content,
                    sampling_rate=sampling_rate,
                    has_demographics=has_demographics,
                    sex=sex,
                    age=age,
                    midnight_offset=midnight_offset
                )
            except Exception as e:
                return jsonify({'error': f'Failed to process CSV file: {str(e)}'}), 400

        else:
            return jsonify({'error': f'Unsupported file format: {file_ext}. Use .h5 or .csv'}), 400

        # Check if demographics are required
        if model_data['info']['requires_demographics'] and data['demographics'] is None:
            return jsonify({
                'error': 'This model requires demographics (age and sex). Please provide them or use a model without demographics.'
            }), 400

        # Run inference
        try:
            predictions = run_inference(model_data, data)
        except Exception as e:
            return jsonify({'error': f'Inference failed: {str(e)}'}), 500

        # Calculate statistics
        statistics = calculate_sleep_statistics(predictions)

        # Create hypnogram data
        hypnogram = create_hypnogram_data(predictions)

        # Return results
        return jsonify({
            'success': True,
            'model': model_data['info']['name'],
            'model_kappa': model_data['info']['kappa'],
            'statistics': statistics,
            'hypnogram': hypnogram,
            'predictions': predictions.tolist()
        })

    except Exception as e:
        return jsonify({'error': f'Unexpected error: {str(e)}'}), 500


@app.route('/api/health', methods=['GET'])
def health():
    """Health check endpoint."""
    return jsonify({
        'status': 'healthy',
        'models_loaded': list(MODELS.keys()),
        'device': 'cuda' if torch.cuda.is_available() else 'cpu'
    })


if __name__ == '__main__':
    print("=" * 80)
    print("ECG Sleep Staging Web Application")
    print("=" * 80)
    print(f"Device: {'CUDA (GPU)' if torch.cuda.is_available() else 'CPU'}")
    print(f"Available models: {', '.join(AVAILABLE_MODELS.keys())}")
    print("=" * 80)
    print("\nStarting server at http://localhost:5000")
    print("Press Ctrl+C to stop\n")

    app.run(host='0.0.0.0', port=5000, debug=True)
