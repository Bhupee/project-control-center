/* ── Project Control Center — Frontend ── */

const API = "";          // same origin
let currentProjectId = null;
let currentTodoFilter = "ALL";
let allTodos = [];

mermaid.initialize({
  startOnLoad: false,
  theme: "dark",
  themeVariables: {
    darkMode: true,
    background: "#161b22",
    primaryColor: "#1f3a5f",
    primaryTextColor: "#e6edf3",
    primaryBorderColor: "#30363d",
    lineColor: "#58a6ff",
    secondaryColor: "#21262d",
    tertiaryColor: "#1c2330",
    fontFamily: "'JetBrains Mono', monospace",
    fontSize: "14px",
  },
  mindmap: { padding: 20 },
});

// ── Utilities ──

async function apiFetch(url) {
  const res = await fetch(url);
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}

function showToast(msg, type = "") {
  const t = document.getElementById("toast");
  t.textContent = msg;
  t.className = `toast ${type}`;
  clearTimeout(t._timer);
  t._timer = setTimeout(() => t.classList.add("hidden"), 3000);
}

function formatBytes(bytes) {
  if (!bytes) return "";
  if (bytes < 1024) return `${bytes} B`;
  return `${(bytes / 1024).toFixed(1)} KB`;
}

function parseMd(text) {
  return text
    .replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>")
    .replace(/`(.+?)`/g, `<code style="font-family:var(--mono);background:var(--bg4);padding:1px 5px;border-radius:3px">$1</code>`);
}

// ── Modal helpers ──

function openModal(id) { document.getElementById(id).classList.remove("hidden"); }
function closeModal(id) { document.getElementById(id).classList.add("hidden"); }

function confirm(title, message) {
  return new Promise((resolve) => {
    document.getElementById("confirm-title").textContent = title;
    document.getElementById("confirm-message").textContent = message;
    openModal("confirm-overlay");

    const ok = document.getElementById("confirm-ok");
    const cancel = document.getElementById("confirm-cancel");

    function cleanup(val) {
      closeModal("confirm-overlay");
      ok.removeEventListener("click", onOk);
      cancel.removeEventListener("click", onCancel);
      resolve(val);
    }
    const onOk = () => cleanup(true);
    const onCancel = () => cleanup(false);
    ok.addEventListener("click", onOk);
    cancel.addEventListener("click", onCancel);
  });
}

// ── Sidebar ──

async function loadProjectList() {
  const list = document.getElementById("project-list");
  const countEl = document.getElementById("project-count");
  list.innerHTML = `<li><div class="skeleton skeleton-line" style="margin:6px 8px;width:80%"></div></li>`.repeat(3);

  const projects = await apiFetch(`${API}/api/projects`);
  countEl.textContent = `${projects.length} project${projects.length !== 1 ? "s" : ""}`;
  list.innerHTML = "";

  if (!projects.length) {
    list.innerHTML = `<li style="padding:10px 10px;color:var(--text3);font-size:13px">No projects yet</li>`;
    return;
  }

  projects.forEach((p) => {
    const li = document.createElement("li");
    const btn = document.createElement("button");
    btn.className = `project-item ${p.id === currentProjectId ? "active" : ""}`;
    btn.dataset.id = p.id;
    btn.innerHTML = `
      <span class="project-item-dot"></span>
      <span class="project-item-name">${p.name}</span>
      <span class="project-item-lang">${p.language}</span>
    `;
    btn.addEventListener("click", () => selectProject(p.id));
    li.appendChild(btn);
    list.appendChild(li);
  });
}

// ── Project selection ──

async function selectProject(id) {
  currentProjectId = id;

  // Highlight sidebar
  document.querySelectorAll(".project-item").forEach((el) => {
    el.classList.toggle("active", el.dataset.id === id);
  });

  document.getElementById("welcome-screen").classList.add("hidden");
  document.getElementById("project-view").classList.remove("hidden");

  // Load project metadata
  const p = await apiFetch(`${API}/api/projects/${id}`);

  document.getElementById("proj-name").textContent = p.name;
  document.getElementById("proj-path").textContent = p.path;

  const tagsEl = document.getElementById("proj-tags");
  tagsEl.innerHTML = [p.language, ...(p.tags || [])].map((t) => `<span class="tag">${t}</span>`).join("");

  // Reset to summary tab
  switchTab("summary");

  // Load summary immediately
  await loadSummary(id);
}

// ── Tabs ──

function switchTab(name) {
  document.querySelectorAll(".tab").forEach((t) => t.classList.toggle("active", t.dataset.tab === name));
  document.querySelectorAll(".tab-panel").forEach((p) => {
    p.classList.toggle("hidden", p.id !== `tab-${name}`);
  });

  switch (name) {
    case "tree":    loadTree(currentProjectId); break;
    case "todos":   loadTodos(currentProjectId); break;
    case "git":     loadGit(currentProjectId); break;
    case "mindmap": loadMindmap(currentProjectId); break;
  }
}

// ── Summary ──

async function loadSummary(id) {
  const { summary } = await apiFetch(`${API}/api/projects/${id}/summary`);

  const healthBadge = document.getElementById("proj-health-badge");
  healthBadge.textContent = summary.health;
  healthBadge.className = `health-badge ${summary.health}`;

  const statsGrid = document.getElementById("stats-grid");
  const s = summary.stats;
  statsGrid.innerHTML = [
    { label: "Files", value: s.files, cls: "blue" },
    { label: "Directories", value: s.dirs || "—", cls: "blue" },
    { label: "Est. LOC", value: s.loc ? s.loc.toLocaleString() : "—", cls: "blue" },
    { label: "TODOs", value: s.todos, cls: "yellow" },
    { label: "FIXMEs", value: s.fixmes, cls: "yellow" },
    { label: "BUGs", value: s.bugs, cls: "red" },
  ]
    .map(
      ({ label, value, cls }) => `
      <div class="stat-card">
        <div class="stat-value ${cls}">${value}</div>
        <div class="stat-label">${label}</div>
      </div>`
    )
    .join("");

  document.getElementById("summary-text").innerHTML = parseMd(summary.summary);

  const breakdown = document.getElementById("breakdown-chart");
  const entries = Object.entries(summary.breakdown || {});
  const max = Math.max(...entries.map(([, v]) => v), 1);
  breakdown.innerHTML = entries
    .map(
      ([label, count]) => `
      <div class="breakdown-row">
        <div class="breakdown-label">${label}</div>
        <div class="breakdown-bar-bg">
          <div class="breakdown-bar" style="width:${Math.round((count / max) * 100)}%"></div>
        </div>
        <div class="breakdown-count">${count}</div>
      </div>`
    )
    .join("") || `<div class="muted" style="font-size:13px">No breakdown data</div>`;
}

// ── File Tree ──

let treeData = null;

async function loadTree(id) {
  if (treeData && treeData._projectId === id) return; // cached

  document.getElementById("tree-container").innerHTML = loading();

  const { source, tree } = await apiFetch(`${API}/api/projects/${id}/tree`);
  treeData = { ...tree, _projectId: id };

  document.getElementById("tree-source-badge").textContent = `source: ${source}`;
  renderTree(tree);
}

function renderTree(tree) {
  const container = document.getElementById("tree-container");
  const importantOnly = document.getElementById("important-only").checked;
  const search = document.getElementById("tree-search").value.toLowerCase();

  container.innerHTML = "";
  container.appendChild(buildTreeNode(tree, importantOnly, search, 0));
}

function buildTreeNode(node, importantOnly, search, depth) {
  const el = document.createElement("div");
  el.className = "tree-node";

  const isDir = node.type === "dir";
  const nameMatch = !search || node.name.toLowerCase().includes(search);
  const hasMatchingChildren = search && isDir && treeHasMatch(node, search);

  if (importantOnly && !isDir && !node.important) return document.createDocumentFragment();
  if (search && !nameMatch && !hasMatchingChildren) return document.createDocumentFragment();

  const row = document.createElement("div");
  row.className = `tree-row${nameMatch && search ? " highlighted" : ""}`;
  row.style.paddingLeft = `${depth * 14}px`;

  const toggle = document.createElement("span");
  toggle.className = isDir ? "tree-toggle open" : "tree-toggle";
  toggle.textContent = isDir ? "▶" : "";

  const icon = document.createElement("span");
  icon.className = "tree-icon";
  icon.textContent = isDir ? "📁" : fileIcon(node.name);

  const name = document.createElement("span");
  name.className = `tree-name${isDir ? " dir" : ""}${node.important ? " important" : ""}`;
  name.textContent = node.name;

  row.appendChild(toggle);
  row.appendChild(icon);
  row.appendChild(name);

  if (node.important) {
    const badge = document.createElement("span");
    badge.className = "tree-badge";
    badge.textContent = "key";
    row.appendChild(badge);
  }

  if (node.size) {
    const size = document.createElement("span");
    size.className = "tree-size";
    size.textContent = formatBytes(node.size);
    row.appendChild(size);
  }

  el.appendChild(row);

  if (isDir && node.children) {
    const children = document.createElement("div");
    children.className = "tree-children";

    for (const child of node.children) {
      children.appendChild(buildTreeNode(child, importantOnly, search, depth + 1));
    }

    row.addEventListener("click", () => {
      const open = !children.classList.contains("hidden");
      children.classList.toggle("hidden", open);
      toggle.classList.toggle("open", !open);
    });

    el.appendChild(children);
  }

  return el;
}

function treeHasMatch(node, search) {
  if (node.name.toLowerCase().includes(search)) return true;
  if (node.children) return node.children.some((c) => treeHasMatch(c, search));
  return false;
}

function fileIcon(name) {
  const ext = name.split(".").pop().toLowerCase();
  const map = {
    js: "🟨", ts: "🔷", tsx: "⚛️", jsx: "⚛️",
    py: "🐍", go: "🔵", rs: "🦀", java: "☕",
    md: "📄", json: "🗂️", yaml: "🗂️", yml: "🗂️",
    sql: "🗄️", css: "🎨", html: "🌐",
    sh: "📜", env: "🔒", dockerfile: "🐳", toml: "⚙️",
    ipynb: "📓", txt: "📝", gitignore: "🚫",
  };
  if (name.toLowerCase() === "dockerfile") return "🐳";
  if (name.toLowerCase() === ".gitignore") return "🚫";
  return map[ext] || "📄";
}

function loading() {
  return Array(5)
    .fill(0)
    .map(
      (_, i) =>
        `<div class="skeleton skeleton-line" style="width:${60 + (i % 3) * 15}%;margin-bottom:10px;height:16px"></div>`
    )
    .join("");
}

// ── TODOs ──

async function loadTodos(id) {
  document.getElementById("todos-list").innerHTML = loading();

  const { source, todos } = await apiFetch(`${API}/api/projects/${id}/todos`);
  allTodos = todos;
  renderTodos();
}

function renderTodos() {
  const list = document.getElementById("todos-list");
  const filtered = currentTodoFilter === "ALL"
    ? allTodos
    : allTodos.filter((t) => t.type === currentTodoFilter);

  document.getElementById("todo-count").textContent = `${filtered.length} item${filtered.length !== 1 ? "s" : ""}`;

  if (!filtered.length) {
    list.innerHTML = `<div class="empty-state"><div class="empty-state-icon">✅</div><div class="empty-state-text">No ${currentTodoFilter === "ALL" ? "" : currentTodoFilter + " "}items found</div></div>`;
    return;
  }

  list.innerHTML = filtered
    .map(
      (t) => `
    <div class="todo-item ${t.severity || "normal"}">
      <span class="todo-type-badge ${t.type}">${t.type}</span>
      <div class="todo-body">
        <div class="todo-text">${escHtml(t.text)}</div>
        <div class="todo-location">
          <span class="file">${escHtml(t.file)}</span>
          <span style="color:var(--text3)"> · line </span>
          <span class="line-no">${t.line}</span>
        </div>
      </div>
    </div>`
    )
    .join("");
}

function escHtml(s) {
  return String(s)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;");
}

// ── Git ──

async function loadGit(id) {
  document.getElementById("git-overview").innerHTML = loading();

  const { source, git } = await apiFetch(`${API}/api/projects/${id}/git`);

  if (!git) {
    document.getElementById("git-overview").innerHTML =
      `<div class="empty-state"><div class="empty-state-icon">🔍</div><div class="empty-state-text">No git data available</div></div>`;
    return;
  }

  const aheadColor = git.ahead > 0 ? "ahead" : "";
  const behindColor = git.behind > 0 ? "behind" : "";

  document.getElementById("git-overview").innerHTML = `
    <div class="git-card">
      <div class="git-card-label">Branch</div>
      <div class="git-card-value branch">⎇ ${git.branch}</div>
    </div>
    <div class="git-card">
      <div class="git-card-label">Ahead</div>
      <div class="git-card-value ${aheadColor}">↑ ${git.ahead}</div>
    </div>
    <div class="git-card">
      <div class="git-card-label">Behind</div>
      <div class="git-card-value ${behindColor}">↓ ${git.behind}</div>
    </div>
    <div class="git-card">
      <div class="git-card-label">Last Commit</div>
      <div class="git-card-value" style="font-size:13px">${git.lastCommit.hash}</div>
    </div>
  `;

  const statusList = document.getElementById("git-status-list");
  if (!git.status.length) {
    statusList.innerHTML = `<div class="empty-state"><div class="empty-state-icon">✅</div><div class="empty-state-text">Working tree clean</div></div>`;
  } else {
    statusList.innerHTML = git.status
      .map((s) => {
        const stateKey = s.state === "?" ? "?" : s.state;
        return `<div class="git-status-item">
          <span class="git-state ${stateKey}">${s.state === "?" ? "?" : s.state}</span>
          <span class="mono" style="font-size:12.5px;color:var(--text2)">${escHtml(s.file)}</span>
        </div>`;
      })
      .join("");
  }

  const commitsList = document.getElementById("git-commits-list");
  commitsList.innerHTML = (git.recentCommits || [])
    .map(
      (c) => `
    <div class="git-commit">
      <div class="git-commit-hash">${c.hash}</div>
      <div class="git-commit-msg">${escHtml(c.message)}</div>
      <div class="git-commit-meta">${escHtml(c.author)} · ${c.date}</div>
    </div>`
    )
    .join("");
}

// ── Mind Map ──

async function loadMindmap(id) {
  const container = document.getElementById("mindmap-container");
  const sourceEl = document.getElementById("mindmap-source");
  container.innerHTML = `<div class="muted" style="font-size:13px">Rendering…</div>`;

  const { source, mindmap } = await apiFetch(`${API}/api/projects/${id}/mindmap`);
  document.getElementById("mindmap-source-badge").textContent = `source: ${source}`;
  sourceEl.textContent = mindmap;

  container.innerHTML = "";

  try {
    const { svg } = await mermaid.render(`mm-${id}-${Date.now()}`, mindmap);
    container.innerHTML = svg;
    // Make SVG responsive
    const svgEl = container.querySelector("svg");
    if (svgEl) {
      svgEl.removeAttribute("width");
      svgEl.removeAttribute("height");
      svgEl.style.maxWidth = "100%";
    }
  } catch (err) {
    container.innerHTML = `<div class="empty-state">
      <div class="empty-state-icon">⚠️</div>
      <div class="empty-state-text">Mermaid render error — see source below</div>
    </div>`;
    console.error("Mermaid error:", err);
  }
}

// ── Register project ──

async function registerProject(data) {
  const res = await fetch(`${API}/api/projects`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
  const body = await res.json();
  if (!res.ok) throw new Error(body.error || "Unknown error");
  return body;
}

async function removeProject(id) {
  const res = await fetch(`${API}/api/projects/${id}`, { method: "DELETE" });
  if (!res.ok) throw new Error("Delete failed");
}

// ── Event wiring ──

document.addEventListener("DOMContentLoaded", async () => {
  await loadProjectList();

  // Tab clicks
  document.querySelectorAll(".tab").forEach((tab) => {
    tab.addEventListener("click", () => switchTab(tab.dataset.tab));
  });

  // Open register modal
  ["btn-add-project", "btn-welcome-add"].forEach((id) => {
    document.getElementById(id)?.addEventListener("click", () => openModal("modal-overlay"));
  });

  document.getElementById("modal-close").addEventListener("click", () => closeModal("modal-overlay"));
  document.getElementById("modal-cancel").addEventListener("click", () => closeModal("modal-overlay"));

  // Register form submit
  document.getElementById("register-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const fd = new FormData(e.target);
    const data = {
      name: fd.get("name").trim(),
      path: fd.get("path").trim(),
      language: fd.get("language").trim() || "Unknown",
      description: fd.get("description").trim(),
      tags: fd.get("tags").split(",").map((t) => t.trim()).filter(Boolean),
    };
    try {
      const project = await registerProject(data);
      closeModal("modal-overlay");
      e.target.reset();
      showToast(`✓ "${project.name}" registered`, "success");
      await loadProjectList();
      selectProject(project.id);
    } catch (err) {
      showToast(`✗ ${err.message}`, "error");
    }
  });

  // Remove project
  document.getElementById("btn-remove-project").addEventListener("click", async () => {
    if (!currentProjectId) return;
    const name = document.getElementById("proj-name").textContent;
    const ok = await confirm("Remove project", `Remove "${name}" from the registry? This does not delete any files.`);
    if (!ok) return;
    try {
      await removeProject(currentProjectId);
      showToast(`Removed "${name}"`, "");
      currentProjectId = null;
      document.getElementById("project-view").classList.add("hidden");
      document.getElementById("welcome-screen").classList.remove("hidden");
      await loadProjectList();
    } catch (err) {
      showToast(`✗ ${err.message}`, "error");
    }
  });

  // Tree search + filter
  document.getElementById("tree-search").addEventListener("input", () => {
    if (treeData) renderTree(treeData);
  });

  document.getElementById("important-only").addEventListener("change", () => {
    if (treeData) renderTree(treeData);
  });

  // TODO filters
  document.querySelectorAll(".filter-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".filter-btn").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      currentTodoFilter = btn.dataset.filter;
      renderTodos();
    });
  });

  // Copy mindmap source
  document.getElementById("btn-copy-mindmap").addEventListener("click", () => {
    const src = document.getElementById("mindmap-source").textContent;
    navigator.clipboard.writeText(src).then(() => showToast("Mermaid source copied!", "success"));
  });

  // Close modal on overlay click
  document.getElementById("modal-overlay").addEventListener("click", (e) => {
    if (e.target === document.getElementById("modal-overlay")) closeModal("modal-overlay");
  });
});
