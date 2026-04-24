const state = {
  currentStep: 1,
  crops: [],
  symptomsByCrop: {},
  selectedCrop: "",
  selectedSymptoms: [],
  currentResults: [],
  history: [],
  reportText: "",
  loadingSymptoms: false
};

const cropGrid = document.getElementById("cropGrid");
const symptomGrid = document.getElementById("symptomGrid");
const resultsContainer = document.getElementById("resultsContainer");
const historyList = document.getElementById("historyList");
const progressFill = document.getElementById("progressFill");
const progressLabel = document.getElementById("progressLabel");
const selectionSummary = document.getElementById("selectionSummary");
const selectedCropPill = document.getElementById("selectedCropPill");
const symptomCropPill = document.getElementById("symptomCropPill");
const resultsCropPill = document.getElementById("resultsCropPill");
const symptomSearch = document.getElementById("symptomSearch");
const symptomCountLabel = document.getElementById("symptomCountLabel");
const selectedCountLabel = document.getElementById("selectedCountLabel");
const reportOutput = document.getElementById("reportOutput");
const themeToggle = document.getElementById("themeToggle");

async function api(path, options = {}) {
  const response = await fetch(path, {
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    ...options
  });
  const payload = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(payload.error || "Request failed.");
  }
  return payload;
}

async function init() {
  buildLeaves();
  loadTheme();
  bindEvents();
  renderResults();
  renderHistory();
  updateProgress();

  try {
    const [cropsData, historyData] = await Promise.all([
      api("/api/crops"),
      api("/api/history?limit=5")
    ]);
    state.crops = cropsData.crops;
    state.history = historyData.history;
    renderCrops();
    renderHistory();
  } catch (error) {
    renderBackendError(error.message);
  }
}

function buildLeaves() {
  const leafLayer = document.getElementById("leafLayer");
  for (let i = 0; i < 18; i += 1) {
    const leaf = document.createElement("span");
    leaf.className = "leaf";
    leaf.style.left = Math.random() * 100 + "vw";
    leaf.style.animationDuration = 12 + Math.random() * 18 + "s";
    leaf.style.animationDelay = "-" + Math.random() * 20 + "s";
    leaf.style.opacity = 0.08 + Math.random() * 0.22;
    leaf.style.setProperty("--drift", (Math.random() * 180 - 90).toFixed(0) + "px");
    leaf.style.transform = "scale(" + (0.7 + Math.random() * 1.3).toFixed(2) + ") rotate(30deg)";
    leafLayer.appendChild(leaf);
  }
}

function bindEvents() {
  document.getElementById("toSymptomsBtn").addEventListener("click", () => goToStep(2));
  document.getElementById("backToCropsBtn").addEventListener("click", () => goToStep(1));
  document.getElementById("diagnoseBtn").addEventListener("click", runDiagnosis);
  document.getElementById("backToSymptomsBtn").addEventListener("click", () => goToStep(2));
  document.getElementById("restartBtn").addEventListener("click", resetDiagnosis);
  document.getElementById("exportBtn").addEventListener("click", generateReport);
  document.getElementById("copyReportBtn").addEventListener("click", copyReport);
  themeToggle.addEventListener("click", toggleTheme);
  symptomSearch.addEventListener("input", renderSymptoms);
}

function renderCrops() {
  if (!state.crops.length) {
    cropGrid.innerHTML = `<div class="empty-state">Loading crops from the backend API...</div>`;
    return;
  }

  cropGrid.innerHTML = state.crops.map(crop => `
    <button type="button" class="crop-card ${state.selectedCrop === crop.id ? "selected" : ""}" data-crop="${crop.id}">
      <div>
        <div class="crop-icon">${crop.icon}</div>
        <div class="crop-name">${crop.name}</div>
        <div class="crop-desc">${crop.description}</div>
      </div>
    </button>
  `).join("");

  cropGrid.querySelectorAll(".crop-card").forEach(card => {
    card.addEventListener("click", () => selectCrop(card.dataset.crop));
  });
}

async function selectCrop(cropId) {
  state.selectedCrop = cropId;
  state.selectedSymptoms = [];
  state.currentResults = [];
  state.reportText = "";
  reportOutput.value = "";
  renderCrops();
  updateProgress();
  await ensureSymptoms(cropId);
  renderSymptoms();
  renderResults();
}

async function ensureSymptoms(cropId) {
  if (!cropId || state.symptomsByCrop[cropId]) return;
  state.loadingSymptoms = true;
  renderSymptoms();
  try {
    const data = await api(`/api/symptoms?crop=${encodeURIComponent(cropId)}`);
    state.symptomsByCrop[cropId] = data.symptoms;
  } catch (error) {
    symptomGrid.innerHTML = `<div class="empty-state">${escapeHtml(error.message)}</div>`;
  } finally {
    state.loadingSymptoms = false;
  }
}

function renderSymptoms() {
  const cropId = state.selectedCrop;
  const query = symptomSearch.value.trim().toLowerCase();
  const symptoms = cropId ? (state.symptomsByCrop[cropId] || []) : [];
  const filtered = symptoms.filter(symptom => symptom.toLowerCase().includes(query));

  symptomCountLabel.textContent = cropId ? `${filtered.length} symptoms shown` : "Select a crop to load symptoms";
  selectedCountLabel.textContent = `${state.selectedSymptoms.length} selected`;

  if (!cropId) {
    symptomGrid.innerHTML = `<div class="empty-state">Choose a crop in Step 1 to unlock the symptom checklist.</div>`;
    updateButtons();
    return;
  }

  if (state.loadingSymptoms) {
    symptomGrid.innerHTML = `<div class="empty-state">Loading crop symptoms from the backend API...</div>`;
    updateButtons();
    return;
  }

  if (!filtered.length) {
    symptomGrid.innerHTML = `<div class="empty-state">No symptoms matched your search. Try a broader term such as <strong>spots</strong>, <strong>wilt</strong>, or <strong>powdery</strong>.</div>`;
    updateButtons();
    return;
  }

  symptomGrid.innerHTML = filtered.map(symptom => `
    <label class="symptom-item">
      <input type="checkbox" value="${escapeAttribute(symptom)}" ${state.selectedSymptoms.includes(symptom) ? "checked" : ""}>
      <div>
        <strong>${escapeHtml(toTitleCase(symptom))}</strong>
        <span>Include this observed symptom in the API diagnosis request.</span>
      </div>
    </label>
  `).join("");

  symptomGrid.querySelectorAll('input[type="checkbox"]').forEach(checkbox => {
    checkbox.addEventListener("change", event => {
      const symptom = event.target.value;
      if (event.target.checked) {
        if (!state.selectedSymptoms.includes(symptom)) state.selectedSymptoms.push(symptom);
      } else {
        state.selectedSymptoms = state.selectedSymptoms.filter(item => item !== symptom);
      }
      selectedCountLabel.textContent = `${state.selectedSymptoms.length} selected`;
      updateButtons();
    });
  });

  updateButtons();
}

async function runDiagnosis() {
  if (!state.selectedCrop || !state.selectedSymptoms.length) return;

  try {
    const data = await api("/api/diagnose", {
      method: "POST",
      body: JSON.stringify({ crop: state.selectedCrop, symptoms: state.selectedSymptoms })
    });
    state.currentResults = data.results || [];
    state.reportText = data.report_text || "";
    reportOutput.value = state.reportText;
    await refreshHistory();
    goToStep(3);
    renderResults();
  } catch (error) {
    resultsContainer.innerHTML = `<div class="empty-state">${escapeHtml(error.message)}</div>`;
    goToStep(3);
  }
}

function renderResults() {
  if (!state.currentResults.length) {
    resultsContainer.innerHTML = `<div class="empty-state">Run the diagnosis engine after selecting a crop and symptoms. Results now come from the backend API and are saved to the server-side history log.</div>`;
    return;
  }

  resultsContainer.innerHTML = state.currentResults.map((result, index) => `
    <article class="result-card" style="animation-delay:${index * 0.1}s">
      <div class="result-head">
        <div>
          <h3 class="disease-name">${escapeHtml(result.name)}</h3>
          <div class="badge-row">
            <span class="badge severity-${result.severity.toLowerCase()}">${escapeHtml(result.severity)}</span>
            <span class="badge cause">${escapeHtml(result.cause)}</span>
          </div>
        </div>
        <div class="meter">
          <div class="meter-label">
            <span>Confidence Score</span>
            <strong>${result.confidence}%</strong>
          </div>
          <div class="meter-track"><div class="meter-fill" data-confidence="${result.confidence}"></div></div>
        </div>
      </div>
      <div class="result-body">
        <div class="info-block">
          <h4>Description</h4>
          <p>${escapeHtml(result.description)}</p>
        </div>
        <div class="info-block">
          <h4>Treatment Plan</h4>
          <ol>${result.treatment.map(step => `<li>${escapeHtml(step)}</li>`).join("")}</ol>
        </div>
        <div class="info-block">
          <h4>Prevention Tips</h4>
          <ul>${result.prevention.map(tip => `<li>${escapeHtml(tip)}</li>`).join("")}</ul>
        </div>
      </div>
    </article>
  `).join("");

  requestAnimationFrame(() => {
    document.querySelectorAll(".meter-fill").forEach(meter => {
      meter.style.width = meter.dataset.confidence + "%";
    });
  });
}

async function refreshHistory() {
  const data = await api("/api/history?limit=5");
  state.history = data.history || [];
  renderHistory();
}

function renderHistory() {
  if (!state.history.length) {
    historyList.innerHTML = `<div class="empty-state">No server-side diagnosis history yet. Run the expert system and the backend will store the latest five sessions.</div>`;
    return;
  }

  historyList.innerHTML = state.history.map(entry => `
    <article class="history-card">
      <strong>${escapeHtml(entry.crop_name)} • ${escapeHtml(entry.top_disease)}</strong>
      <span>${entry.symptoms.slice(0, 3).map(item => escapeHtml(toTitleCase(item))).join(", ")}${entry.symptoms.length > 3 ? "..." : ""}</span>
      <div class="history-chip">${entry.confidence}% confidence</div>
      <small>${escapeHtml(entry.created_at)}</small>
    </article>
  `).join("");
}

function goToStep(step) {
  state.currentStep = step;
  document.querySelectorAll(".step-content").forEach(panel => {
    panel.classList.toggle("active", panel.id === `step-${step}`);
  });
  updateProgress();
}

function updateProgress() {
  const labels = { 1: "Step 1 of 3 — Select a Crop", 2: "Step 2 of 3 — Choose Symptoms", 3: "Step 3 of 3 — View Diagnosis" };
  const widths = { 1: "33%", 2: "66%", 3: "100%" };
  const crop = state.crops.find(item => item.id === state.selectedCrop);
  progressLabel.textContent = labels[state.currentStep];
  progressFill.style.width = widths[state.currentStep];
  selectionSummary.textContent = crop ? `${crop.name} selected${state.selectedSymptoms.length ? ` • ${state.selectedSymptoms.length} symptoms marked` : ""}` : "No crop selected yet";
  selectedCropPill.textContent = crop ? `${crop.icon} ${crop.name}` : "No crop selected";
  symptomCropPill.textContent = crop ? `Crop: ${crop.name}` : "Crop: —";
  resultsCropPill.textContent = crop ? `Crop: ${crop.name}` : "Crop: —";
  updateButtons();
}

function updateButtons() {
  document.getElementById("toSymptomsBtn").disabled = !state.selectedCrop;
  document.getElementById("diagnoseBtn").disabled = !state.selectedCrop || state.selectedSymptoms.length === 0 || state.loadingSymptoms;
}

function resetDiagnosis() {
  state.currentStep = 1;
  state.selectedCrop = "";
  state.selectedSymptoms = [];
  state.currentResults = [];
  state.reportText = "";
  symptomSearch.value = "";
  reportOutput.value = "";
  renderCrops();
  renderSymptoms();
  renderResults();
  goToStep(1);
}

function generateReport() {
  reportOutput.value = state.reportText || "No diagnosis report available yet. Select a crop, choose symptoms, and run the diagnosis first.";
}

async function copyReport() {
  if (!reportOutput.value) generateReport();
  try {
    await navigator.clipboard.writeText(reportOutput.value);
    const button = document.getElementById("copyReportBtn");
    const original = button.textContent;
    button.textContent = "Copied";
    setTimeout(() => { button.textContent = original; }, 1400);
  } catch (error) {
    reportOutput.select();
    document.execCommand("copy");
  }
}

function loadTheme() {
  const savedTheme = localStorage.getItem("plantDiagnosisTheme");
  if (savedTheme === "light") document.body.classList.add("light");
  updateThemeButton();
}

function toggleTheme() {
  document.body.classList.toggle("light");
  localStorage.setItem("plantDiagnosisTheme", document.body.classList.contains("light") ? "light" : "dark");
  updateThemeButton();
}

function updateThemeButton() {
  themeToggle.textContent = document.body.classList.contains("light") ? "☀️ Light Mode" : "🌙 Dark Mode";
}

function renderBackendError(message) {
  cropGrid.innerHTML = `<div class="empty-state">Backend connection failed: ${escapeHtml(message)}. Start the Python server, then refresh this page.</div>`;
  symptomGrid.innerHTML = `<div class="empty-state">The symptom API is unavailable until the backend is running.</div>`;
  resultsContainer.innerHTML = `<div class="empty-state">The diagnosis API is unavailable until the backend is running.</div>`;
  historyList.innerHTML = `<div class="empty-state">History will appear here once the backend API is available.</div>`;
}

function escapeHtml(value) {
  return String(value).replaceAll("&", "&amp;").replaceAll("<", "&lt;").replaceAll(">", "&gt;").replaceAll('"', "&quot;");
}

function escapeAttribute(value) {
  return escapeHtml(value).replaceAll("'", "&#39;");
}

function toTitleCase(text) {
  return text.replace(/\b\w/g, char => char.toUpperCase());
}

init();
