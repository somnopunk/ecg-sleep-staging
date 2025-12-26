// ECG Sleep Staging Web App - Frontend Logic

let currentResults = null;

// Model descriptions
const modelDescriptions = {
    'primary': 'Best performance (κ=0.724), requires age and sex',
    'primary_no_demographics': 'Near-best performance (κ=0.718), no demographics needed',
    'realtime': 'Optimized for streaming (κ=0.703)'
};

// Models requiring demographics
const modelsRequiringDemographics = ['primary', 'realtime'];

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    setupEventListeners();
    checkHealth();
});

function setupEventListeners() {
    // File input
    const fileInput = document.getElementById('fileInput');
    fileInput.addEventListener('change', handleFileSelect);

    // Model selection
    const modelSelect = document.getElementById('modelSelect');
    modelSelect.addEventListener('change', handleModelChange);

    // Form submission
    const uploadForm = document.getElementById('uploadForm');
    uploadForm.addEventListener('submit', handleSubmit);

    // Download button
    const downloadBtn = document.getElementById('downloadBtn');
    if (downloadBtn) {
        downloadBtn.addEventListener('click', downloadResults);
    }
}

function handleFileSelect(e) {
    const file = e.target.files[0];
    if (file) {
        const fileName = document.getElementById('fileName');
        fileName.textContent = file.name;

        // Show CSV options if CSV file
        const csvOptions = document.getElementById('csvOptions');
        if (file.name.toLowerCase().endsWith('.csv')) {
            csvOptions.style.display = 'block';
        } else {
            csvOptions.style.display = 'none';
        }
    }
}

function handleModelChange(e) {
    const selectedModel = e.target.value;
    const description = modelDescriptions[selectedModel];
    const modelDescription = document.getElementById('modelDescription');
    modelDescription.textContent = description;

    // Show/hide demographics section
    const demographicsSection = document.getElementById('demographicsSection');
    if (modelsRequiringDemographics.includes(selectedModel)) {
        demographicsSection.style.display = 'block';
    } else {
        demographicsSection.style.display = 'none';
    }
}

async function handleSubmit(e) {
    e.preventDefault();

    const fileInput = document.getElementById('fileInput');
    const file = fileInput.files[0];

    if (!file) {
        showError('Bitte wählen Sie eine Datei aus.');
        return;
    }

    // Prepare form data
    const formData = new FormData();
    formData.append('file', file);
    formData.append('model', document.getElementById('modelSelect').value);

    // Add demographics if provided
    const sex = document.getElementById('sexInput').value;
    const age = document.getElementById('ageInput').value;
    if (sex !== '') formData.append('sex', sex);
    if (age !== '') formData.append('age', age);

    // Add CSV options if CSV file
    if (file.name.toLowerCase().endsWith('.csv')) {
        formData.append('sampling_rate', document.getElementById('samplingRateInput').value);
        formData.append('midnight_offset', document.getElementById('midnightOffsetInput').value);
    }

    // Show progress
    showProgress();

    try {
        const response = await fetch('/api/predict', {
            method: 'POST',
            body: formData
        });

        const data = await response.json();

        if (response.ok && data.success) {
            currentResults = data;
            displayResults(data);
        } else {
            showError(data.error || 'Ein unbekannter Fehler ist aufgetreten.');
        }
    } catch (error) {
        showError('Netzwerkfehler: ' + error.message);
    } finally {
        hideProgress();
    }
}

function showProgress() {
    const submitBtn = document.getElementById('submitBtn');
    submitBtn.disabled = true;
    submitBtn.querySelector('.btn-text').style.display = 'none';
    submitBtn.querySelector('.btn-loader').style.display = 'flex';

    const progressSection = document.getElementById('progressSection');
    progressSection.style.display = 'block';
}

function hideProgress() {
    const submitBtn = document.getElementById('submitBtn');
    submitBtn.disabled = false;
    submitBtn.querySelector('.btn-text').style.display = 'block';
    submitBtn.querySelector('.btn-loader').style.display = 'none';

    const progressSection = document.getElementById('progressSection');
    progressSection.style.display = 'none';
}

function displayResults(data) {
    // Hide error section
    document.getElementById('errorSection').style.display = 'none';

    // Show results section
    const resultsSection = document.getElementById('resultsSection');
    resultsSection.style.display = 'block';

    // Scroll to results
    resultsSection.scrollIntoView({ behavior: 'smooth' });

    // Display summary
    displaySummary(data);

    // Display hypnogram
    displayHypnogram(data.hypnogram);

    // Display sleep stages table
    displaySleepStagesTable(data.statistics);

    // Display additional metrics
    displayAdditionalMetrics(data.statistics);

    // Display stage distribution chart
    displayStageDistribution(data.statistics);
}

function displaySummary(data) {
    document.getElementById('usedModel').textContent = data.model;
    document.getElementById('modelKappa').textContent = data.model_kappa.toFixed(3);

    const stats = data.statistics;
    document.getElementById('totalTime').textContent =
        `${stats.total.hours.toFixed(2)}h (${stats.total.minutes.toFixed(0)} min)`;
    document.getElementById('totalSleep').textContent =
        `${stats.total_sleep.hours.toFixed(2)}h (${stats.total_sleep.minutes.toFixed(0)} min)`;
    document.getElementById('sleepEfficiency').textContent =
        `${stats.sleep_efficiency.toFixed(1)}%`;
}

function displayHypnogram(hypnogram) {
    const trace = {
        x: hypnogram.x,
        y: hypnogram.y,
        type: 'scatter',
        mode: 'lines',
        line: {
            color: '#2563eb',
            width: 2,
            shape: 'hv'
        },
        fill: 'tozeroy',
        fillcolor: 'rgba(37, 99, 235, 0.1)'
    };

    const layout = {
        title: 'Schlafverlauf über die Nacht',
        xaxis: {
            title: 'Epoch (30 Sekunden)',
            showgrid: true,
            gridcolor: '#e2e8f0'
        },
        yaxis: {
            title: 'Schlafstadium',
            ticktext: hypnogram.labels,
            tickvals: [0, 1, 2, 3, 4],
            showgrid: true,
            gridcolor: '#e2e8f0'
        },
        plot_bgcolor: '#ffffff',
        paper_bgcolor: '#ffffff',
        margin: { t: 50, r: 50, b: 50, l: 80 },
        hovermode: 'closest'
    };

    const config = {
        responsive: true,
        displayModeBar: true,
        displaylogo: false
    };

    Plotly.newPlot('hypnogram', [trace], layout, config);
}

function displaySleepStagesTable(stats) {
    const stages = [
        { name: 'Wake', key: 'Wake', class: 'stage-wake', icon: '👁️' },
        { name: 'N1', key: 'N1', class: 'stage-n1', icon: '😌' },
        { name: 'N2', key: 'N2', class: 'stage-n2', icon: '😴' },
        { name: 'N3', key: 'N3', class: 'stage-n3', icon: '🌊' },
        { name: 'REM', key: 'REM', class: 'stage-rem', icon: '💭' }
    ];

    const tbody = document.getElementById('sleepStagesTable');
    tbody.innerHTML = '';

    stages.forEach(stage => {
        const row = document.createElement('tr');

        const epochs = stats.stage_counts[stage.key];
        const hours = stats.stage_hours[stage.key];
        const minutes = stats.stage_minutes[stage.key];
        const recordingPercent = stats.stage_percentages[stage.key];
        const sleepPercent = stats.sleep_stage_percentages[stage.key] || 0;

        row.innerHTML = `
            <td>
                <span class="stage-badge ${stage.class}">
                    ${stage.icon} ${stage.name}
                </span>
            </td>
            <td>${epochs}</td>
            <td>${hours.toFixed(2)}h</td>
            <td>${minutes.toFixed(1)} min</td>
            <td>${recordingPercent.toFixed(1)}%</td>
            <td>${sleepPercent.toFixed(1)}%</td>
        `;

        tbody.appendChild(row);
    });
}

function displayAdditionalMetrics(stats) {
    document.getElementById('nremTime').textContent =
        `${stats.nrem.hours.toFixed(2)}h (${stats.nrem.minutes.toFixed(0)} min)`;
    document.getElementById('deepSleepTime').textContent =
        `${stats.deep_sleep.hours.toFixed(2)}h (${stats.deep_sleep.minutes.toFixed(0)} min)`;
    document.getElementById('remTime').textContent =
        `${stats.rem.hours.toFixed(2)}h (${stats.rem.minutes.toFixed(0)} min)`;
    document.getElementById('wakeTime').textContent =
        `${stats.stage_hours.Wake.toFixed(2)}h (${stats.stage_minutes.Wake.toFixed(0)} min)`;
}

function displayStageDistribution(stats) {
    const data = [{
        values: [
            stats.stage_counts.Wake,
            stats.stage_counts.N1,
            stats.stage_counts.N2,
            stats.stage_counts.N3,
            stats.stage_counts.REM
        ],
        labels: ['Wake', 'N1', 'N2', 'N3', 'REM'],
        type: 'pie',
        marker: {
            colors: ['#ef4444', '#10b981', '#3b82f6', '#8b5cf6', '#f59e0b']
        },
        textinfo: 'label+percent',
        textposition: 'auto',
        hovertemplate: '<b>%{label}</b><br>' +
                       'Epochen: %{value}<br>' +
                       'Prozent: %{percent}<br>' +
                       '<extra></extra>'
    }];

    const layout = {
        title: 'Verteilung der Schlafstadien (Anzahl Epochen)',
        showlegend: true,
        height: 400,
        margin: { t: 50, r: 50, b: 50, l: 50 },
        paper_bgcolor: '#ffffff'
    };

    const config = {
        responsive: true,
        displayModeBar: false,
        displaylogo: false
    };

    Plotly.newPlot('stageDistribution', data, layout, config);
}

function downloadResults() {
    if (!currentResults) return;

    const dataStr = JSON.stringify(currentResults, null, 2);
    const blob = new Blob([dataStr], { type: 'application/json' });
    const url = URL.createObjectURL(blob);

    const a = document.createElement('a');
    a.href = url;
    a.download = `sleep_staging_results_${new Date().toISOString().split('T')[0]}.json`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
}

function showError(message) {
    document.getElementById('errorMessage').textContent = message;
    document.getElementById('errorSection').style.display = 'block';
    document.getElementById('resultsSection').style.display = 'none';

    // Scroll to error
    document.getElementById('errorSection').scrollIntoView({ behavior: 'smooth' });
}

async function checkHealth() {
    try {
        const response = await fetch('/api/health');
        const data = await response.json();
        console.log('Health check:', data);
    } catch (error) {
        console.error('Health check failed:', error);
    }
}

// Format time helper
function formatTime(hours) {
    const h = Math.floor(hours);
    const m = Math.round((hours - h) * 60);
    return `${h}h ${m}m`;
}
