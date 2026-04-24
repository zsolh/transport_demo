const money = (value) => `€${value}`;
const chartColors = ["#0f766e", "#2563eb", "#f59e0b", "#dc2626", "#7c3aed", "#16a34a", "#64748b"];

function percent(value, total) {
  return total > 0 ? Math.round((value / total) * 100) : 0;
}

function renderEvent(event) {
  return `
    <article class="mini-row">
      <strong>${event.order} · ${event.to}</strong>
      <span>${event.note}</span>
      <small>${event.actor} / ${event.created_at}</small>
    </article>
  `;
}

function renderOrder(order) {
  const issue = order.issue ? ` / ${order.issue}` : "";
  return `
    <article class="mini-row">
      <strong>${order.order_no} · ${order.status}</strong>
      <span>${order.client} / ${order.lane}</span>
      <small>${order.eta}${issue}</small>
    </article>
  `;
}

function renderStatusDonut(statusData) {
  const donut = document.querySelector("#statusDonut");
  const legend = document.querySelector("#statusLegend");
  if (!donut || !legend) return;

  const visible = statusData.filter((item) => item.value > 0);
  const total = visible.reduce((sum, item) => sum + item.value, 0);
  let cursor = 0;
  const slices = visible.map((item, index) => {
    const start = cursor;
    cursor += percent(item.value, total);
    return `${chartColors[index % chartColors.length]} ${start}% ${cursor}%`;
  });

  donut.style.background = slices.length ? `conic-gradient(${slices.join(", ")})` : "#d9e0ea";
  donut.innerHTML = `<strong>${total}</strong><span>orders</span>`;
  legend.innerHTML = visible.map((item, index) => `
    <div><i style="background:${chartColors[index % chartColors.length]}"></i><span>${item.label}</span><strong>${item.value}</strong></div>
  `).join("");
}

function renderFinanceBars(financeData) {
  const chart = document.querySelector("#financeBars");
  if (!chart) return;

  const maxValue = Math.max(...financeData.flatMap((item) => [item.revenue, item.margin]), 1);
  chart.innerHTML = financeData.map((item) => `
    <div class="bar-group">
      <span>${item.label}</span>
      <div class="bar-track"><i class="revenue-bar" style="width:${percent(item.revenue, maxValue)}%"></i></div>
      <div class="bar-track"><i class="margin-bar" style="width:${percent(item.margin, maxValue)}%"></i></div>
      <small>Revenue ${money(item.revenue)} / margin ${money(item.margin)}</small>
    </div>
  `).join("");
}

function renderDispatcherBars(dispatcherData) {
  const chart = document.querySelector("#dispatcherBars");
  if (!chart) return;

  const maxValue = Math.max(...dispatcherData.map((item) => item.value), 1);
  chart.innerHTML = dispatcherData.map((item, index) => `
    <div class="hbar-row">
      <span>${item.label}</span>
      <div class="bar-track"><i style="width:${percent(item.value, maxValue)}%; background:${chartColors[index % chartColors.length]}"></i></div>
      <strong>${item.value}</strong>
    </div>
  `).join("");
}

function renderActivityBars(activityData) {
  const chart = document.querySelector("#activityBars");
  if (!chart) return;

  const maxValue = Math.max(...activityData.map((item) => item.value), 1);
  chart.innerHTML = activityData.map((item) => `
    <div class="spark-column">
      <i style="height:${Math.max(14, percent(item.value, maxValue))}%"></i>
      <span>${item.label}</span>
    </div>
  `).join("");
}

function renderManagerCharts(charts) {
  if (!charts) return;
  renderStatusDonut(charts.status || []);
  renderFinanceBars(charts.finance || []);
  renderDispatcherBars(charts.dispatchers || []);
  renderActivityBars(charts.activity || []);
}

async function refreshManagerReport() {
  const eventFeed = document.querySelector("#eventFeed");
  const orderHealth = document.querySelector("#orderHealth");
  if (!eventFeed || !orderHealth) return;

  const response = await fetch("/api/report", { headers: { Accept: "application/json" } });
  if (!response.ok) return;

  const data = await response.json();
  document.querySelector('[data-metric="active"]').textContent = data.metrics.active;
  document.querySelector('[data-metric="delayed"]').textContent = data.metrics.delayed;
  document.querySelector('[data-metric="revenue"]').textContent = money(data.metrics.revenue);
  document.querySelector('[data-metric="margin"]').textContent = money(data.metrics.margin);
  eventFeed.innerHTML = data.events.map(renderEvent).join("");
  orderHealth.innerHTML = data.orders.map(renderOrder).join("");
  renderManagerCharts(data.charts);
}

async function submitQuickUpdate(form) {
  const orderId = form.dataset.orderId;
  const formData = new FormData(form);
  const response = await fetch(`/api/orders/${orderId}/status`, {
    method: "POST",
    headers: { "Content-Type": "application/json", Accept: "application/json" },
    body: JSON.stringify({
      actor: "Dispatcher console",
      status: formData.get("status"),
      eta: formData.get("eta"),
      note: `Dispatcher changed status to ${formData.get("status")}.`,
    }),
  });

  if (response.ok) {
    form.closest(".dispatch-card").classList.add("updated");
    setTimeout(() => window.location.reload(), 450);
  }
}

document.querySelectorAll(".quick-update").forEach((form) => {
  form.addEventListener("submit", (event) => {
    event.preventDefault();
    submitQuickUpdate(form);
  });
});

if (document.querySelector("#eventFeed")) {
  renderManagerCharts(window.initialCharts);
  refreshManagerReport();
  setInterval(refreshManagerReport, 5000);
}
