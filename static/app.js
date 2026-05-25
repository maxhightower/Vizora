const $ = (id) => document.getElementById(id);
const feed = $("feed");
const statusEl = $("status");
const emptyEl = $("empty");

function showStatus(msg, isError = false) {
  statusEl.textContent = msg;
  statusEl.classList.toggle("error", isError);
  statusEl.hidden = false;
}
function clearStatus() {
  statusEl.hidden = true;
}

async function api(path, options) {
  const res = await fetch(path, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (!res.ok) {
    let detail = res.statusText;
    try {
      detail = (await res.json()).detail || detail;
    } catch (_) {}
    throw new Error(detail);
  }
  return res.status === 204 ? null : res.json();
}

function card(item) {
  const el = document.createElement("div");
  el.className = "card";
  const imgCount =
    item.metadata && item.metadata.images ? item.metadata.images.length : null;
  const sub =
    item.kind === "capture"
      ? `${item.source_url || ""}${imgCount != null ? ` · ${imgCount} images` : ""}`
      : `prompt · ${item.prompt || ""}`;
  el.innerHTML = `
    <span class="badge ${item.kind}">${item.kind}</span>
    <button class="del" title="Delete">×</button>
    <img src="${item.image_url}" loading="lazy" alt="" />
    <div class="meta">
      <div class="title">${escapeHtml(item.title || "untitled")}</div>
      <div class="sub">${escapeHtml(sub)}</div>
    </div>`;
  el.querySelector(".del").addEventListener("click", () => remove(item.id));
  return el;
}

function escapeHtml(s) {
  return String(s).replace(/[&<>"]/g, (c) =>
    ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c])
  );
}

async function load() {
  const items = await api("/api/items");
  feed.innerHTML = "";
  emptyEl.hidden = items.length > 0;
  items.forEach((it) => feed.appendChild(card(it)));
}

async function remove(id) {
  await api(`/api/items/${id}`, { method: "DELETE" });
  load();
}

async function withButton(btn, fn) {
  btn.disabled = true;
  try {
    await fn();
    clearStatus();
  } catch (e) {
    showStatus(e.message, true);
  } finally {
    btn.disabled = false;
  }
}

$("open").addEventListener("click", () =>
  withButton($("open"), async () => {
    const url = $("url").value.trim();
    if (!url) return;
    showStatus("Opening browser…");
    const r = await api("/api/browser/open", {
      method: "POST",
      body: JSON.stringify({ url }),
    });
    showStatus(`Opened: ${r.title || r.url}`);
  })
);

$("capture").addEventListener("click", () =>
  withButton($("capture"), async () => {
    showStatus("Capturing current page…");
    await api("/api/capture", { method: "POST" });
    await load();
  })
);

$("generate").addEventListener("click", () =>
  withButton($("generate"), async () => {
    const prompt = $("prompt").value.trim();
    if (!prompt) return;
    showStatus("Generating…");
    await api("/api/generate", {
      method: "POST",
      body: JSON.stringify({ prompt }),
    });
    $("prompt").value = "";
    await load();
  })
);

load();
