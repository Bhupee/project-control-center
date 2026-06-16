/* Project Control Center — Phase 2 frontend
   Enhanced file tree (important/protected flags, modified date)
   + Secure read-only file viewer with line numbers and Markdown preview.
*/
"use strict";

const API = "";

// ── State ─────────────────────────────────────────────────────────────────────
let projects    = [];
let activeId    = null;
let treeData    = null;
let treeLoaded  = false;
let activeFile  = null;   // relative path of currently viewed file

// ── DOM refs ──────────────────────────────────────────────────────────────────
const $ = (id) => document.getElementById(id);

const el = {
  projectList:     $("project-list"),
  projectCount:    $("project-count"),
  versionBadge:    $("version-badge"),
  welcomeScreen:   $("welcome-screen"),
  projectView:     $("project-view"),
  // header
  projName:        $("proj-name"),
  projSampleBadge: $("proj-sample-badge"),
  projPath:        $("proj-path"),
  projLanguage:    $("proj-language"),
  projRegistered:  $("proj-registered"),
  projTags:        $("proj-tags"),
  projDescription: $("proj-description"),
  statsGrid:       $("stats-grid"),
  detailTable:     $("detail-table"),
  // tree
  treeSearch:      $("tree-search"),
  importantOnly:   $("important-only"),
  treeLoading:     $("tree-loading"),
  treeEmpty:       $("tree-empty"),
  treeContainer:   $("tree-container"),
  treeSourceBadge: $("tree-source-badge"),
  treeStatsBadge:  $("tree-stats-badge"),
  // viewer
  viewerIdle:      $("viewer-idle"),
  viewerContent:   $("viewer-content"),
  viewerFilepath:  $("viewer-filepath"),
  viewerFilemeta:  $("viewer-filemeta"),
  // viewer states
  stateLoading:    $("viewer-state-loading"),
  stateProtected:  $("viewer-state-protected"),
  stateBinary:     $("viewer-state-binary"),
  stateToolarge:   $("viewer-state-toolarge"),
  stateError:      $("viewer-state-error"),
  toolargeMsgEl:   $("viewer-toolarge-msg"),
  errorMsgEl:      $("viewer-error-msg"),
  // viewer code
  codeWrap:        $("viewer-code-wrap"),
  codeBody:        $("viewer-code-body"),
  // viewer markdown
  markdownWrap:    $("viewer-markdown-wrap"),
  markdownBody:    $("viewer-markdown-body"),
  markdownSrc:     $("viewer-markdown-src"),
  markdownSrcBody: $("viewer-markdown-src-body"),
  // tabs
  tabs:            document.querySelectorAll(".tab"),
  panels:          document.querySelectorAll(".tab-panel"),
  // modals
  modalOverlay:    $("modal-overlay"),
  confirmOverlay:  $("confirm-overlay"),
  confirmTitle:    $("confirm-title"),
  confirmMessage:  $("confirm-message"),
  confirmOk:       $("confirm-ok"),
  registerForm:    $("register-form"),
  formError:       $("form-error"),
  toast:           $("toast"),
};

// ── Toast ─────────────────────────────────────────────────────────────────────
let _toastTimer = null;
function showToast(msg, type = "info", ms = 3500) {
  el.toast.textContent = msg;
  el.toast.className = `toast ${type}`;
  clearTimeout(_toastTimer);
  _toastTimer = setTimeout(() => el.toast.classList.add("hidden"), ms);
}

// ── API helpers ───────────────────────────────────────────────────────────────
async function apiFetch(path, opts = {}) {
  const res = await fetch(API + path, {
    headers: { "Content-Type": "application/json", Accept: "application/json" },
    ...opts,
  });
  if (!res.ok) {
    let detail = `HTTP ${res.status}`;
    try { detail = (await res.json()).detail || detail; } catch (_) {}
    throw new Error(detail);
  }
  if (res.status === 204) return null;
  return res.json();
}

// ── Sidebar project list ──────────────────────────────────────────────────────
async function loadProjects() {
  try {
    projects = await apiFetch("/api/projects");
    renderProjectList();
    el.projectCount.textContent = `${projects.length} project${projects.length !== 1 ? "s" : ""}`;
  } catch (e) {
    el.projectCount.textContent = "Failed to load";
    showToast("Failed to load projects: " + e.message, "error");
  }
}

function renderProjectList() {
  el.projectList.innerHTML = "";
  projects.forEach((p) => {
    const li = document.createElement("li");
    li.dataset.id = p.id;
    li.innerHTML = `<span class="project-list-dot"></span>
      <span class="project-list-name">${esc(p.name)}</span>`;
    if (p.id === activeId) li.classList.add("active");
    li.addEventListener("click", () => selectProject(p.id));
    el.projectList.appendChild(li);
  });
}

// ── Project detail ────────────────────────────────────────────────────────────
async function selectProject(id) {
  activeId  = id;
  treeData  = null;
  treeLoaded = false;
  activeFile = null;

  document.querySelectorAll(".project-list li").forEach((li) =>
    li.classList.toggle("active", li.dataset.id === id)
  );

  const p = projects.find((x) => x.id === id);
  if (!p) return;

  el.welcomeScreen.classList.add("hidden");
  el.projectView.classList.remove("hidden");

  el.projName.textContent        = p.name;
  el.projPath.textContent        = p.path;
  el.projLanguage.textContent    = p.language;
  el.projRegistered.textContent  = p.registered;
  el.projDescription.textContent = p.description || "No description provided.";
  el.projSampleBadge.classList.toggle("hidden", !p.is_sample);
  el.projTags.innerHTML = p.tags.map((t) => `<span class="tag">${esc(t)}</span>`).join("");

  el.statsGrid.innerHTML = `
    <div class="stat-card"><div class="stat-label">Language</div><div class="stat-value" style="font-size:16px">${esc(p.language)}</div></div>
    <div class="stat-card"><div class="stat-label">Tags</div><div class="stat-value">${p.tags.length}</div></div>
    <div class="stat-card"><div class="stat-label">Registered</div><div class="stat-value" style="font-size:16px">${p.registered}</div></div>
    <div class="stat-card"><div class="stat-label">Type</div><div class="stat-value" style="font-size:16px">${p.is_sample ? "Demo" : "Real"}</div></div>
  `;

  el.detailTable.innerHTML = `
    <tr><td>Name</td><td>${esc(p.name)}</td></tr>
    <tr><td>ID</td><td><code>${esc(p.id)}</code></td></tr>
    <tr><td>Path</td><td><code>${esc(p.path)}</code></td></tr>
    <tr><td>Language</td><td>${esc(p.language)}</td></tr>
    <tr><td>Description</td><td>${esc(p.description) || "<em class='muted'>—</em>"}</td></tr>
    <tr><td>Tags</td><td>${p.tags.map((t) => `<span class="tag">${esc(t)}</span>`).join(" ") || "<em class='muted'>—</em>"}</td></tr>
    <tr><td>Registered</td><td>${p.registered}</td></tr>
    <tr><td>Sample data</td><td>${p.is_sample ? "Yes" : "No"}</td></tr>
  `;

  switchTab("info");
}

// ── Tabs ──────────────────────────────────────────────────────────────────────
function switchTab(name) {
  el.tabs.forEach((t) => {
    const on = t.dataset.tab === name;
    t.classList.toggle("active", on);
    t.setAttribute("aria-selected", on ? "true" : "false");
  });
  el.panels.forEach((p) => p.classList.toggle("hidden", p.id !== `tab-${name}`));
  // Make the active panel visible in its flex context
  const active = $(`tab-${name}`);
  if (active) {
    active.classList.remove("hidden");
    active.classList.add("active");
  }
  el.panels.forEach((p) => { if (p.id !== `tab-${name}`) p.classList.remove("active"); });

  if (name === "tree" && !treeLoaded) loadTree();
}

el.tabs.forEach((tab) => {
  tab.addEventListener("click", () => {
    if (tab.classList.contains("tab-future")) return;
    switchTab(tab.dataset.tab);
  });
});

// ── File tree: load ───────────────────────────────────────────────────────────
async function loadTree() {
  if (!activeId) return;
  treeLoaded = true;

  el.treeLoading.classList.remove("hidden");
  el.treeEmpty.classList.add("hidden");
  el.treeContainer.innerHTML = "";
  el.treeSourceBadge.textContent = "";
  el.treeStatsBadge.textContent  = "";

  // Reset viewer to idle
  showViewerIdle();

  try {
    const data = await apiFetch(`/api/projects/${activeId}/tree`);
    treeData = data;
    el.treeLoading.classList.add("hidden");

    el.treeSourceBadge.textContent  = data.source;
    el.treeSourceBadge.className    = `source-badge ${data.source}`;

    if (data.stats) {
      const { total_files, total_dirs, total_size_bytes } = data.stats;
      el.treeStatsBadge.textContent =
        `${total_files} files · ${total_dirs} dirs · ${formatBytes(total_size_bytes)}`;
    }

    const hasChildren = data.tree?.children?.length > 0;
    if (!data.tree || (data.tree.type === "dir" && !hasChildren)) {
      el.treeEmpty.classList.remove("hidden");
      return;
    }

    const frag = document.createDocumentFragment();
    frag.appendChild(buildTreeNode(data.tree, 0, ""));
    el.treeContainer.appendChild(frag);

    // Auto-expand root
    const rootChildren = el.treeContainer.querySelector(".tree-children");
    const rootChevron  = el.treeContainer.querySelector(".tree-chevron");
    if (rootChildren) rootChildren.classList.add("open");
    if (rootChevron)  rootChevron.classList.add("open");

  } catch (e) {
    el.treeLoading.classList.add("hidden");
    el.treeEmpty.classList.remove("hidden");
    el.treeEmpty.textContent = "Failed to load tree: " + e.message;
    showToast("Tree load failed: " + e.message, "error");
  }
}

// ── File tree: build DOM ──────────────────────────────────────────────────────
function buildTreeNode(node, depth, pathSoFar) {
  // Compute relative path from the project root.
  // Root itself (depth 0) is the project root dir — its name is NOT
  // part of the relative paths we pass to the file viewer.
  const myRelPath = depth === 0
    ? ""
    : (pathSoFar ? `${pathSoFar}/${node.name}` : node.name);

  const wrapper = document.createElement("div");
  wrapper.className = "tree-node";

  const row = document.createElement("div");
  row.className = `tree-row ${node.type}`;
  row.style.paddingLeft = `${depth * 18 + 4}px`;

  const isDir       = node.type === "dir";
  const isProtected = node.protected === true;
  const isImportant = node.important === true;

  // Store data for filtering
  if (!isDir) {
    row.dataset.important = isImportant ? "1" : "0";
    row.dataset.protected = isProtected ? "1" : "0";
    row.dataset.path      = myRelPath;
  }
  row.dataset.name = node.name.toLowerCase();

  // ── Chevron ──
  const chevronEl = document.createElement("span");
  if (isDir) {
    chevronEl.innerHTML = `<svg class="tree-chevron" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">
      <polyline points="6,4 10,8 6,12"/>
    </svg>`;
  } else {
    chevronEl.innerHTML = `<span class="tree-chevron-placeholder"></span>`;
  }

  // ── Icon ──
  const iconEl = document.createElement("span");
  if (isDir) {
    iconEl.innerHTML = `<svg class="tree-icon dir-icon" viewBox="0 0 16 16" fill="currentColor">
      <path d="M1 3.5A1.5 1.5 0 0 1 2.5 2h2.764c.958 0 1.76.56 2.311 1.184C7.985 3.648 8.48 4 9 4h4.5A1.5 1.5 0 0 1 15 5.5v7a1.5 1.5 0 0 1-1.5 1.5h-11A1.5 1.5 0 0 1 1 12.5z"/>
    </svg>`;
  } else if (isProtected) {
    iconEl.innerHTML = `<svg class="tree-icon protected-icon" viewBox="0 0 16 16" fill="currentColor">
      <path d="M8 1a2 2 0 0 1 2 2v4H6V3a2 2 0 0 1 2-2m3 6V3a3 3 0 0 0-6 0v4a2 2 0 0 0-2 2v5a2 2 0 0 0 2 2h6a2 2 0 0 0 2-2V9a2 2 0 0 0-2-2"/>
    </svg>`;
  } else {
    iconEl.innerHTML = `<svg class="tree-icon file-icon" viewBox="0 0 16 16" fill="currentColor">
      <path d="M4 0a2 2 0 0 0-2 2v12a2 2 0 0 0 2 2h8a2 2 0 0 0 2-2V4.5L9.5 0zm5 1v3.5H13L9 1z"/>
    </svg>`;
  }

  // ── Name ──
  const nameEl = document.createElement("span");
  nameEl.className = `tree-name ${isDir ? "dir-name" : ""} ${isProtected ? "protected-name" : ""}`;
  nameEl.textContent = node.name;

  row.appendChild(chevronEl);
  row.appendChild(iconEl);
  row.appendChild(nameEl);

  // ── Important star ──
  if (isImportant && !isDir) {
    const star = document.createElement("span");
    star.className = "tree-important-star";
    star.title = "Important file";
    star.textContent = "★";
    row.appendChild(star);
  }

  // ── Size (files only) ──
  if (!isDir && node.size != null) {
    const sizeEl = document.createElement("span");
    sizeEl.className = "tree-size";
    sizeEl.textContent = formatBytes(node.size);
    row.appendChild(sizeEl);
  }

  // ── Modified date (files only) ──
  if (!isDir && node.modified != null) {
    const dateEl = document.createElement("span");
    dateEl.className = "tree-date";
    dateEl.textContent = formatDate(node.modified);
    dateEl.title = new Date(node.modified * 1000).toLocaleString();
    row.appendChild(dateEl);
  }

  wrapper.appendChild(row);

  // ── Directory: children ──
  if (isDir && node.children?.length) {
    const childrenEl = document.createElement("div");
    childrenEl.className = "tree-children";
    const childPath = depth === 0 ? "" : myRelPath;
    node.children.forEach((child) =>
      childrenEl.appendChild(buildTreeNode(child, depth + 1, childPath))
    );
    wrapper.appendChild(childrenEl);

    row.addEventListener("click", () => {
      const open = childrenEl.classList.toggle("open");
      chevronEl.querySelector(".tree-chevron")?.classList.toggle("open", open);
    });
  }

  // ── File: click to view ──
  if (!isDir && depth > 0) {
    row.addEventListener("click", (e) => {
      e.stopPropagation();
      highlightActiveFile(row);
      openFileViewer(myRelPath);
    });
  }

  return wrapper;
}

// ── File tree: highlight active file ─────────────────────────────────────────
function highlightActiveFile(rowEl) {
  document.querySelectorAll(".tree-row.active-file").forEach((r) =>
    r.classList.remove("active-file")
  );
  rowEl.classList.add("active-file");
}

// ── File tree: filtering ──────────────────────────────────────────────────────
function applyTreeFilters() {
  const q            = el.treeSearch.value.trim().toLowerCase();
  const importantOnly = el.importantOnly.checked;

  // Reset highlight and visibility
  el.treeContainer.querySelectorAll(".tree-name").forEach((n) => {
    n.innerHTML = esc(n.textContent);
  });

  if (!q && !importantOnly) {
    el.treeContainer.querySelectorAll(".tree-node").forEach((n) => (n.style.display = ""));
    return;
  }

  // Evaluate each file row
  el.treeContainer.querySelectorAll(".tree-row.file").forEach((row) => {
    const name       = row.dataset.name || "";
    const important  = row.dataset.important === "1";
    const wrapper    = row.parentElement;

    const matchSearch    = !q || name.includes(q);
    const matchImportant = !importantOnly || important;
    const visible        = matchSearch && matchImportant;

    wrapper.style.display = visible ? "" : "none";

    // Highlight the matched substring
    if (visible && q) {
      const nameEl = row.querySelector(".tree-name");
      if (nameEl) {
        const original = nameEl.textContent;
        const idx      = original.toLowerCase().indexOf(q);
        if (idx >= 0) {
          nameEl.innerHTML =
            esc(original.slice(0, idx)) +
            `<mark class="tree-highlight">${esc(original.slice(idx, idx + q.length))}</mark>` +
            esc(original.slice(idx + q.length));
        }
      }
    }
  });

  // Show/hide dirs based on whether they have visible descendants
  hideEmptyDirs(el.treeContainer);
}

function hideEmptyDirs(container) {
  // Process deepest nodes first (bottom-up)
  const dirNodes = [...container.querySelectorAll(".tree-node")].filter((n) =>
    n.querySelector(":scope > .tree-row.dir")
  );

  // Reverse to handle deepest first
  dirNodes.reverse().forEach((dirNode) => {
    const childrenEl = dirNode.querySelector(":scope > .tree-children");
    if (!childrenEl) return;
    const hasVisible = [...childrenEl.children].some((c) => c.style.display !== "none");
    dirNode.style.display = hasVisible ? "" : "none";
  });
}

el.treeSearch.addEventListener("input", applyTreeFilters);
el.importantOnly.addEventListener("change", applyTreeFilters);

// ── File viewer ───────────────────────────────────────────────────────────────
function showViewerIdle() {
  el.viewerIdle.classList.remove("hidden");
  el.viewerContent.classList.add("hidden");
}

function showViewerContent() {
  el.viewerIdle.classList.add("hidden");
  el.viewerContent.classList.remove("hidden");
}

function hideAllViewerStates() {
  [
    el.stateLoading, el.stateProtected, el.stateBinary,
    el.stateToolarge, el.stateError, el.codeWrap, el.markdownWrap,
  ].forEach((el_) => el_.classList.add("hidden"));
}

async function openFileViewer(relPath) {
  if (!activeId || !relPath) return;
  activeFile = relPath;

  showViewerContent();
  hideAllViewerStates();
  el.stateLoading.classList.remove("hidden");

  el.viewerFilepath.textContent = relPath;
  el.viewerFilemeta.innerHTML   = "";

  try {
    const data = await apiFetch(
      `/api/projects/${activeId}/file?path=${encodeURIComponent(relPath)}`
    );
    hideAllViewerStates();
    renderFileContent(data);
  } catch (e) {
    hideAllViewerStates();
    el.errorMsgEl.textContent = e.message;
    el.stateError.classList.remove("hidden");
  }
}

function renderFileContent(data) {
  // Meta bar
  const metaParts = [];
  if (data.size != null)     metaParts.push(`<span>${formatBytes(data.size)}</span>`);
  if (data.line_count != null && data.preview_type === "text")
    metaParts.push(`<span>${data.line_count.toLocaleString()} lines</span>`);
  if (data.line_count != null && data.preview_type === "markdown")
    metaParts.push(`<span>Markdown</span>`);
  if (data.modified != null) metaParts.push(`<span>${new Date(data.modified * 1000).toLocaleString()}</span>`);
  if (data.is_important)     metaParts.push(`<span style="color:var(--important-color)">★ important</span>`);
  el.viewerFilemeta.innerHTML = metaParts.join("");

  switch (data.preview_type) {
    case "protected":
      el.stateProtected.classList.remove("hidden");
      break;

    case "binary":
      el.stateBinary.classList.remove("hidden");
      break;

    case "too_large":
      el.toolargeMsgEl.textContent = data.error || "File too large for preview.";
      el.stateToolarge.classList.remove("hidden");
      break;

    case "text":
      renderCode(data.content || "");
      el.codeWrap.classList.remove("hidden");
      break;

    case "markdown":
      renderMarkdown(data.content || "", data.name);
      el.markdownWrap.classList.remove("hidden");
      break;

    default:
      el.errorMsgEl.textContent = data.error || "Unknown preview type.";
      el.stateError.classList.remove("hidden");
  }
}

// ── Code renderer (with line numbers) ────────────────────────────────────────
function renderCode(text) {
  const lines = text.split("\n");
  // Remove trailing empty line that results from a final \n
  if (lines.length > 0 && lines[lines.length - 1] === "") lines.pop();

  const frag = document.createDocumentFragment();
  lines.forEach((line, i) => {
    const row  = document.createElement("div");
    row.className = "code-line";

    const ln   = document.createElement("span");
    ln.className = "line-num";
    ln.textContent = String(i + 1);

    const lc   = document.createElement("span");
    lc.className = "line-text";
    lc.textContent = line;

    row.appendChild(ln);
    row.appendChild(lc);
    frag.appendChild(row);
  });

  el.codeBody.innerHTML = "";
  el.codeBody.appendChild(frag);
}

// ── Markdown renderer ─────────────────────────────────────────────────────────
function renderMarkdown(text, filename) {
  // Preview tab
  let html = "";
  if (typeof marked !== "undefined") {
    const rawHtml = marked.parse(text);
    html = typeof DOMPurify !== "undefined" ? DOMPurify.sanitize(rawHtml) : rawHtml;
  } else {
    html = `<pre>${esc(text)}</pre>`;
  }
  el.markdownBody.innerHTML = html;

  // Source tab (via code renderer)
  renderCode(text);
  // Copy the code body to the markdown source container
  el.markdownSrcBody.innerHTML = el.codeBody.innerHTML;
  el.codeBody.innerHTML = "";  // clear (code wrap is hidden anyway)

  // Set up preview/source tab switching
  document.querySelectorAll(".viewer-md-tab").forEach((btn) => {
    btn.onclick = () => {
      document.querySelectorAll(".viewer-md-tab").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      if (btn.dataset.mdtab === "preview") {
        el.markdownBody.classList.remove("hidden");
        el.markdownSrc.classList.add("hidden");
      } else {
        el.markdownBody.classList.add("hidden");
        el.markdownSrc.classList.remove("hidden");
      }
    };
  });

  // Default: show preview
  el.markdownBody.classList.remove("hidden");
  el.markdownSrc.classList.add("hidden");
  document.querySelectorAll(".viewer-md-tab").forEach((b) =>
    b.classList.toggle("active", b.dataset.mdtab === "preview")
  );
}

// ── Sidebar: register ─────────────────────────────────────────────────────────
function openRegisterModal() {
  el.registerForm.reset();
  el.formError.classList.add("hidden");
  el.modalOverlay.classList.remove("hidden");
  el.registerForm.querySelector("input[name=name]").focus();
}
function closeRegisterModal() { el.modalOverlay.classList.add("hidden"); }

$("btn-add-project").addEventListener("click", openRegisterModal);
$("btn-welcome-add").addEventListener("click", openRegisterModal);
$("modal-close").addEventListener("click", closeRegisterModal);
$("modal-cancel").addEventListener("click", closeRegisterModal);
el.modalOverlay.addEventListener("click", (e) => { if (e.target === el.modalOverlay) closeRegisterModal(); });

el.registerForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  const fd  = new FormData(el.registerForm);
  const body = {
    name:        fd.get("name").trim(),
    path:        fd.get("path").trim(),
    language:    fd.get("language").trim() || "Unknown",
    description: fd.get("description").trim(),
    tags:        fd.get("tags").trim(),
  };

  el.formError.classList.add("hidden");
  const btn = $("modal-submit");
  btn.disabled = true;
  btn.textContent = "Registering…";

  try {
    const project = await apiFetch("/api/projects", { method: "POST", body: JSON.stringify(body) });
    closeRegisterModal();
    projects.push(project);
    renderProjectList();
    el.projectCount.textContent = `${projects.length} project${projects.length !== 1 ? "s" : ""}`;
    await selectProject(project.id);
    showToast(`"${project.name}" registered.`, "success");
  } catch (e) {
    el.formError.textContent = e.message;
    el.formError.classList.remove("hidden");
  } finally {
    btn.disabled = false;
    btn.textContent = "Register";
  }
});

// ── Remove project ────────────────────────────────────────────────────────────
$("btn-remove-project").addEventListener("click", () => {
  const p = projects.find((x) => x.id === activeId);
  if (!p) return;
  el.confirmTitle.textContent   = "Remove project?";
  el.confirmMessage.textContent = `Remove "${p.name}" from the registry? Files on disk are not touched.`;
  el.confirmOverlay.classList.remove("hidden");
});

$("confirm-cancel").addEventListener("click", () => el.confirmOverlay.classList.add("hidden"));

$("confirm-ok").addEventListener("click", async () => {
  el.confirmOverlay.classList.add("hidden");
  const id = activeId;
  try {
    await apiFetch(`/api/projects/${id}`, { method: "DELETE" });
    projects = projects.filter((p) => p.id !== id);
    renderProjectList();
    el.projectCount.textContent = `${projects.length} project${projects.length !== 1 ? "s" : ""}`;
    activeId = null;
    el.projectView.classList.add("hidden");
    el.welcomeScreen.classList.remove("hidden");
    showToast("Project removed.", "success");
  } catch (e) {
    showToast("Failed to remove: " + e.message, "error");
  }
});

// ── Health / version ──────────────────────────────────────────────────────────
async function loadHealth() {
  try {
    const h = await apiFetch("/api/health");
    el.versionBadge.textContent = `v${h.version}`;
  } catch (_) {}
}

// ── Utilities ─────────────────────────────────────────────────────────────────
function esc(str) {
  return String(str ?? "")
    .replace(/&/g, "&amp;").replace(/</g, "&lt;")
    .replace(/>/g, "&gt;").replace(/"/g, "&quot;");
}

function formatBytes(bytes) {
  if (!bytes && bytes !== 0) return "";
  if (bytes === 0) return "0 B";
  const units = ["B", "KB", "MB", "GB"];
  let val = bytes; let i = 0;
  while (val >= 1024 && i < units.length - 1) { val /= 1024; i++; }
  return `${val.toFixed(i === 0 ? 0 : 1)} ${units[i]}`;
}

function formatDate(unixTs) {
  if (!unixTs) return "";
  const d    = new Date(unixTs * 1000);
  const now  = new Date();
  const diff = (now - d) / 1000;
  if (diff < 86400)   return "today";
  if (diff < 172800)  return "yester";
  if (diff < 604800)  {
    const days = Math.floor(diff / 86400);
    return `${days}d ago`;
  }
  const months = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"];
  const sameYear = d.getFullYear() === now.getFullYear();
  return sameYear
    ? `${months[d.getMonth()]} ${d.getDate()}`
    : `${months[d.getMonth()]} ${String(d.getFullYear()).slice(2)}`;
}

// ── Init ──────────────────────────────────────────────────────────────────────
(async () => {
  await loadHealth();
  await loadProjects();
  if (projects.length > 0) await selectProject(projects[0].id);
})();
