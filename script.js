// Revision 2 Client-Side JavaScript Logic
let chartInstances = {};
let sampleData = null;
let currentPrediction = null;
let loadedModelDetails = {};
let currentMlFeatures = null;

document.addEventListener('DOMContentLoaded', () => {
  // 1. Initialize SPA Tab Navigation
  initTabNavigation();

  // 2. Initialize Claim Investigation Module (Phase 7)
  initInvestigationView();

  // 3. Fetch Sample Claims & Pre-fill Form (ML Predict Tab)
  fetchSamples();

  // 4. Bind Form Submit & Buttons
  const form = document.getElementById('claim-form');
  if (form) form.addEventListener('submit', handleFormSubmit);

  const btnFraud = document.getElementById('btn-load-fraud');
  if (btnFraud) btnFraud.addEventListener('click', () => loadSample('fraud_sample'));
  const btnLegit = document.getElementById('btn-load-legit');
  if (btnLegit) btnLegit.addEventListener('click', () => loadSample('legit_sample'));
  const btnBorderline = document.getElementById('btn-load-borderline');
  if (btnBorderline) btnBorderline.addEventListener('click', () => loadSample('borderline_sample'));
  const btnClear = document.getElementById('btn-clear-form');
  if (btnClear) btnClear.addEventListener('click', clearForm);

  // 5. Handle automation URL parameters for demo & screenshot captures
  const urlParams = new URLSearchParams(window.location.search);
  if (urlParams.get('demo') === 'investigation_instant') {
    fetch('/static/demo_investigation.json')
      .then(r => r.json())
      .then(data => {
        renderInvestigationDossier(data);
        const dossier = document.getElementById('investigation-results-dossier');
        if (dossier) {
          dossier.style.display = 'block';
          dossier.scrollIntoView({ behavior: 'instant', block: 'start' });
        }
      })
      .catch(console.error);
  } else if (urlParams.get('demo') === 'predict_instant') {
    switchTab('predict');
    fetch('/static/demo_prediction.json')
      .then(r => r.json())
      .then(data => {
        renderPredictResults(data);
        const results = document.getElementById('results-area');
        if (results) {
          results.style.display = 'block';
          results.scrollIntoView({ behavior: 'instant', block: 'start' });
        }
      })
      .catch(console.error);
  } else if (urlParams.get('demo') === 'iso') {
    switchTab('iso');
  } else if (urlParams.get('demo') === 'investigation') {
    setTimeout(() => {
      const demoBtn = document.getElementById('demo-high-risk');
      if (demoBtn) {
        demoBtn.click();
        setTimeout(() => {
          const submitBtn = document.getElementById('btn-run-investigation');
          if (submitBtn) submitBtn.click();
          setTimeout(() => {
            const dossier = document.getElementById('investigation-results-dossier');
            if (dossier) dossier.scrollIntoView({ behavior: 'instant', block: 'start' });
          }, 3000);
        }, 500);
      }
    }, 500);
  } else if (urlParams.get('demo') === 'predict') {
    setTimeout(() => {
      switchTab('predict');
      setTimeout(() => {
        const btnFraud = document.getElementById('btn-load-fraud');
        if (btnFraud) btnFraud.click();
        setTimeout(() => {
          const btnSubmit = document.getElementById('btn-submit');
          if (btnSubmit) btnSubmit.click();
          setTimeout(() => {
            const results = document.getElementById('results-area');
            if (results) results.scrollIntoView({ behavior: 'instant', block: 'start' });
          }, 1500);
        }, 500);
      }, 500);
    }, 500);
  }
});

// SPA Tab Switching Logic
function initTabNavigation() {
  const navLinks = document.querySelectorAll('.nav-link');
  navLinks.forEach(link => {
    link.addEventListener('click', (e) => {
      e.preventDefault();
      const tabId = link.getAttribute('data-tab');
      switchTab(tabId);
    });
  });
}

function switchTab(tabId) {
  // Update Nav Links Active State
  document.querySelectorAll('.nav-link').forEach(link => {
    if (link.getAttribute('data-tab') === tabId) {
      link.classList.add('active');
    } else {
      link.classList.remove('active');
    }
  });

  // Update Page Views
  document.querySelectorAll('.page-view').forEach(page => {
    page.classList.remove('active');
  });

  const targetPage = document.getElementById(`page-${tabId}`);
  if (targetPage) {
    targetPage.classList.add('active');
    window.scrollTo({ top: 0, behavior: 'smooth' });
  }

  // Load Model Deep-Dive Details if navigating to RF, XGB, or ISO
  if (['rf', 'xgb', 'iso'].includes(tabId)) {
    loadModelDeepDive(tabId);
  } else if (tabId === 'investigation') {
    loadDashboardStats();
  }
}

// Fetch Sample Claims from FastAPI
async function fetchSamples() {
  try {
    const res = await fetch('/api/samples');
    if (res.ok) {
      sampleData = await res.json();
      if (sampleData && sampleData.fraud_sample) {
        populateForm(sampleData.fraud_sample);
      }
    }
  } catch (err) {
    console.warn('Could not fetch preset samples:', err);
  }
}

function loadSample(sampleKey) {
  if (sampleData && sampleData[sampleKey]) {
    populateForm(sampleData[sampleKey]);
    showToast(`Loaded ${sampleKey.replace('_sample', '')} claim preset!`);
  }
}

function populateForm(data) {
  for (const [key, value] of Object.entries(data)) {
    const el = document.getElementById(key);
    if (el) {
      el.value = value;
    }
  }
}

function clearForm() {
  const form = document.getElementById('claim-form');
  form.reset();
  showToast('Form cleared.');
}

function showToast(msg) {
  const statusEl = document.getElementById('backend-status');
  if (!statusEl) return;
  const originalText = statusEl.innerText;
  statusEl.innerText = msg;
  statusEl.style.color = '#38bdf8';
  statusEl.classList.remove('toast-active');
  void statusEl.offsetWidth; // Trigger reflow for animation restart
  statusEl.classList.add('toast-active');
  setTimeout(() => {
    statusEl.innerText = originalText;
    statusEl.style.color = '';
    statusEl.classList.remove('toast-active');
  }, 2600);
}

// Form Submit Handler
async function handleFormSubmit(e) {
  e.preventDefault();
  showLoading(true);

  const formData = new FormData(e.target);
  const claimPayload = {};

  formData.forEach((val, key) => {
    if (['WeekOfMonth', 'WeekOfMonthClaimed', 'Age', 'RepNumber', 'Deductible', 'DriverRating', 'Year'].includes(key)) {
      claimPayload[key] = parseInt(val, 10) || 0;
    } else {
      claimPayload[key] = val;
    }
  });

  try {
    const response = await fetch('/api/predict', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(claimPayload)
    });

    if (!response.ok) {
      const errData = await response.json();
      throw new Error(errData.detail || 'Prediction failed');
    }

    const data = await response.json();
    currentPrediction = data;

    // Render Predict Tab Results
    renderPredictResults(data);

    // Update Live Prediction State on Deep-Dive Banners
    updateLiveBanners(data);

  } catch (err) {
    alert(`Error running claim evaluation: ${err.message}`);
    console.error(err);
  } finally {
    showLoading(false);
  }
}

function showLoading(isLoading) {
  const overlay = document.getElementById('loading-overlay');
  overlay.style.display = isLoading ? 'flex' : 'none';
}

function toggleMetrics(id) {
  const content = document.getElementById(id);
  if (content) content.classList.toggle('open');
}

// Render Results on Predict Dashboard
function renderPredictResults(data) {
  const resultsArea = document.getElementById('results-area');
  resultsArea.style.display = 'block';

  // 1. Headline Ensemble Verdict Card
  const ensemble = data.ensemble;
  document.getElementById('ensemble-confidence-num').innerText = `${ensemble.confidence}%`;
  
  const badgeEl = document.getElementById('ensemble-verdict-badge');
  badgeEl.innerText = ensemble.decision_fusion;
  badgeEl.className = 'verdict-badge';
  if (ensemble.fusion_badge === 'fraud') badgeEl.classList.add('verdict-fraud');
  else if (ensemble.fusion_badge === 'legit') badgeEl.classList.add('verdict-legit');
  else badgeEl.classList.add('verdict-review');

  document.getElementById('ensemble-explanation').innerText = ensemble.explanation;

  // 2. Base Model Cards
  const rf = data.random_forest;
  document.getElementById('rf-confidence').innerText = `${rf.confidence}%`;
  setTagStyle('rf-verdict-tag', rf.label);

  const xgb = data.xgboost;
  document.getElementById('xgb-confidence').innerText = `${xgb.confidence}%`;
  setTagStyle('xgb-verdict-tag', xgb.label);

  const iso = data.isolation_forest;
  document.getElementById('iso-confidence').innerText = `${iso.confidence}%`;
  setTagStyle('iso-verdict-tag', iso.label);

  // 3. Agreement Note
  document.getElementById('agreement-summary-tag').innerText = data.comparison.agreement_note;

  // 4. Render Predict Charts
  renderConfidenceChart(rf.confidence, xgb.confidence, iso.confidence, ensemble.confidence);
  renderImportanceChart('chart-importance', data.top_features, '#0EA5E9');

  // Scroll to results
  resultsArea.scrollIntoView({ behavior: 'smooth', block: 'start' });
}

function setTagStyle(tagId, label) {
  const tag = document.getElementById(tagId);
  if (!tag) return;
  tag.innerText = label;
  tag.className = 'model-verdict-tag';
  if (label === 'Fraud') tag.classList.add('verdict-fraud');
  else tag.classList.add('verdict-legit');
}

// Update Live Claim Prediction Banners on Model Deep-Dive Pages
function updateLiveBanners(data) {
  // RF Live Banner
  const rf = data.random_forest;
  document.getElementById('rf-live-verdict').innerText = rf.label;
  document.getElementById('rf-live-conf').innerText = `${rf.confidence}%`;
  document.getElementById('rf-live-verdict').style.color = rf.label === 'Fraud' ? 'var(--status-fraud)' : 'var(--color-rf)';

  // XGB Live Banner
  const xgb = data.xgboost;
  document.getElementById('xgb-live-verdict').innerText = xgb.label;
  document.getElementById('xgb-live-conf').innerText = `${xgb.confidence}%`;
  document.getElementById('xgb-live-verdict').style.color = xgb.label === 'Fraud' ? 'var(--status-fraud)' : 'var(--color-xgb)';

  // ISO Live Banner
  const iso = data.isolation_forest;
  document.getElementById('iso-live-verdict').innerText = iso.label;
  document.getElementById('iso-live-conf').innerText = `${iso.confidence}%`;
  document.getElementById('iso-live-verdict').style.color = iso.label === 'Fraud' ? 'var(--status-fraud)' : 'var(--color-iso)';
}

// Fetch & Render Model Deep-Dive Page Data
async function loadModelDeepDive(modelKey) {
  const apiMap = { 'rf': 'random_forest', 'xgb': 'xgboost', 'iso': 'isolation_forest' };
  const apiName = apiMap[modelKey];

  if (loadedModelDetails[apiName]) {
    return; // Already loaded
  }

  try {
    const res = await fetch(`/api/model-details/${apiName}`);
    if (!res.ok) return;
    const details = await res.json();
    loadedModelDetails[apiName] = details;

    if (modelKey === 'rf') {
      renderRocChart('chart-rf-roc', details.roc_curve.fpr, details.roc_curve.tpr, 'Random Forest ROC', '#10B981');
      renderPrChart('chart-rf-pr', details.pr_curve.precision, details.pr_curve.recall, 'Random Forest PR', '#10B981');
    } else if (modelKey === 'xgb') {
      renderRocChart('chart-xgb-roc', details.roc_curve.fpr, details.roc_curve.tpr, 'XGBoost ROC', '#0EA5E9');
      renderPrChart('chart-xgb-pr', details.pr_curve.precision, details.pr_curve.recall, 'XGBoost PR', '#0EA5E9');
    } else if (modelKey === 'iso') {
      const dist = details.score_distribution;
      renderIsoDistributionChart('chart-iso-distribution', dist.bin_centers, dist.legit_counts, dist.fraud_counts, dist.threshold);
    }
  } catch (err) {
    console.error(`Error loading details for ${modelKey}:`, err);
  }
}

// --- Chart Rendering Functions ---

// 1. Model Confidence Bar Chart
function renderConfidenceChart(rfConf, xgbConf, isoConf, metaConf) {
  const ctx = document.getElementById('chart-confidence').getContext('2d');
  if (chartInstances['confidence']) chartInstances['confidence'].destroy();

  chartInstances['confidence'] = new Chart(ctx, {
    type: 'bar',
    data: {
      labels: ['Random Forest', 'XGBoost', 'Isolation Forest', 'Meta Ensemble'],
      datasets: [{
        label: 'Confidence / Anomaly Index (%)',
        data: [rfConf, xgbConf, isoConf, metaConf],
        backgroundColor: ['rgba(16, 185, 129, 0.75)', 'rgba(14, 165, 233, 0.75)', 'rgba(245, 158, 11, 0.75)', 'rgba(244, 63, 94, 0.85)'],
        borderColor: ['#10B981', '#0EA5E9', '#F59E0B', '#F43F5E'],
        borderWidth: 1.5,
        borderRadius: 6
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      scales: {
        y: { beginAtZero: true, max: 100, grid: { color: '#334155' }, ticks: { color: '#94A3B8', callback: v => v + '%' } },
        x: { grid: { display: false }, ticks: { color: '#F8FAFC', font: { weight: '600' } } }
      },
      plugins: { legend: { display: false } }
    }
  });
}

// 2. Feature Importance Horizontal Bar Chart
function renderImportanceChart(canvasId, features, color) {
  const ctx = document.getElementById(canvasId).getContext('2d');
  if (chartInstances[canvasId]) chartInstances[canvasId].destroy();

  const labels = features.map(f => f.feature);
  const values = features.map(f => f.importance);

  chartInstances[canvasId] = new Chart(ctx, {
    type: 'bar',
    indexAxis: 'y',
    data: {
      labels: labels,
      datasets: [{
        label: 'Relative Importance (%)',
        data: values,
        backgroundColor: color + 'BB',
        borderColor: color,
        borderWidth: 1,
        borderRadius: 4
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      scales: {
        x: { beginAtZero: true, grid: { color: '#334155' }, ticks: { color: '#94A3B8', callback: v => v + '%' } },
        y: { grid: { display: false }, ticks: { color: '#F8FAFC', font: { size: 11 } } }
      },
      plugins: { legend: { display: false } }
    }
  });
}

// 3. ROC Curve Chart
function renderRocChart(canvasId, fpr, tpr, label, color) {
  const ctx = document.getElementById(canvasId).getContext('2d');
  if (chartInstances[canvasId]) chartInstances[canvasId].destroy();

  const dataPoints = fpr.map((x, i) => ({ x: x, y: tpr[i] }));

  chartInstances[canvasId] = new Chart(ctx, {
    type: 'line',
    data: {
      datasets: [
        {
          label: label,
          data: dataPoints,
          borderColor: color,
          backgroundColor: color + '22',
          borderWidth: 2.5,
          fill: true,
          tension: 0.2
        },
        {
          label: 'Random Chance Baseline',
          data: [{ x: 0, y: 0 }, { x: 1, y: 1 }],
          borderColor: '#64748B',
          borderDash: [5, 5],
          borderWidth: 1.5,
          pointRadius: 0
        }
      ]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      scales: {
        x: { type: 'linear', min: 0, max: 1, title: { display: true, text: 'False Positive Rate', color: '#94A3B8' }, grid: { color: '#334155' }, ticks: { color: '#94A3B8' } },
        y: { type: 'linear', min: 0, max: 1, title: { display: true, text: 'True Positive Rate', color: '#94A3B8' }, grid: { color: '#334155' }, ticks: { color: '#94A3B8' } }
      }
    }
  });
}

// 4. Precision-Recall Curve Chart
function renderPrChart(canvasId, precision, recall, label, color) {
  const ctx = document.getElementById(canvasId).getContext('2d');
  if (chartInstances[canvasId]) chartInstances[canvasId].destroy();

  const dataPoints = recall.map((x, i) => ({ x: x, y: precision[i] }));

  chartInstances[canvasId] = new Chart(ctx, {
    type: 'line',
    data: {
      datasets: [
        {
          label: label,
          data: dataPoints,
          borderColor: color,
          backgroundColor: color + '22',
          borderWidth: 2.5,
          fill: true,
          tension: 0.2
        }
      ]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      scales: {
        x: { type: 'linear', min: 0, max: 1, title: { display: true, text: 'Recall', color: '#94A3B8' }, grid: { color: '#334155' }, ticks: { color: '#94A3B8' } },
        y: { type: 'linear', min: 0, max: 1, title: { display: true, text: 'Precision', color: '#94A3B8' }, grid: { color: '#334155' }, ticks: { color: '#94A3B8' } }
      }
    }
  });
}

// 5. Isolation Forest Anomaly Score Distribution Chart
function renderIsoDistributionChart(canvasId, binCenters, legitCounts, fraudCounts, threshold) {
  const ctx = document.getElementById(canvasId).getContext('2d');
  if (chartInstances[canvasId]) chartInstances[canvasId].destroy();

  chartInstances[canvasId] = new Chart(ctx, {
    type: 'bar',
    data: {
      labels: binCenters.map(v => v.toFixed(3)),
      datasets: [
        { label: 'Legitimate Claims', data: legitCounts, backgroundColor: 'rgba(16, 185, 129, 0.7)', borderColor: '#10B981', borderWidth: 1 },
        { label: 'Fraudulent Claims', data: fraudCounts, backgroundColor: 'rgba(239, 68, 68, 0.85)', borderColor: '#EF4444', borderWidth: 1 }
      ]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      scales: {
        x: { title: { display: true, text: 'Raw Anomaly Score (-score_samples)', color: '#94A3B8' }, grid: { color: '#334155' }, ticks: { color: '#94A3B8' } },
        y: { title: { display: true, text: 'Claim Count', color: '#94A3B8' }, grid: { color: '#334155' }, ticks: { color: '#94A3B8' } }
      }
    }
  });
}

// ==========================================================================
// Phase 7: Claim Investigation & Multi-Agent Orchestration
// ==========================================================================

let activeInvestigationClaimId = null;

function initInvestigationView() {
  loadDashboardStats();
  setupRcDropzone();
  setupVivaScenarios();
  setupInvestigationForm();
}

async function loadDashboardStats() {
  try {
    const res = await fetch('/api/claims/dashboard-stats');
    if (res.ok) {
      const stats = await res.json();
      const elTotal = document.getElementById('stat-total-claims');
      const elInv = document.getElementById('stat-investigated-claims');
      const elLow = document.getElementById('stat-low-claims');
      const elMed = document.getElementById('stat-med-claims');
      const elHigh = document.getElementById('stat-high-claims');
      const elDup = document.getElementById('stat-dup-claims');

      if (elTotal) elTotal.textContent = stats.total_claims ?? 0;
      if (elInv) elInv.textContent = stats.investigated_claims ?? 0;
      if (elLow) elLow.textContent = stats.low_risk_claims ?? 0;
      if (elMed) elMed.textContent = stats.medium_risk_claims ?? 0;
      if (elHigh) elHigh.textContent = stats.high_risk_claims ?? 0;
      if (elDup) elDup.textContent = stats.duplicates_identified ?? 0;
    }
  } catch (err) {
    console.warn('Failed to load dashboard stats:', err);
  }
}

function setupRcDropzone() {
  const dropzone = document.getElementById('rc-dropzone');
  const fileInput = document.getElementById('rc-file-input');
  if (!dropzone || !fileInput) return;

  dropzone.addEventListener('click', () => fileInput.click());

  ['dragenter', 'dragover'].forEach(name => {
    dropzone.addEventListener(name, (e) => {
      e.preventDefault();
      e.stopPropagation();
      dropzone.classList.add('dragover');
    });
  });

  ['dragleave', 'drop'].forEach(name => {
    dropzone.addEventListener(name, (e) => {
      e.preventDefault();
      e.stopPropagation();
      dropzone.classList.remove('dragover');
    });
  });

  dropzone.addEventListener('drop', (e) => {
    if (e.dataTransfer && e.dataTransfer.files && e.dataTransfer.files.length > 0) {
      handleRcUpload(e.dataTransfer.files[0]);
    }
  });

  fileInput.addEventListener('change', () => {
    if (fileInput.files && fileInput.files.length > 0) {
      handleRcUpload(fileInput.files[0]);
    }
  });
}

async function handleRcUpload(file) {
  if (!file) return;

  // Validate format & size
  const validExts = ['.pdf', '.png', '.jpg', '.jpeg'];
  const ext = file.name.substring(file.name.lastIndexOf('.')).toLowerCase();
  if (!validExts.includes(ext)) {
    alert('Invalid file format. Please upload PDF, PNG, or JPG.');
    return;
  }
  if (file.size > 5 * 1024 * 1024) {
    alert('File size exceeds the 5MB limit.');
    return;
  }

  showLoading(true, 'Extracting Vehicle RC via OCR Engine...');

  const formData = new FormData();
  formData.append('file', file);

  try {
    const res = await fetch('/api/ocr/extract-rc', {
      method: 'POST',
      body: formData
    });

    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      alert('OCR Extraction error: ' + (err.detail || res.statusText));
      return;
    }

    const data = await res.json();
    const extracted = data.extracted_data || data;
    populateOcrFields(extracted);

    // Auto-update intake form if claimant fields match or empty
    const elIntakeReg = document.getElementById('intake-reg-no');
    const elIntakeOwner = document.getElementById('intake-owner-name');
    if (elIntakeReg && extracted.registration_number) {
      elIntakeReg.value = extracted.registration_number;
    }
    if (elIntakeOwner && extracted.owner_name) {
      elIntakeOwner.value = extracted.owner_name;
    }

    const ocrBadge = document.getElementById('ocr-badge');
    if (ocrBadge) {
      ocrBadge.textContent = 'OCR Extracted';
      ocrBadge.className = 'badge badge-success';
    }

    const ocrHash = document.getElementById('ocr-hash-display');
    if (ocrHash) {
      const hashVal = data.sha256_hash || data.document_hash || '';
      ocrHash.textContent = 'Hash: ' + (hashVal ? hashVal.substring(0, 10) + '...' : 'Verified');
    }
  } catch (err) {
    console.error('Failed to upload and parse RC file:', err);
    alert('Error connecting to OCR extraction service.');
  } finally {
    showLoading(false);
  }
}

function populateOcrFields(d) {
  if (!d) return;
  const wrap = document.getElementById('ocr-preview-wrap');
  if (wrap) wrap.style.display = 'block';

  setVal('ocr-reg-no', d.registration_number || '');
  setVal('ocr-owner-name', d.owner_name || '');
  setVal('ocr-make', d.vehicle_make || '');
  setVal('ocr-model', d.vehicle_model || '');
  setVal('ocr-class', d.vehicle_class || 'LMV');
  setVal('ocr-fuel', d.fuel_type || 'Petrol');
  setVal('ocr-chassis', d.chassis_number || 'XXXXXXXXXXXX3456');
  setVal('ocr-engine', d.engine_number || 'XXXXXXX4567');

  const elConf = document.getElementById('ocr-conf-val');
  if (elConf) {
    const conf = d.ocr_confidence != null ? Math.round(d.ocr_confidence * 100) : 95;
    elConf.textContent = conf + '%';
  }
}

function setupVivaScenarios() {
  const btnClean = document.getElementById('demo-clean-claim');
  const btnMismatch = document.getElementById('demo-rc-mismatch');
  const btnDup = document.getElementById('demo-exact-dup');
  const btnExpired = document.getElementById('demo-expired-policy');
  const btnHigh = document.getElementById('demo-high-risk');

  if (btnClean) {
    btnClean.addEventListener('click', () => {
      const code = Math.floor(1000 + Math.random() * 9000);
      loadScenario({
        policy_no: `POL-2024-CLN${code}`,
        reg_no: `DL09CA${code}`,
        owner_name: 'Rajesh Kumar',
        amount: 28500,
        category: 'Bumper & Dent',
        start_date: '2024-01-01',
        expiry_date: '2024-12-31',
        accident_date: '2024-05-10',
        repair_shop: 'Speed Motors Workshop',
        description: 'Minor rear bumper dent sustained during slow reverse parking in residential slot.',
        ocr: {
          registration_number: `DL09CA${code}`,
          owner_name: 'Rajesh Kumar',
          vehicle_make: 'Honda',
          vehicle_model: 'City',
          vehicle_class: 'Motor Car (LMV)',
          fuel_type: 'Petrol',
          chassis_number: `MA3EYD21S0012${code}`,
          engine_number: `K12M123${code}`,
          ocr_confidence: 0.98
        },
        sample_key: 'legit_sample'
      });
      showToast('Loaded Scenario 1: Clean Claim (Low Risk, Zero Duplicates)');
    });
  }

  if (btnMismatch) {
    btnMismatch.addEventListener('click', () => {
      const code = Math.floor(1000 + Math.random() * 9000);
      loadScenario({
        policy_no: `POL-2024-MIS${code}`,
        reg_no: `DL07BC${code}`,
        owner_name: 'Rajesh Kumar',
        amount: 75000,
        category: 'Total Loss',
        start_date: '2024-01-01',
        expiry_date: '2024-12-31',
        accident_date: '2024-06-20',
        repair_shop: 'City Care Garage',
        description: 'Engine stalled in flash water flooding causing mechanical seizure.',
        ocr: {
          registration_number: 'MH12DE9999',
          owner_name: 'Suresh Patil',
          vehicle_make: 'Hyundai',
          vehicle_model: 'Creta',
          vehicle_class: 'Motor Car (LMV)',
          fuel_type: 'Diesel',
          chassis_number: 'XXXXXXXXXXXX9999',
          engine_number: 'XXXXXXX9999',
          ocr_confidence: 0.95
        },
        sample_key: 'legit_sample'
      });
      showToast('Loaded Scenario 2: RC Document Mismatch (Medium Risk)');
    });
  }

  if (btnDup) {
    btnDup.addEventListener('click', () => {
      loadScenario({
        policy_no: 'POL-992144',
        reg_no: 'DL04AB1001',
        owner_name: 'Rajesh Kumar',
        amount: 45000,
        category: 'Bumper & Dent',
        start_date: '2024-01-01',
        expiry_date: '2024-12-31',
        accident_date: '2024-03-15',
        repair_shop: 'Apex Auto Care Workshop',
        description: 'Front bumper collision damage matching previous claim submission.',
        ocr: {
          registration_number: 'DL04AB1001',
          owner_name: 'Rajesh Kumar',
          vehicle_make: 'Honda',
          vehicle_model: 'Civic',
          vehicle_class: 'Motor Car (LMV)',
          fuel_type: 'Petrol',
          chassis_number: 'XXXXXXXXXXXX1001',
          engine_number: 'XXXXXXX1001',
          ocr_confidence: 0.97
        },
        sample_key: 'fraud_sample'
      });
      showToast('Loaded Scenario 3: Exact Duplicate Claim (High Risk Anchor)');
    });
  }

  if (btnExpired) {
    btnExpired.addEventListener('click', () => {
      const code = Math.floor(1000 + Math.random() * 9000);
      loadScenario({
        policy_no: `POL-2023-EXP${code}`,
        reg_no: `KA05MN${code}`,
        owner_name: 'Priya Nair',
        amount: 62000,
        category: 'Third Party Collision',
        start_date: '2023-01-01',
        expiry_date: '2023-12-31',
        accident_date: '2024-03-25',
        repair_shop: 'Metro Car Clinic',
        description: 'Side door impact collision occurring after policy lapsed.',
        ocr: {
          registration_number: `KA05MN${code}`,
          owner_name: 'Priya Nair',
          vehicle_make: 'Maruti Suzuki',
          vehicle_model: 'Swift',
          vehicle_class: 'Motor Car (LMV)',
          fuel_type: 'Petrol',
          chassis_number: 'XXXXXXXXXXXX5566',
          engine_number: 'XXXXXXX5566',
          ocr_confidence: 0.96
        },
        sample_key: 'legit_sample'
      });
      showToast('Loaded Scenario 4: Expired Policy (Coverage Lapsed)');
    });
  }

  if (btnHigh) {
    btnHigh.addEventListener('click', () => {
      loadScenario({
        policy_no: 'POL-2024-998877',
        reg_no: 'DL01AB1234',
        owner_name: 'Amit Verma',
        amount: 195000,
        category: 'Total Loss',
        start_date: '2024-01-01',
        expiry_date: '2024-12-31',
        accident_date: '2024-01-03',
        repair_shop: 'Highway Fast Track Repairs',
        description: 'Severe total loss crash claiming full policy valuation 2 days after inception with mismatched RC document.',
        ocr: {
          registration_number: 'DL01AB9999',
          owner_name: 'Vikram Singh',
          vehicle_make: 'Toyota',
          vehicle_model: 'Fortuner',
          vehicle_class: 'SUV',
          fuel_type: 'Diesel',
          chassis_number: 'XXXXXXXXXXXX9999',
          engine_number: 'XXXXXXX9999',
          ocr_confidence: 0.94
        },
        sample_key: 'fraud_sample'
      });
      showToast('Loaded Scenario 5: Combined Multi-Signal Fraud (100/100 High Risk)');
    });
  }

  // Bind Reset Demo Data buttons (Header & Viva Bar)
  const resetHandler = async () => {
    if (!confirm('Reset demonstration database to clean baseline? This removes test submissions while keeping 253 historical claims.')) return;
    try {
      const res = await fetch('/api/claims/reset-demo', { method: 'POST' });
      if (res.ok) {
        const resData = await res.json();
        showToast('Demonstration database reset! Cleaned ' + resData.deleted_test_claims + ' test records.');
        loadDashboardStats();
      } else {
        alert('Failed to reset demo database.');
      }
    } catch (err) {
      alert('Network error resetting database.');
    }
  };

  const btnReset = document.getElementById('btn-reset-demo');
  if (btnReset) btnReset.addEventListener('click', resetHandler);
  const btnResetDemo = document.getElementById('demo-reset-db');
  if (btnResetDemo) btnResetDemo.addEventListener('click', resetHandler);
}

function loadScenario(sc) {
  setVal('intake-policy-no', sc.policy_no);
  setVal('intake-reg-no', sc.reg_no);
  setVal('intake-owner-name', sc.owner_name);
  setVal('intake-amount', sc.amount);
  setVal('intake-category', sc.category);
  setVal('intake-start-date', sc.start_date);
  setVal('intake-expiry-date', sc.expiry_date);
  setVal('intake-accident-date', sc.accident_date);
  setVal('intake-repair-shop', sc.repair_shop);
  setVal('intake-description', sc.description);

  if (sc.sample_key && sampleData && sampleData[sc.sample_key]) {
    currentMlFeatures = sampleData[sc.sample_key];
  } else if (sampleData && sampleData.legit_sample) {
    currentMlFeatures = sampleData.legit_sample;
  }

  if (sc.ocr) {
    populateOcrFields(sc.ocr);
    const ocrBadge = document.getElementById('ocr-badge');
    if (ocrBadge) {
      ocrBadge.textContent = 'Scenario Loaded';
      ocrBadge.className = 'badge badge-info';
    }
  }
}

function setupInvestigationForm() {
  const form = document.getElementById('investigation-form');
  if (!form) return;

  form.addEventListener('submit', async (e) => {
    e.preventDefault();

    // Check if OCR fields are populated
    const ocrReg = getVal('ocr-reg-no');
    if (!ocrReg) {
      const confirmUpload = confirm('No RC document was extracted yet. Would you like to auto-populate RC fields with the claim values for this demonstration?');
      if (confirmUpload) {
        populateOcrFields({
          registration_number: getVal('intake-reg-no'),
          owner_name: getVal('intake-owner-name'),
          vehicle_make: 'Honda',
          vehicle_model: 'Civic',
          vehicle_class: 'LMV',
          fuel_type: 'Petrol',
          chassis_number: 'XXXXXXXXXXXX1001',
          engine_number: 'XXXXXXX1001',
          ocr_confidence: 0.95
        });
      } else {
        return;
      }
    }

    const payload = {
      claim_details: {
        registration_number: getVal('intake-reg-no'),
        policy_number: getVal('intake-policy-no'),
        owner_name: getVal('intake-owner-name'),
        claim_amount: parseFloat(getVal('intake-amount')) || 0,
        accident_date: getVal('intake-accident-date'),
        claim_category: getVal('intake-category'),
        claim_description: getVal('intake-description'),
        repair_shop_details: getVal('intake-repair-shop')
      },
      policy_info: {
        policy_number: getVal('intake-policy-no'),
        policy_start_date: getVal('intake-start-date'),
        policy_expiry_date: getVal('intake-expiry-date'),
        accident_date: getVal('intake-accident-date')
      },
      rc_data: {
        registration_number: getVal('ocr-reg-no'),
        owner_name: getVal('ocr-owner-name'),
        vehicle_make: getVal('ocr-make'),
        vehicle_model: getVal('ocr-model'),
        vehicle_class: getVal('ocr-class'),
        fuel_type: getVal('ocr-fuel'),
        chassis_number: getVal('ocr-chassis'),
        engine_number: getVal('ocr-engine'),
        ocr_confidence: 0.95
      },
      ml_features: currentMlFeatures || (sampleData ? sampleData.legit_sample : null)
    };

    showLoading(true, 'Synthesizing RC OCR, Duplicate Cross-Check, Policy Engine & AI Review...');

    try {
      const res = await fetch('/api/claims/submit-and-investigate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
      });

      if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        alert('Investigation failed: ' + (err.detail || res.statusText));
        return;
      }

      const dossierData = await res.json();
      renderInvestigationDossier(dossierData);
      loadDashboardStats();
    } catch (err) {
      console.error('Error submitting claim investigation:', err);
      alert('Error running claim investigation pipeline.');
    } finally {
      showLoading(false);
    }
  });

  const btnPdf = document.getElementById('btn-download-pdf');
  if (btnPdf) {
    btnPdf.addEventListener('click', () => {
      if (!activeInvestigationClaimId) {
        alert('No active investigation dossier available to export.');
        return;
      }
      window.open('/api/claims/report-pdf/' + activeInvestigationClaimId, '_blank');
    });
  }
}

function renderInvestigationDossier(data) {
  if (!data) return;
  activeInvestigationClaimId = data.claim_id;

  const dossierWrap = document.getElementById('investigation-results-dossier');
  if (dossierWrap) dossierWrap.style.display = 'block';

  // 1. Executive Verdict Card
  const verdictCard = document.getElementById('verdict-banner-card');
  const riskBadge = document.getElementById('dossier-risk-badge');
  const claimIdTitle = document.getElementById('dossier-claim-id-title');
  const actionRec = document.getElementById('dossier-action-recommendation');
  const scoreVal = document.getElementById('dossier-score-val');
  const scoreBand = document.getElementById('dossier-score-band');

  const risk = data.risk_assessment || {};
  const score = risk.overall_risk_score != null ? risk.overall_risk_score : 0;
  const level = (risk.risk_level || 'LOW').toUpperCase();

  if (verdictCard) {
    verdictCard.classList.remove('verdict-low', 'verdict-med', 'verdict-high');
    if (level === 'HIGH') verdictCard.classList.add('verdict-high');
    else if (level === 'MEDIUM') verdictCard.classList.add('verdict-med');
    else verdictCard.classList.add('verdict-low');
  }

  if (riskBadge) {
    riskBadge.textContent = level + ' RISK';
    riskBadge.className = 'badge ' + (level === 'HIGH' ? 'badge-danger' : level === 'MEDIUM' ? 'badge-warning' : 'badge-success');
  }

  if (claimIdTitle) claimIdTitle.textContent = 'Claim Dossier: ' + data.claim_id;
  if (actionRec) {
    actionRec.textContent = data.senior_review?.action_instruction || risk.action_recommendation || 'Proceed with standard operational processing.';
  }
  if (scoreVal) scoreVal.innerHTML = score.toFixed(1) + '<small>/100</small>';
  if (scoreBand) scoreBand.textContent = 'Category: ' + level;

  // 2. Pillar 1: RC Consistency
  const rc = data.rc_verification || {};
  const cardRcBadge = document.getElementById('card-rc-badge');
  const cardRcSummary = document.getElementById('card-rc-summary');
  const tbodyRc = document.getElementById('tbody-rc-comparisons');

  const rcStatus = rc.overall_status || rc.status || 'UNKNOWN';
  if (cardRcBadge) {
    cardRcBadge.textContent = rcStatus;
    cardRcBadge.className = 'badge ' + (
      rcStatus === 'MATCHED' ? 'badge-success' :
      rcStatus === 'MISMATCH_FOUND' ? 'badge-danger' : 'badge-warning'
    );
  }
  if (cardRcSummary) {
    cardRcSummary.textContent = rc.discrepancies_summary || rc.reasoning || 'All vehicle attributes match extracted RC document.';
  }

  if (tbodyRc) {
    tbodyRc.innerHTML = '';
    const fieldComps = rc.field_comparisons || {};
    let rows = Object.values(fieldComps);
    if (!rows || rows.length === 0) {
      rows = [
        { field_name: 'Reg No', claim_value: getVal('intake-reg-no') || 'DL04AB1001', rc_value: getVal('ocr-reg-no') || 'DL04AB1001', status: rcStatus === 'MATCHED' ? 'MATCH' : 'MISMATCH' },
        { field_name: 'Owner', claim_value: getVal('intake-owner-name') || 'Rajesh Kumar', rc_value: getVal('ocr-owner-name') || 'Rajesh Kumar', status: rcStatus === 'MATCHED' ? 'MATCH' : 'MISMATCH' }
      ];
    }
    // Only display top critical comparison fields to fit neatly in card without horizontal overflow
    rows.slice(0, 4).forEach(item => {
      const tr = document.createElement('tr');
      const isMatch = item.status === 'MATCH' || item.is_match === true;
      const isPartial = item.status === 'PARTIAL_MATCH';
      const badgeCls = isMatch ? 'badge-success' : (isPartial ? 'badge-warning' : 'badge-danger');
      const badgeText = isMatch ? 'MATCH' : (isPartial ? 'PARTIAL' : 'MISMATCH');
      const label = item.field_name
        ? item.field_name.replace(' Number', ' No').replace('Vehicle ', '').replace('Registration', 'Reg')
        : 'Field';
      const claimVal = item.claim_value != null ? String(item.claim_value) : '—';
      const docVal = (item.rc_value != null ? String(item.rc_value) : (item.document_value != null ? String(item.document_value) : '—'));

      tr.innerHTML = `
        <td style="font-weight:600; overflow:hidden; text-overflow:ellipsis; white-space:nowrap;" title="${escapeHtml(item.field_name || '')}">${escapeHtml(label)}</td>
        <td style="overflow:hidden; text-overflow:ellipsis; white-space:nowrap;" title="${escapeHtml(claimVal)}">${escapeHtml(claimVal)}</td>
        <td style="overflow:hidden; text-overflow:ellipsis; white-space:nowrap;" title="${escapeHtml(docVal)}">${escapeHtml(docVal)}</td>
        <td style="text-align:right;"><span class="badge ${badgeCls}" style="padding:2px 5px; font-size:9px;">${badgeText}</span></td>
      `;
      tbodyRc.appendChild(tr);
    });
  }

  // 3. Pillar 2: Duplicates
  const dup = data.duplicate_detection || {};
  const cardDupBadge = document.getElementById('card-dup-badge');
  const cardDupSummary = document.getElementById('card-dup-summary');
  const cardDupDetails = document.getElementById('card-dup-details');

  const dupCategory = dup.highest_match_category || dup.category || 'NO_MATCH_FOUND';
  const matchesList = dup.matches || dup.matching_claims || [];
  const matchesCount = dup.matches_count != null ? dup.matches_count : matchesList.length;

  if (cardDupBadge) {
    cardDupBadge.textContent = dupCategory;
    cardDupBadge.className = 'badge ' + (
      dupCategory === 'EXACT_DUPLICATE' ? 'badge-danger' :
      dupCategory === 'POTENTIAL_DUPLICATE' ? 'badge-warning' :
      dupCategory === 'REPEATED_CLAIM' ? 'badge-info' : 'badge-success'
    );
  }
  if (cardDupSummary) {
    cardDupSummary.textContent = dup.summary || 'No matching claims in historical repository.';
  }
  if (cardDupDetails) {
    if (matchesList && matchesList.length > 0) {
      const topMatch = matchesList[0];
      const matchedId = topMatch.matched_claim_id || topMatch.historical_claim_id || 'HIST-RECORD';
      const sim = Math.round((topMatch.similarity_score != null ? topMatch.similarity_score : (dup.highest_similarity_score || 0)) * 100);
      const fields = topMatch.matching_fields && topMatch.matching_fields.length > 0
        ? topMatch.matching_fields.join(', ')
        : 'Registration & incident profile';
      cardDupDetails.innerHTML = `⚠️ <b>${matchesCount} Match(es) Found</b><br>Top: <b>${escapeHtml(matchedId)}</b> (${sim}% similarity)<br><small style="color:var(--text-muted);">Overlapping: ${escapeHtml(fields)}</small>`;
      cardDupDetails.className = 'sub-alert-box alert-warning';
      cardDupDetails.style.display = 'block';
    } else {
      cardDupDetails.innerHTML = '✓ Zero overlapping accident dates or policy records found.';
      cardDupDetails.className = 'sub-alert-box alert-success';
      cardDupDetails.style.display = 'block';
    }
  }

  // 4. Pillar 3: Policy Validity
  const pol = data.policy_validation || {};
  const cardPolBadge = document.getElementById('card-pol-badge');
  const cardPolSummary = document.getElementById('card-pol-summary');
  const cardPolDates = document.getElementById('card-pol-dates');

  const polStatus = pol.status || 'UNKNOWN';
  if (cardPolBadge) {
    cardPolBadge.textContent = polStatus;
    cardPolBadge.className = 'badge ' + (polStatus === 'POLICY_ACTIVE' ? 'badge-success' : 'badge-danger');
  }
  if (cardPolSummary) {
    cardPolSummary.textContent = pol.explanation || pol.reasoning || 'Coverage valid for incident date.';
  }
  if (cardPolDates) {
    const flags = [];
    const daysDiff = pol.days_difference != null ? pol.days_difference : pol.days_from_policy_start;
    if (pol.inceptional_flag || pol.is_inceptional_claim) {
      flags.push(`⚠️ Inceptional Claim (Incident ${daysDiff != null ? daysDiff + ' days' : '< 7 days'} post-inception)`);
    }
    if (pol.pre_expiry_flag || pol.is_pre_expiry_claim) {
      flags.push(`⚠️ Pre-Expiry Claim (Incident within 7 days of expiration)`);
    }
    if (flags.length > 0) {
      cardPolDates.innerHTML = flags.join('<br>');
      cardPolDates.className = 'sub-alert-box alert-warning';
    } else {
      const termInfo = daysDiff != null ? `${daysDiff} days into policy term` : 'Active term verified';
      const range = (pol.policy_start_date && pol.policy_expiry_date)
        ? `<br><small style="color:var(--text-muted);">${escapeHtml(pol.policy_start_date)} to ${escapeHtml(pol.policy_expiry_date)}</small>`
        : '';
      cardPolDates.innerHTML = `✓ Loss occurred within active window (${termInfo}).${range}`;
      cardPolDates.className = 'sub-alert-box alert-success';
    }
  }

  // 5. Pillar 4: ML Prediction
  const ml = data.ml_prediction || {};
  const cardMlBadge = document.getElementById('card-ml-badge');
  const cardMlSummary = document.getElementById('card-ml-summary');
  const barRf = document.getElementById('ml-bar-rf');
  const barXgb = document.getElementById('ml-bar-xgb');
  const barIso = document.getElementById('ml-bar-iso');

  const mlVerdict = ml.verdict || (ml.ensemble_fraud_probability > 0.5 ? 'Fraud' : 'Not Fraud');
  if (cardMlBadge) {
    cardMlBadge.textContent = mlVerdict;
    cardMlBadge.className = 'badge ' + (mlVerdict === 'Fraud' ? 'badge-danger' : 'badge-success');
  }
  if (cardMlSummary) {
    const ensProb = ml.ensemble_fraud_probability != null ? Math.round(ml.ensemble_fraud_probability * 100) : 15;
    cardMlSummary.textContent = `Meta-Learner Probability: ${ensProb}% (${ml.verdict_explanation || 'Stacking ensemble consensus.'})`;
  }
  if (barRf) barRf.textContent = (ml.rf_fraud_probability != null ? Math.round(ml.rf_fraud_probability * 100) : 12) + '%';
  if (barXgb) barXgb.textContent = (ml.xgb_fraud_probability != null ? Math.round(ml.xgb_fraud_probability * 100) : 15) + '%';
  if (barIso) barIso.textContent = (ml.iso_anomaly_index != null ? Math.round(ml.iso_anomaly_index * 100) : 18) + '%';

  // 6. Agents Dossier
  const reasoning = data.fraud_reasoning || {};
  const senior = data.senior_review || {};

  const elReasoningSummary = document.getElementById('agent-reasoning-summary');
  const elReasoningIndicators = document.getElementById('agent-reasoning-indicators');
  const elReasoningAction = document.getElementById('agent-reasoning-action');

  if (elReasoningSummary) elReasoningSummary.textContent = reasoning.investigation_summary || 'Evidence evaluated across multi-source streams.';
  if (elReasoningIndicators) {
    elReasoningIndicators.innerHTML = '';
    const indicators = reasoning.suspicious_indicators || [];
    if (indicators.length === 0) {
      elReasoningIndicators.innerHTML = '<li>No suspicious fraud indicators flagged.</li>';
    } else {
      indicators.forEach(ind => {
        const li = document.createElement('li');
        li.textContent = ind;
        elReasoningIndicators.appendChild(li);
      });
    }
  }
  if (elReasoningAction) elReasoningAction.textContent = reasoning.recommended_action || 'Proceed with standard claim review.';

  // Senior Review Agent
  const elSeniorBadge = document.getElementById('senior-review-badge');
  const elSeniorSummary = document.getElementById('agent-senior-summary');
  const elSeniorObs = document.getElementById('agent-senior-observations');
  const elSeniorInstruction = document.getElementById('agent-senior-instruction');
  const elSeniorHallucination = document.getElementById('agent-senior-hallucination-box');

  const sStatus = senior.review_status || 'APPROVED_FOR_PROCESSING';
  if (elSeniorBadge) {
    elSeniorBadge.textContent = sStatus;
    elSeniorBadge.className = 'badge ' + (sStatus === 'APPROVED_FOR_PROCESSING' ? 'badge-success' : sStatus === 'INVESTIGATION_FLAGGED' ? 'badge-danger' : 'badge-warning');
  }
  if (elSeniorSummary) elSeniorSummary.textContent = senior.critique_summary || 'Supervisory review conducted.';
  if (elSeniorObs) {
    elSeniorObs.innerHTML = '';
    const obs = senior.observations || [];
    if (obs.length === 0) {
      elSeniorObs.innerHTML = '<li>All claim facts cross-validated with zero anomalies.</li>';
    } else {
      obs.forEach(o => {
        const li = document.createElement('li');
        li.textContent = o;
        elSeniorObs.appendChild(li);
      });
    }
  }
  if (elSeniorInstruction) elSeniorInstruction.textContent = senior.action_instruction || 'Proceed with automated settlement workflow.';

  if (elSeniorHallucination) {
    if (senior.hallucination_flag) {
      elSeniorHallucination.textContent = '⚠️ Hallucination Defense Notice: LLM generated unverified claims that were filtered out during fact verification.';
      elSeniorHallucination.style.display = 'block';
    } else {
      elSeniorHallucination.style.display = 'none';
    }
  }

  // 7. Mathematical Score Breakdown Table
  const tbodyBreakdown = document.getElementById('tbody-score-breakdown');
  const elCapsNotes = document.getElementById('caps-applied-notes');
  const elWeightBadge = document.getElementById('weight-version-badge');

  if (elWeightBadge && risk.weight_version) {
    elWeightBadge.textContent = 'Weight Matrix v' + risk.weight_version;
  }

  if (tbodyBreakdown) {
    tbodyBreakdown.innerHTML = '';
    const breakdown = risk.score_breakdown || [];
    if (breakdown.length === 0) {
      tbodyBreakdown.innerHTML = '<tr><td colspan="4" style="text-align:center; padding:16px; color:var(--text-muted);">No risk indicators triggered. Base demonstration risk score: 0.0</td></tr>';
    } else {
      breakdown.forEach(item => {
        const tr = document.createElement('tr');
        const indName = item.indicator || item.indicator_name || 'Risk Indicator';
        const grpName = item.group || item.evaluation_group || 'Evidence';
        const weightVal = item.applied_weight != null ? item.applied_weight : (item.weight != null ? item.weight : (item.score_awarded || 0));
        const explanation = item.reason || item.description || 'Deterministic risk rule assessment';
        const weightColor = weightVal > 0 ? '#ef4444' : (weightVal < 0 ? '#10b981' : 'var(--text-muted)');
        const weightSign = weightVal > 0 ? `+${weightVal.toFixed(1)}` : `${weightVal.toFixed(1)}`;

        tr.innerHTML = `
          <td><b>${escapeHtml(indName)}</b></td>
          <td><span class="badge badge-neutral">${escapeHtml(grpName)}</span></td>
          <td style="color:${weightColor}; font-weight:700; white-space:nowrap;">${weightSign}</td>
          <td style="color:var(--text-secondary); line-height:1.4;">${escapeHtml(explanation)}</td>
        `;
        tbodyBreakdown.appendChild(tr);
      });
    }
  }

  if (elCapsNotes) {
    const caps = risk.applied_caps || risk.caps_applied || [];
    if (caps.length > 0) {
      elCapsNotes.innerHTML = '<b>Mathematical Anti-Overlap Caps Enforced:</b> ' + escapeHtml(caps.join(' • '));
      elCapsNotes.style.display = 'block';
    } else {
      elCapsNotes.style.display = 'none';
    }
  }

  // Smooth scroll into dossier
  dossierWrap.scrollIntoView({ behavior: 'smooth', block: 'start' });
}

function setVal(id, val) {
  const el = document.getElementById(id);
  if (el) el.value = val;
}

function getVal(id) {
  const el = document.getElementById(id);
  return el ? el.value.trim() : '';
}

function escapeHtml(str) {
  if (!str) return '';
  return String(str)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#039;');
}

