/* Project Control Center — Phase 1 frontend
   Read-only dashboard: project registry + file tree scanner.
*/

"use strict";

const API = "";   // same-origin

// ── State ─────────────────────────────────────────────────────────────────────
let projects = [];
let activeId = null;
let treeData  = null;
let treeLoaded = false;

// ── DOM refs ──────────────────────────────────────────────────────────────────
const $ = (id) => document.getElementById(id);

const el = {
  projectList:    $("project-list"),
  projectCount:   $("project-count"),
  versionBadge:   $("version-badge"),
  welcomeScreen:  $("welcome-screen"),
  projectView:    $("project-view"),
  // header
  projName:       $("proj-name"),
  projSampleBadge:$("proj-sample-badge"),
  projPath:       $("proj-path"),
  projLanguage:   $("proj-language"),
  projRegistered: $("proj-registered"),
  projTags:       $("proj-tags"),
  projDescription:$("proj-description"),
  // stats
  statsGrid:      $("stats-grid"),
  detailTable:    $("detail-table"),
  // tree
  treeSearch:     $("tree-search"),
  treeLoading:    $("tree-loading"),
  treeEmpty:      $("tree-empty"),
  treeContainer:  $("tree-container"),
  treeSourceBadge:$("tree-source-badge"),
  treeStatsBadge: $("tree-stats-badge"),
  // tabs
  tabs:           document.querySelectorAll(".tab"),
  panels:         document.querySelectorAll(".tab-panel"),
  // modals
  modalOverlay:   $("modal-overlay"),
  confirmOverlay: $("confirm-overlay"),
  confirmTitle:   $("confirm-title"),
  confirmMessage: $("confirm-message"),
  confirmOk:      $("confirm-ok"),
  registerForm:   $("register-form"),
  formError:      $("form-error"),
  // toast
  toast:          $("toast"),
};

// ── Toast ─────────────────────────────────────────────────────────────────────
let _toastTimer = null;
function showToast(msg, type = "info", ms = 3000) {
  el.toast.textContent = msg;
  el.toast.className = `toast ${type}`;
  clearTimeout(_toastTimer);
  _toastTimer = setTimeout(() => el.toast.classList.add("hidden"), ms);
}

// ── API helpers ───────────────────────────────────────────────────────────────
async function apiFetch(path, opts = {}) {
  const res = await fetch(API + path, {
    headers: { "Content-Type": "application/json", "Accept": "application/json" },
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
    li.innerHTML = `
      <span class="project-list-dot"></span>
      <span class="project-list-name">${esc(p.name)}</span>
    `;
    if (p.id === activeId) li.classList.add("active");
    li.addEventListener("click", () => selectProject(p.id));
    el.projectList.appendChild(li);
  });
}

// ── Project detail ────────────────────────────────────────────────────────────
async function selectProject(id) {
  activeId = id;
  treeData = null;
  treeLoaded = false;

  // Update sidebar selection
  document.querySelectorAll(".project-list li").forEach((li) => {
    li.classList.toggle("active", li.dataset.id === id);
  });

  const project = projects.find((p) => p.id === id);
  if (!project) return;

  // Show project view
  el.welcomeScreen.classList.add("hidden");
  el.projectView.classList.remove("hidden");

  // Header
  el.projName.textContent = project.name;
  el.projPath.textContent = project.path;
  el.projLanguage.textContent = project.language;
  el.projRegistered.textContent = project.registered;
  el.projDescription.textContent = project.description || "No description provided.";

  if (project.is_sample) {
    el.projSampleBadge.classList.remove("hidden");
  } else {
    el.projSampleBadge.classList.add("hidden");
  }

  // Tags
  el.projTags.innerHTML = project.tags.map((t) => `<span class="tag">${esc(t)}</span>`).join("");

  // Stats grid
  el.statsGrid.innerHTML = `
    <div class="stat-card">
      <div class="stat-label">Language</div>
      <div class="stat-value" style="font-size:16px">${esc(project.language)}</div>
    </div>
    <div class="stat-card">
      <div class="stat-label">Tags</div>
      <div class="stat-value" style="font-size:16px">${project.tags.length}</div>
    </div>
    <div class="stat-card">
      <div class="stat-label">Registered</div>
      <div class="stat-value" style="font-size:16px">${project.registered}</div>
    </div>
    <div class="stat-card">
      <div class="stat-label">Type</div>
      <div class="stat-value" style="font-size:16px">${project.is_sample ? "Demo" : "Real"}</div>
    </div>
  `;

  // Detail table
  el.detailTable.innerHTML = `
    <tr><td>Name</td><td>${esc(project.name)}</td></tr>
    <tr><td>ID</td><td><code>${esc(project.id)}</code></td></tr>
    <tr><td>Path</td><td><code>${esc(project.path)}</code></td></tr>
    <tr><td>Language</td><td>${esc(project.language)}</td></tr>
    <tr><td>Description</td><td>${esc(project.description) || "<em class='muted'>—</em>"}</td></tr>
    <tr><td>Tags</td><td>${project.tags.map((t) => `<span class="tag">${esc(t)}</span>`).join(" ") || "<em class='muted'>—</em>"}</td></tr>
    <tr><td>Registered</td><td>${project.registered}</td></tr>
    <tr><td>Sample data</td><td>${project.is_sample ? "Yes" : "No"}</td></tr>
  `;

  // Reset to Overview tab
  switchTab("info");
}

// ── Tabs ──────────────────────────────────────────────────────────────────────
function switchTab(name) {
  el.tabs.forEach((t) => {
    const isActive = t.dataset.tab === name;
    t.classList.toggle("active", isActive);
    t.setAttribute("aria-selected", isActive ? "true" : "false");
  });
  el.panels.forEach((p) => {
    p.classList.toggle("hidden", p.id !== `tab-${name}`);
  });

  if (name === "tree" && !treeLoaded) {
    loadTree();
  }
}

el.tabs.forEach((tab) => {
  tab.addEventListener("click", () => {
    if (tab.classList.contains("tab-future")) return;
    switchTab(tab.dataset.tab);
  });
});

// ── File tree ─────────────────────────────────────────────────────────────────
async function loadTree() {
  if (!activeId) return;
  treeLoaded = true;

  el.treeLoading.classList.remove("hidden");
  el.treeEmpty.classList.add("hidden");
  el.treeContainer.innerHTML = "";
  el.treeSourceBadge.textContent = "";
  el.treeStatsBadge.textContent = "";

  try {
    const data = await apiFetch(`/api/projects/${activeId}/tree`);
    treeData = data;

    el.treeLoading.classList.add("hidden");

    // Source badge
    el.treeSourceBadge.textContent = data.source;
    el.treeSourceBadge.className = `source-badge ${data.source}`;

    // Stats badge
    if (data.stats) {
      const { total_files, total_dirs, total_size_bytes } = data.stats;
      el.treeStatsBadge.textContent =
        `${total_files} files · ${total_dirs} dirs · ${formatBytes(total_size_bytes)}`;
    }

    if (!data.tree || (data.tree.type === "dir" && !data.tree.children?.length)) {
      el.treeEmpty.classList.remove("hidden");
      return;
    }

    const frag = document.createDocumentFragment();
    frag.appendChild(buildTreeNode(data.tree, 0));
    el.treeContainer.appendChild(frag);

    // Expand root automatically
    const rootChildren = el.treeContainer.querySelector(".tree-children");
    if (rootChildren) {
      rootChildren.classList.add("open");
      const rootChevron = el.treeContainer.querySelector(".tree-chevron");
      if (rootChevron) rootChevron.classList.add("open");
    }

  } catch (e) {
    el.treeLoading.classList.add("hidden");
    el.treeEmpty.classList.remove("hidden");
    el.treeEmpty.textContent = "Failed to load tree: " + e.message;
    showToast("Tree load failed: " + e.message, "error");
  }
}

function buildTreeNode(node, depth) {
  const wrapper = document.createElement("div");
  wrapper.className = "tree-node";

  const row = document.createElement("div");
  row.className = `tree-row ${node.type}`;
  row.style.paddingLeft = `${depth * 18 + 6}px`;

  const isDir = node.type === "dir";

  // Chevron (dirs only)
  const chevron = document.createElement("span");
  chevron.innerHTML = isDir
    ? `<svg class="tree-chevron" viewBox="0 0 16 16" fill="currentColor">
         <path d="M6 4l4 4-4 4" stroke="currentColor" stroke-width="1.5" fill="none" stroke-linecap="round" stroke-linejoin="round"/>
       </svg>`
    : `<span style="width:14px;display:inline-block"></span>`;

  // Icon
  const icon = document.createElement("span");
  if (isDir) {
    icon.innerHTML = `<svg class="tree-icon dir-icon" viewBox="0 0 16 16" fill="currentColor">
      <path d="M1 3.5A1.5 1.5 0 0 1 2.5 2h2.764c.958 0 1.76.56 2.311 1.184C7.985 3.648 8.48 4 9 4h4.5A1.5 1.5 0 0 1 15 5.5v7a1.5 1.5 0 0 1-1.5 1.5h-11A1.5 1.5 0 0 1 1 12.5z"/>
    </svg>`;
  } else {
    icon.innerHTML = `<svg class="tree-icon file-icon" viewBox="0 0 16 16" fill="currentColor">
      <path d="M4 0a2 2 0 0 0-2 2v12a2 2 0 0 0 2 2h8a2 2 0 0 0 2-2V4.5L9.5 0zm5 1v3.5H13L9 1z"/>
    </svg>`;
  }

  // Name
  const name = document.createElement("span");
  name.className = `tree-name ${isDir ? "dir-name" : ""}`;
  name.textContent = node.name;

  // Size (files only)
  if (!isDir && node.size != null) {
    const size = document.createElement("span");
    size.className = "tree-size";
    size.textContent = formatBytes(node.size);
    row.appendChild(chevron);
    row.appendChild(icon);
    row.appendChild(name);
    row.appendChild(size);
  } else {
    row.appendChild(chevron);
    row.appendChild(icon);
    row.appendChild(name);
  }

  wrapper.appendChild(row);

  if (isDir && node.children?.length) {
    const childrenEl = document.createElement("div");
    childrenEl.className = "tree-children";

    node.children.forEach((child) => {
      childrenEl.appendChild(buildTreeNode(child, depth + 1));
    });

    wrapper.appendChild(childrenEl);

    row.addEventListener("click", () => {
      const open = childrenEl.classList.toggle("open");
      chevron.querySelector(".tree-chevron")?.classList.toggle("open", open);
    });
  }

  return wrapper;
}

// ── Tree search / filter ──────────────────────────────────────────────────────
el.treeSearch.addEventListener("input", () => {
  const q = el.treeSearch.value.trim().toLowerCase();
  filterTree(el.treeContainer, q);
});

function filterTree(container, q) {
  if (!q) {
    // Reset: show all, collapse to root expansion
    container.querySelectorAll(".tree-node").forEach((n) => n.style.display = "");
    container.querySelectorAll(".tree-children").forEach((c) => {
      if (c.parentElement.parentElement === container) {
        c.classList.add("open"); // keep root open
      } else {
        c.classList.remove("open");
      }
    });
    container.querySelectorAll(".tree-chevron").forEach((ch) => {
      const isRootLevel = ch.closest(".tree-children") === null;
      ch.classList.toggle("open", isRootLevel);
    });
    container.querySelectorAll(".tree-name").forEach((n) => {
      n.innerHTML = esc(n.textContent);
    });
    return;
  }

  // Collect all leaf nodes and show/hide
  container.querySelectorAll(".tree-row").forEach((row) => {
    const nameEl = row.querySelector(".tree-name");
    const nodeName = nameEl?.textContent?.toLowerCase() || "";
    const matches = nodeName.includes(q);
    const nodeWrapper = row.parentElement;

    if (matches) {
      nodeWrapper.style.display = "";
      // Highlight match
      const idx = nodeName.indexOf(q);
      const original = nameEl.textContent;
      nameEl.innerHTML =
        esc(original.slice(0, idx)) +
        `<mark class="tree-highlight">${esc(original.slice(idx, idx + q.length))}</mark>` +
        esc(original.slice(idx + q.length));
      // Ensure parent dirs are visible and expanded
      let parent = nodeWrapper.parentElement;
      while (parent && parent !== container) {
        if (parent.classList.contains("tree-children")) {
          parent.classList.add("open");
          const chev = parent.previousSibling?.querySelector(".tree-chevron");
          chev?.classList.add("open");
        }
        if (parent.classList.contains("tree-node")) {
          parent.style.display = "";
        }
        parent = parent.parentElement;
      }
    } else {
      // Hide only if it's a file node (not dir — dir may still have matching children)
      if (!row.classList.contains("dir")) {
        nodeWrapper.style.display = "none";
      }
    }
  });

  // Hide empty dir nodes
  container.querySelectorAll(".tree-node").forEach((n) => {
    if (n.querySelector(".tree-row.dir")) {
      const children = n.querySelector(".tree-children");
      if (children) {
        const visible = [...children.querySelectorAll(".tree-node")].some(
          (c) => c.style.display !== "none"
        );
        n.style.display = visible ? "" : "none";
      }
    }
  });
}

// ── Register project modal ────────────────────────────────────────────────────
function openRegisterModal() {
  el.registerForm.reset();
  el.formError.classList.add("hidden");
  el.modalOverlay.classList.remove("hidden");
  el.registerForm.querySelector("input[name=name]").focus();
}

function closeRegisterModal() {
  el.modalOverlay.classList.add("hidden");
}

$("btn-add-project").addEventListener("click", openRegisterModal);
$("btn-welcome-add").addEventListener("click", openRegisterModal);
$("modal-close").addEventListener("click", closeRegisterModal);
$("modal-cancel").addEventListener("click", closeRegisterModal);

el.modalOverlay.addEventListener("click", (e) => {
  if (e.target === el.modalOverlay) closeRegisterModal();
});

el.registerForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  const fd = new FormData(el.registerForm);
  const body = {
    name: fd.get("name").trim(),
    path: fd.get("path").trim(),
    language: fd.get("language").trim() || "Unknown",
    description: fd.get("description").trim(),
    tags: fd.get("tags").trim(),
  };

  el.formError.classList.add("hidden");
  const submitBtn = $("modal-submit");
  submitBtn.disabled = true;
  submitBtn.textContent = "Registering…";

  try {
    const project = await apiFetch("/api/projects", {
      method: "POST",
      body: JSON.stringify(body),
    });
    closeRegisterModal();
    projects.push(project);
    renderProjectList();
    el.projectCount.textContent = `${projects.length} project${projects.length !== 1 ? "s" : ""}`;
    await selectProject(project.id);
    showToast(`"${project.name}" registered successfully.`, "success");
  } catch (e) {
    el.formError.textContent = e.message;
    el.formError.classList.remove("hidden");
  } finally {
    submitBtn.disabled = false;
    submitBtn.textContent = "Register";
  }
});

// ── Delete project ────────────────────────────────────────────────────────────
$("btn-remove-project").addEventListener("click", () => {
  const project = projects.find((p) => p.id === activeId);
  if (!project) return;

  el.confirmTitle.textContent = "Remove project?";
  el.confirmMessage.textContent =
    `Remove "${project.name}" from the registry? The actual files will not be touched.`;
  el.confirmOverlay.classList.remove("hidden");
});

$("confirm-cancel").addEventListener("click", () => {
  el.confirmOverlay.classList.add("hidden");
});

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
    showToast("Failed to remove project: " + e.message, "error");
  }
});

// ── Health check / version ────────────────────────────────────────────────────
async function loadHealth() {
  try {
    const h = await apiFetch("/api/health");
    el.versionBadge.textContent = `v${h.version}`;
  } catch (_) {}
}

// ── Utilities ─────────────────────────────────────────────────────────────────
function esc(str) {
  return String(str ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function formatBytes(bytes) {
  if (!bytes) return "0 B";
  const units = ["B", "KB", "MB", "GB"];
  let val = bytes;
  let i = 0;
  while (val >= 1024 && i < units.length - 1) { val /= 1024; i++; }
  return `${val.toFixed(i === 0 ? 0 : 1)} ${units[i]}`;
}

// ── Init ──────────────────────────────────────────────────────────────────────
(async () => {
  await loadHealth();
  await loadProjects();

  // Select first project if available
  if (projects.length > 0) {
    await selectProject(projects[0].id);
  }
})();
