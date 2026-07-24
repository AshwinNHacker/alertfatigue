const form = document.getElementById("txn-form");
const resultDiv = document.getElementById("result");
const historyBody = document.querySelector("#history-table tbody");
const gatewayOverride = document.getElementById("gateway-override");
const gatewayUrlLabel = document.getElementById("gateway-url");

function getGatewayUrl() {
  return gatewayOverride.value.trim() || "http://localhost:4000";
}

gatewayOverride.addEventListener("input", () => {
  gatewayUrlLabel.textContent = getGatewayUrl();
});

form.addEventListener("submit", async (e) => {
  e.preventDefault();
  const formData = new FormData(form);

  const txn = {
    customer_id: formData.get("customer_id"),
    amount: parseFloat(formData.get("amount")),
    country: formData.get("country"),
    merchant_category: formData.get("merchant_category"),
    hour_of_day: parseInt(formData.get("hour_of_day"), 10),
    is_new_device: formData.get("is_new_device") === "on",
    is_new_beneficiary: formData.get("is_new_beneficiary") === "on",
    distance_from_home_km: parseFloat(formData.get("distance_from_home_km")),
  };

  resultDiv.textContent = "Scoring...";

  try {
    const res = await fetch(`${getGatewayUrl()}/transactions`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(txn),
    });
    const data = await res.json();
    renderResult(data);
    addToHistory(txn, data);
  } catch (err) {
    resultDiv.innerHTML = `<span style="color:#b33636">Could not reach the gateway at ${getGatewayUrl()}. Is it running? (${err.message})</span>`;
  }
});

function renderResult(data) {
  const badgeClass = `decision-${data.decision}`;
  const reasons = (data.reasons || [])
    .map((r) => `<li>${escapeHtml(r)}</li>`)
    .join("");
  const amlFlags = (data.aml_flags || [])
    .map((f) => `<li><strong>${escapeHtml(f.code)}:</strong> ${escapeHtml(f.message)}</li>`)
    .join("");

  resultDiv.innerHTML = `
    <span class="decision-badge ${badgeClass}">${escapeHtml(data.decision || "unknown")}</span>
    ${data.score !== null && data.score !== undefined ? ` — risk score ${data.score}` : ""}
    ${data.note ? `<p><em>${escapeHtml(data.note)}</em></p>` : ""}
    ${reasons ? `<p><strong>Reasons:</strong></p><ul class="reasons">${reasons}</ul>` : ""}
    ${amlFlags ? `<p><strong>AML flags:</strong></p><ul class="reasons">${amlFlags}</ul>` : ""}
  `;
}

function addToHistory(txn, data) {
  const row = document.createElement("tr");
  const topReason = (data.reasons && data.reasons[0]) || (data.aml_flags && data.aml_flags[0]?.message) || "—";
  row.innerHTML = `
    <td>${escapeHtml(txn.customer_id)}</td>
    <td>$${txn.amount.toFixed(2)}</td>
    <td><span class="decision-badge decision-${data.decision}">${escapeHtml(data.decision)}</span></td>
    <td>${data.score ?? "—"}</td>
    <td>${escapeHtml(topReason)}</td>
  `;
  historyBody.prepend(row);
}

function escapeHtml(str) {
  const div = document.createElement("div");
  div.textContent = str;
  return div.innerHTML;
}
