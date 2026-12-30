
const API = "/api/pv";
const QUALITY_API = "/api/quality";
const DOCUMENT_API = "/api/documents";

const $ = (id) => document.getElementById(id);
const modal = $("caseModal");

let toastTimer;
let qualityDeviations = [];
let qualityCapas = [];
let documents = [];

function showToast(message) {
  const toast = $("toast");
  toast.textContent = message;
  toast.classList.add("show");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => toast.classList.remove("show"), 3500);
}

function openModal() {
  modal.classList.remove("hidden");
}

function closeModal() {
  modal.classList.add("hidden");
  $("caseForm").reset();
}

$("newCaseBtn").addEventListener("click", openModal);
$("closeModal").addEventListener("click", closeModal);
$("cancelBtn").addEventListener("click", closeModal);
$("refreshBtn").addEventListener("click", loadData);
$("searchInput").addEventListener("input", loadCases);
$("statusFilter").addEventListener("change", loadCases);
$("qualityRefreshBtn").addEventListener("click", loadQualityData);
$("qualitySearch").addEventListener("input", renderFilteredDeviations);
$("qualityStatus").addEventListener("change", renderFilteredDeviations);

// Navigation
function showView(view) {
  const isQuality = view === "quality";
  const isDocuments = view === "documents";

  $("pvView").classList.toggle("hidden", isQuality || isDocuments);
  $("qualityView").classList.toggle("hidden", !isQuality);
  $("documentView").classList.toggle("hidden", !isDocuments);

  $("pvNav").classList.toggle("active", !isQuality && !isDocuments);
  $("qualityNav").classList.toggle("active", isQuality);
  $("documentNav").classList.toggle("active", isDocuments);

  $("casesNav").classList.toggle("hidden", isQuality || isDocuments);
  $("deviationsNav").classList.toggle("hidden", !isQuality);
  $("documentsNav").classList.toggle("hidden", !isDocuments);

  if (isQuality) loadQualityData();
  if (isDocuments) loadDocuments();
}

$("pvNav").addEventListener("click", () => showView("pv"));
$("qualityNav").addEventListener("click", () => showView("quality"));
$("documentNav").addEventListener("click", () => showView("documents"));
$("documentsNav").addEventListener("click", (event) => {
  event.preventDefault();
  showView("documents");
});

// Common helpers
function escapeHtml(value) {
  return String(value ?? "").replace(/[&<>"']/g, c => ({
    "&": "&amp;",
    "<": "&lt;",
    ">": "&gt;",
    '"': "&quot;",
    "'": "&#39;"
  }[c]));
}

function prettyStatus(status) {
  return String(status || "").replaceAll("_", " ");
}

function pill(value) {
  const safe = escapeHtml(value || "UNKNOWN");
  return `<span class="pill status-${safe}">${escapeHtml(prettyStatus(value || "UNKNOWN"))}</span>`;
}

function formatDate(value) {
  if (!value) return "—";
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? escapeHtml(value) : date.toLocaleString();
}

async function getErrorMessage(response, fallback) {
  try {
    const data = await response.json();
    return data.detail?.[0]?.msg || data.detail || fallback;
  } catch {
    return fallback;
  }
}

// ======================================
// USE CASE 1 - PHARMACOVIGILANCE
// ======================================

async function loadDashboard() {
  const response = await fetch(`${API}/dashboard`);

  if (!response.ok) {
    throw new Error("Could not load Pharmacovigilance dashboard");
  }

  const data = await response.json();

  $("totalCases").textContent = data.total_cases;
  $("newCases").textContent = data.new_cases;
  $("reviewCases").textContent = data.under_review;
  $("closedCases").textContent = data.closed_cases;
}

async function loadCases() {
  const params = new URLSearchParams();

  if ($("statusFilter").value) {
    params.set("status", $("statusFilter").value);
  }

  if ($("searchInput").value.trim()) {
    params.set("search", $("searchInput").value.trim());
  }

  const response = await fetch(`${API}/cases?${params}`);

  if (!response.ok) {
    throw new Error("Could not load safety cases");
  }

  const cases = await response.json();

  $("caseCount").textContent =
    `${cases.length} case${cases.length === 1 ? "" : "s"}`;

  $("caseRows").innerHTML = cases.length
    ? cases.map(c => `
      <tr>
        <td>
          <button class="case-link" data-case="${escapeHtml(c.case_id)}">
            ${escapeHtml(c.case_id)}
          </button>
        </td>
        <td>${escapeHtml(c.drug_name)}</td>
        <td>${escapeHtml(c.reaction)}</td>
        <td>${escapeHtml(c.event_date)}</td>
        <td>${pill(c.status)}</td>
        <td>
          <button class="text-btn" data-case="${escapeHtml(c.case_id)}">
            View
          </button>
        </td>
      </tr>
    `).join("")
    : `<tr><td colspan="6" class="empty">No cases found. Create your first demo case.</td></tr>`;

  document.querySelectorAll("[data-case]").forEach(btn => {
    btn.addEventListener("click", () => viewCase(btn.dataset.case));
  });
}

async function viewCase(caseId) {
  try {
    const [caseRes, auditRes] = await Promise.all([
      fetch(`${API}/cases/${encodeURIComponent(caseId)}`),
      fetch(`${API}/cases/${encodeURIComponent(caseId)}/audit`)
    ]);

    if (!caseRes.ok) throw new Error("Case not found");

    const c = await caseRes.json();
    const audit = auditRes.ok ? await auditRes.json() : [];

    const summary = [
      `Case: ${c.case_id}`,
      `Medicine: ${c.drug_name}`,
      `Reaction: ${c.reaction}`,
      `Event date: ${c.event_date}`,
      `Patient reference: ${c.patient_reference}`,
      `Reporter: ${c.reporter_name} (${c.reporter_email})`,
      `Status: ${c.status}`,
      `Description: ${c.description}`,
      "",
      "Audit history:",
      ...audit.map(a => `${a.created_at}: ${a.action} - ${a.details || ""}`)
    ].join("\n");

    alert(summary);
  } catch (error) {
    showToast(error.message);
  }
}

$("caseForm").addEventListener("submit", async (event) => {
  event.preventDefault();

  const payload = Object.fromEntries(new FormData(event.target).entries());

  $("saveBtn").disabled = true;
  $("saveBtn").textContent = "Saving…";

  try {
    const response = await fetch(`${API}/cases`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload)
    });

    if (!response.ok) {
      throw new Error(await getErrorMessage(response, "Could not create case"));
    }

    const data = await response.json();

    closeModal();
    showToast(`Case ${data.case_id} created successfully`);

    await loadData();
  } catch (error) {
    showToast(error.message);
  } finally {
    $("saveBtn").disabled = false;
    $("saveBtn").textContent = "Create case";
  }
});

// ======================================
// USE CASE 2 - QUALITY MANAGEMENT
// ======================================

async function loadQualityData() {
  $("deviationRows").innerHTML =
    `<tr><td colspan="7" class="empty">Loading deviations…</td></tr>`;

  $("capaRows").innerHTML =
    `<tr><td colspan="7" class="empty">Loading CAPA actions…</td></tr>`;

  try {
    const [dashboardResponse, deviationResponse] = await Promise.all([
      fetch(`${QUALITY_API}/dashboard`),
      fetch(`${QUALITY_API}/deviations`)
    ]);

    if (!dashboardResponse.ok) {
      throw new Error("Could not load Quality dashboard metrics");
    }

    if (!deviationResponse.ok) {
      throw new Error("Could not load deviation register");
    }

    const metrics = await dashboardResponse.json();
    qualityDeviations = await deviationResponse.json();

    $("qTotal").textContent = metrics.total_deviations;
    $("qOpen").textContent = metrics.open;
    $("qInvestigation").textContent = metrics.under_investigation;
    $("qCapaProgress").textContent = metrics.capa_in_progress;
    $("qPending").textContent = metrics.pending_verification;
    $("qClosed").textContent = metrics.closed;
    $("qOpenActions").textContent = metrics.open_capa_actions;
    $("qActiveActions").textContent = metrics.in_progress_capa_actions;
    $("qCompletedActions").textContent = metrics.completed_capa_actions;

    const capaResults = await Promise.all(
      qualityDeviations.map(async deviation => {
        const response = await fetch(
          `${QUALITY_API}/deviations/${encodeURIComponent(deviation.deviation_code)}/capa`
        );

        if (!response.ok) {
          throw new Error(
            `Could not load CAPA actions for ${deviation.deviation_code}`
          );
        }

        return response.json();
      })
    );

    qualityCapas = capaResults.flat().map(action => {
      const parent = qualityDeviations.find(
        d => d.id === action.deviation_id
      );

      return {
        ...action,
        deviation_code: parent?.deviation_code || "—"
      };
    });

    $("qCorrective").textContent =
      qualityCapas.filter(c => c.action_type === "CORRECTIVE").length;

    $("qPreventive").textContent =
      qualityCapas.filter(c => c.action_type === "PREVENTIVE").length;

    renderQualityCharts();
    renderFilteredDeviations();
    renderCapas();

  } catch (error) {
    $("deviationRows").innerHTML =
      `<tr><td colspan="7" class="empty">${escapeHtml(error.message)}</td></tr>`;

    $("capaRows").innerHTML =
      `<tr><td colspan="7" class="empty">CAPA data unavailable.</td></tr>`;

    showToast(`${error.message}. Check that the API and database are running.`);
  }
}

function renderQualityCharts() {
  const statusItems = [
    { label: "Open", key: "OPEN", color: "#64748b" },
    { label: "Under investigation", key: "UNDER_INVESTIGATION", color: "#8b5cf6" },
    { label: "CAPA in progress", key: "CAPA_IN_PROGRESS", color: "#2563eb" },
    { label: "Pending verification", key: "PENDING_VERIFICATION", color: "#f59e0b" },
    { label: "Closed", key: "CLOSED", color: "#16a34a" }
  ];

  const total = qualityDeviations.length;
  let running = 0;

  const segments = statusItems.map(item => {
    const count = qualityDeviations.filter(
      d => d.status === item.key
    ).length;

    const start = total ? running / total * 100 : 0;
    running += count;
    const end = total ? running / total * 100 : 0;

    return { ...item, count, start, end };
  });

  $("deviationChartTotal").textContent = total;

  $("deviationDonut").style.background = total
    ? `conic-gradient(${segments.filter(s => s.count).map(s =>
        `${s.color} ${s.start}% ${s.end}%`
      ).join(", ")})`
    : "conic-gradient(#e8edf4 0% 100%)";

  $("deviationLegend").innerHTML = segments.map(s => `
    <div class="legend-item">
      <span class="legend-dot" style="background:${s.color}"></span>
      <span>${s.label}</span>
      <strong>${s.count}</strong>
    </div>
  `).join("");

  const typeItems = [
    {
      label: "Corrective",
      count: qualityCapas.filter(c => c.action_type === "CORRECTIVE").length,
      color: "#2563eb"
    },
    {
      label: "Preventive",
      count: qualityCapas.filter(c => c.action_type === "PREVENTIVE").length,
      color: "#0d9488"
    }
  ];

  const maxType = Math.max(1, ...typeItems.map(x => x.count));

  $("capaTypeChart").innerHTML = typeItems.map(item => `
    <div class="bar-row">
      <div class="bar-label">
        <span>${item.label}</span>
        <strong>${item.count}</strong>
      </div>
      <div class="bar-track">
        <div class="bar-fill"
          style="width:${item.count / maxType * 100}%;background:${item.color}">
        </div>
      </div>
    </div>
  `).join("");

  const severityItems = [
    { label: "Minor", key: "MINOR", color: "#0d9488" },
    { label: "Major", key: "MAJOR", color: "#f59e0b" },
    { label: "Critical", key: "CRITICAL", color: "#dc2626" }
  ].map(item => ({
    ...item,
    count: qualityDeviations.filter(d => d.severity === item.key).length
  }));

  const maxSeverity = Math.max(1, ...severityItems.map(x => x.count));

  $("severityChart").innerHTML = severityItems.map(item => `
    <div class="severity-row">
      <div class="severity-label">
        <span>${item.label}</span>
        <strong>${item.count}</strong>
      </div>
      <div class="bar-track">
        <div class="bar-fill"
          style="width:${item.count / maxSeverity * 100}%;background:${item.color}">
        </div>
      </div>
    </div>
  `).join("");
}

function renderFilteredDeviations() {
  const term = $("qualitySearch").value.trim().toLowerCase();
  const status = $("qualityStatus").value;

  const rows = qualityDeviations.filter(d => {
    const matchesStatus = !status || d.status === status;

    const searchable = [
      d.deviation_code,
      d.title,
      d.department,
      d.category,
      d.assigned_to
    ].join(" ").toLowerCase();

    return matchesStatus && searchable.includes(term);
  });

  $("deviationCount").textContent =
    `${rows.length} deviation${rows.length === 1 ? "" : "s"}`;

  $("deviationRows").innerHTML = rows.length
    ? rows.map(d => `
      <tr>
        <td>
          <button class="case-link" data-deviation="${escapeHtml(d.deviation_code)}">
            ${escapeHtml(d.deviation_code)}
          </button>
        </td>
        <td>${escapeHtml(d.title)}</td>
        <td>${escapeHtml(d.department)}</td>
        <td>${pill(d.severity)}</td>
        <td>${escapeHtml(d.assigned_to || "Unassigned")}</td>
        <td>${pill(d.status)}</td>
        <td>
          <button class="text-btn" data-deviation="${escapeHtml(d.deviation_code)}">
            Details
          </button>
        </td>
      </tr>
    `).join("")
    : `<tr><td colspan="7" class="empty">No deviations match the selected filters.</td></tr>`;

  document.querySelectorAll("[data-deviation]").forEach(btn => {
    btn.addEventListener("click", () => viewDeviation(btn.dataset.deviation));
  });
}

function renderCapas() {
  $("capaCount").textContent =
    `${qualityCapas.length} action${qualityCapas.length === 1 ? "" : "s"}`;

  $("capaRows").innerHTML = qualityCapas.length
    ? qualityCapas.map(c => `
      <tr>
        <td>${escapeHtml(c.capa_code)}</td>
        <td>${escapeHtml(c.deviation_code)}</td>
        <td>${pill(c.action_type)}</td>
        <td class="action-description">${escapeHtml(c.description)}</td>
        <td>${escapeHtml(c.assigned_to)}</td>
        <td>${escapeHtml(c.due_date)}</td>
        <td>${pill(c.status)}</td>
      </tr>
    `).join("")
    : `<tr><td colspan="7" class="empty">No CAPA actions have been recorded yet.</td></tr>`;
}

async function viewDeviation(code) {
  try {
    const [deviationResponse, capaResponse, auditResponse] = await Promise.all([
      fetch(`${QUALITY_API}/deviations/${encodeURIComponent(code)}`),
      fetch(`${QUALITY_API}/deviations/${encodeURIComponent(code)}/capa`),
      fetch(`${QUALITY_API}/deviations/${encodeURIComponent(code)}/audit`)
    ]);

    if (!deviationResponse.ok) {
      throw new Error("Deviation details not found");
    }

    const d = await deviationResponse.json();
    const capas = capaResponse.ok ? await capaResponse.json() : [];
    const audit = auditResponse.ok ? await auditResponse.json() : [];

    const summary = [
      `Deviation: ${d.deviation_code}`,
      `Title: ${d.title}`,
      `Description: ${d.description}`,
      `Category: ${d.category}`,
      `Department: ${d.department}`,
      `Severity: ${d.severity}`,
      `Source: ${d.source}`,
      `Reported by: ${d.reported_by}`,
      `Assigned to: ${d.assigned_to || "Unassigned"}`,
      `Reported date: ${d.reported_date}`,
      `Status: ${d.status}`,
      "",
      "CAPA actions:",
      ...(capas.length
        ? capas.map(c =>
            `${c.capa_code} | ${c.action_type} | ${c.assigned_to} | Due ${c.due_date} | ${c.status}: ${c.description}`
          )
        : ["No CAPA actions"]),
      "",
      "Audit history:",
      ...(audit.length
        ? audit.map(a =>
            `${a.created_at}: ${a.action} - ${a.details || ""} (${a.actor})`
          )
        : ["No audit events"])
    ];

    alert(summary.join("\n"));

  } catch (error) {
    showToast(error.message);
  }
}

// ======================================
// USE CASE 3 - DOCUMENT INTELLIGENCE
// ======================================

function renderDocumentDashboard() {
  $("docTotal").textContent = documents.length;

  $("docProcessed").textContent =
    documents.filter(d => d.status === "PROCESSED").length;

  $("docUploaded").textContent =
    documents.filter(d => d.status === "UPLOADED").length;

  $("docFailed").textContent =
    documents.filter(d => d.status === "FAILED").length;
}

function renderDocuments() {
  const term = $("documentSearch").value.trim().toLowerCase();
  const status = $("documentStatusFilter").value;

  const filtered = documents.filter(d => {
    const searchable = [
      d.document_code,
      d.original_filename,
      d.document_type,
      d.uploaded_by
    ].join(" ").toLowerCase();

    return searchable.includes(term) && (!status || d.status === status);
  });

  $("documentCount").textContent =
    `${filtered.length} document${filtered.length === 1 ? "" : "s"}`;

  $("documentRows").innerHTML = filtered.length
    ? filtered.map(d => `
      <tr>
        <td>
          <button class="case-link" data-document="${escapeHtml(d.document_code)}">
            ${escapeHtml(d.document_code)}
          </button>
        </td>
        <td>${escapeHtml(d.original_filename)}</td>
        <td>${escapeHtml(d.document_type)}</td>
        <td>${pill(d.status)}</td>
        <td>${escapeHtml(d.uploaded_by)}</td>
        <td>${escapeHtml(formatDate(d.created_at))}</td>
        <td>
          <button class="text-btn" data-document="${escapeHtml(d.document_code)}">
            View
          </button>
        </td>
      </tr>
    `).join("")
    : `<tr><td colspan="7" class="empty">No documents found.</td></tr>`;

  document.querySelectorAll("[data-document]").forEach(btn => {
    btn.addEventListener("click", () => {
      viewDocument(btn.dataset.document);
    });
  });
}

async function loadDocuments() {
  $("documentRows").innerHTML =
    `<tr><td colspan="7" class="empty">Loading documents…</td></tr>`;

  try {
    const response = await fetch(`${DOCUMENT_API}/`);

    if (!response.ok) {
      throw new Error(
        await getErrorMessage(response, "Could not load document register")
      );
    }

    const data = await response.json();

    documents = data.documents || [];

    renderDocumentDashboard();
    renderDocuments();

  } catch (error) {
    $("documentRows").innerHTML =
      `<tr><td colspan="7" class="empty">${escapeHtml(error.message)}</td></tr>`;

    showToast(error.message);
  }
}

// PDF upload
$("documentUploadForm").addEventListener("submit", async (event) => {
  event.preventDefault();

  const fileInput = $("documentFile");
  const uploaderInput = $("documentUploadedBy");
  const uploadButton = $("documentUploadBtn");

  if (!fileInput.files.length) {
    showToast("Please select a PDF file.");
    return;
  }

  const file = fileInput.files[0];

  if (!file.name.toLowerCase().endsWith(".pdf")) {
    showToast("Only PDF files are allowed.");
    return;
  }

  if (file.size > 10 * 1024 * 1024) {
    showToast("Maximum PDF size is 10 MB.");
    return;
  }

  const formData = new FormData();
  formData.append("file", file);
  formData.append(
    "uploaded_by",
    uploaderInput.value.trim() || "poc-user"
  );

  uploadButton.disabled = true;
  uploadButton.textContent = "Uploading…";

  try {
    const response = await fetch(`${DOCUMENT_API}/upload`, {
      method: "POST",
      body: formData
    });

    if (!response.ok) {
      throw new Error(
        await getErrorMessage(response, "Document upload failed")
      );
    }

    const result = await response.json();

    event.target.reset();

    showToast(
      `Document ${result.document_code} uploaded and processed successfully`
    );

    await loadDocuments();

  } catch (error) {
    showToast(error.message);
  } finally {
    uploadButton.disabled = false;
    uploadButton.textContent = "Upload PDF";
  }
});

// Document search and filters
$("documentSearch").addEventListener("input", renderDocuments);
$("documentStatusFilter").addEventListener("change", renderDocuments);
$("documentRefreshBtn").addEventListener("click", loadDocuments);

$("closeDocumentDetails").addEventListener("click", () => {
  $("documentDetailsPanel").classList.add("hidden");
});

// View extraction and audit information
async function viewDocument(code) {
  try {
    const [extractionResponse, auditResponse] = await Promise.all([
      fetch(`${DOCUMENT_API}/${encodeURIComponent(code)}/extraction`),
      fetch(`${DOCUMENT_API}/${encodeURIComponent(code)}/audit`)
    ]);

    if (!extractionResponse.ok) {
      throw new Error(
        await getErrorMessage(
          extractionResponse,
          "Could not load document extraction"
        )
      );
    }

    if (!auditResponse.ok) {
      throw new Error(
        await getErrorMessage(auditResponse, "Could not load document audit")
      );
    }

    const extraction = await extractionResponse.json();
    const audit = await auditResponse.json();

    const document = documents.find(d => d.document_code === code);

    $("documentDetailsTitle").textContent = code;

    $("documentDetailsSubtitle").textContent =
      document
        ? `${document.original_filename} | ${document.document_type} | ${document.status}`
        : code;

    $("documentExtractedText").textContent =
      extraction.extracted_text ||
      "No selectable text was extracted from this PDF. The document may be scanned or image-based. OCR is not currently implemented.";

    $("documentAuditRows").innerHTML = audit.length
      ? audit.map(a => `
        <tr>
          <td>${escapeHtml(a.action)}</td>
          <td>${escapeHtml(a.details || "—")}</td>
          <td>${escapeHtml(a.actor)}</td>
          <td>${escapeHtml(formatDate(a.created_at))}</td>
        </tr>
      `).join("")
      : `<tr><td colspan="4" class="empty">No audit events found.</td></tr>`;

    $("documentDetailsPanel").classList.remove("hidden");

    addDocumentStatusControl(code);

  } catch (error) {
    showToast(error.message);
  }
}

// Add a status update control to the document detail panel.
function addDocumentStatusControl(code) {
  let controls = $("documentStatusControls");

  if (!controls) {
    controls = document.createElement("div");
    controls.id = "documentStatusControls";
    controls.style.margin = "12px 0";

    $("documentDetailsSubtitle").insertAdjacentElement(
      "afterend",
      controls
    );
  }

  controls.innerHTML = `
    <label for="documentNewStatus">Update document status</label>
    <select id="documentNewStatus">
      <option value="UPLOADED">UPLOADED</option>
      <option value="PROCESSED">PROCESSED</option>
      <option value="UNDER_REVIEW">UNDER REVIEW</option>
      <option value="APPROVED">APPROVED</option>
      <option value="REJECTED">REJECTED</option>
    </select>
    <button type="button" id="documentSaveStatus" class="text-btn">
      Update status
    </button>
  `;

  const current = documents.find(d => d.document_code === code);

  if (current) {
    const select = $("documentNewStatus");
    const existing = [...select.options].find(
      option => option.value === current.status
    );

    if (existing) select.value = current.status;
  }

  $("documentSaveStatus").addEventListener("click", async () => {
    const newStatus = $("documentNewStatus").value;

    try {
      const response = await fetch(
        `${DOCUMENT_API}/${encodeURIComponent(code)}/status`,
        {
          method: "PUT",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ status: newStatus })
        }
      );

      if (!response.ok) {
        throw new Error(
          await getErrorMessage(response, "Could not update document status")
        );
      }

      showToast(`Document status updated to ${newStatus}`);

      await loadDocuments();
      await viewDocument(code);

    } catch (error) {
      showToast(error.message);
    }
  });
}

// ======================================
// APPLICATION INITIALIZATION
// ======================================

async function loadData() {
  try {
    await Promise.all([
      loadDashboard(),
      loadCases()
    ]);
  } catch (error) {
    showToast(
      `${error.message}. Check that the API and database are running.`
    );
  }
}

loadData();
