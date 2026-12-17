const API = "/api/pv";
const $ = (id) => document.getElementById(id);
const modal = $("caseModal");
let toastTimer;

function showToast(message) {
  const toast = $("toast");
  toast.textContent = message;
  toast.classList.add("show");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => toast.classList.remove("show"), 3000);
}
function openModal() { modal.classList.remove("hidden"); }
function closeModal() { modal.classList.add("hidden"); $("caseForm").reset(); }

$("newCaseBtn").addEventListener("click", openModal);
$("closeModal").addEventListener("click", closeModal);
$("cancelBtn").addEventListener("click", closeModal);
$("refreshBtn").addEventListener("click", loadData);
$("searchInput").addEventListener("input", loadCases);
$("statusFilter").addEventListener("change", loadCases);

function escapeHtml(value) {
  return String(value ?? "").replace(/[&<>"']/g, c => ({
    "&":"&amp;", "<":"&lt;", ">":"&gt;", '"':"&quot;", "'":"&#39;"
  }[c]));
}
function prettyStatus(status) { return status.replaceAll("_", " "); }

async function loadDashboard() {
  const response = await fetch(`${API}/dashboard`);
  if (!response.ok) throw new Error("Could not load dashboard");
  const data = await response.json();
  $("totalCases").textContent = data.total_cases;
  $("newCases").textContent = data.new_cases;
  $("reviewCases").textContent = data.under_review;
  $("closedCases").textContent = data.closed_cases;
}
async function loadCases() {
  const params = new URLSearchParams();
  if ($("statusFilter").value) params.set("status", $("statusFilter").value);
  if ($("searchInput").value.trim()) params.set("search", $("searchInput").value.trim());
  const response = await fetch(`${API}/cases?${params}`);
  if (!response.ok) throw new Error("Could not load cases");
  const cases = await response.json();
  $("caseCount").textContent = `${cases.length} case${cases.length === 1 ? "" : "s"}`;
  $("caseRows").innerHTML = cases.length ? cases.map(c => `
    <tr>
      <td><button class="case-link" data-case="${escapeHtml(c.case_id)}">${escapeHtml(c.case_id)}</button></td>
      <td>${escapeHtml(c.drug_name)}</td>
      <td>${escapeHtml(c.reaction)}</td>
      <td>${escapeHtml(c.event_date)}</td>
      <td><span class="pill ${escapeHtml(c.status)}">${escapeHtml(prettyStatus(c.status))}</span></td>
      <td><button class="text-btn" data-case="${escapeHtml(c.case_id)}">View</button></td>
    </tr>`).join("") : `<tr><td colspan="6" class="empty">No cases found. Create your first demo case.</td></tr>`;
  document.querySelectorAll("[data-case]").forEach(btn => btn.addEventListener("click", () => viewCase(btn.dataset.case)));
}
async function viewCase(caseId) {
  try {
    const [caseRes, auditRes] = await Promise.all([
      fetch(`${API}/cases/${encodeURIComponent(caseId)}`),
      fetch(`${API}/cases/${encodeURIComponent(caseId)}/audit`)
    ]);
    if (!caseRes.ok) throw new Error("Case not found");
    const c = await caseRes.json();
    const audit = await auditRes.json();
    const summary = [
      `Case: ${c.case_id}`, `Medicine: ${c.drug_name}`, `Reaction: ${c.reaction}`,
      `Event date: ${c.event_date}`, `Patient reference: ${c.patient_reference}`,
      `Reporter: ${c.reporter_name} (${c.reporter_email})`, `Status: ${c.status}`,
      `Description: ${c.description}`, "", "Audit history:",
      ...audit.map(a => `${a.created_at}: ${a.action} – ${a.details || ""}`)
    ].join("\n");
    alert(summary);
  } catch (error) { showToast(error.message); }
}
$("caseForm").addEventListener("submit", async (event) => {
  event.preventDefault();
  const form = new FormData(event.target);
  const payload = Object.fromEntries(form.entries());
  $("saveBtn").disabled = true;
  $("saveBtn").textContent = "Saving…";
  try {
    const response = await fetch(`${API}/cases`, {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify(payload)
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail?.[0]?.msg || data.detail || "Could not create case");
    closeModal();
    showToast(`Case ${data.case_id} created successfully`);
    await loadData();
  } catch (error) { showToast(error.message); }
  finally { $("saveBtn").disabled = false; $("saveBtn").textContent = "Create case"; }
});
async function loadData() {
  try { await Promise.all([loadDashboard(), loadCases()]); }
  catch (error) { showToast(`${error.message}. Check that the API and database are running.`); }
}
loadData();
