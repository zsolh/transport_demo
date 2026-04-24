const money = (value) => `€${value}`;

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
  refreshManagerReport();
  setInterval(refreshManagerReport, 5000);
}
