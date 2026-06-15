const express = require("express");
const cors = require("cors");
const path = require("path");
const fs = require("fs");

const {
  SAMPLE_PROJECTS,
  SAMPLE_TREES,
  SAMPLE_TODOS,
  SAMPLE_GIT,
  SAMPLE_SUMMARIES,
  SAMPLE_MINDMAPS,
} = require("./sample-data");

const app = express();
const PORT = process.env.PORT || 3030;

app.use(cors());
app.use(express.json());
app.use(express.static(path.join(__dirname, "public")));

// ── In-memory registry (seeded with samples, survives restarts via optional JSON) ──
const REGISTRY_FILE = path.join(__dirname, "registry.json");

function loadRegistry() {
  if (fs.existsSync(REGISTRY_FILE)) {
    try {
      return JSON.parse(fs.readFileSync(REGISTRY_FILE, "utf8"));
    } catch (_) {}
  }
  return SAMPLE_PROJECTS.map((p) => ({ ...p }));
}

function saveRegistry(reg) {
  fs.writeFileSync(REGISTRY_FILE, JSON.stringify(reg, null, 2));
}

let registry = loadRegistry();

// ── Helper: find a project ──
function getProject(id) {
  return registry.find((p) => p.id === id) || null;
}

// ── Helper: real folder scan (best-effort) ──
function scanTree(dirPath, depth = 0, maxDepth = 4) {
  if (depth > maxDepth) return null;
  const name = path.basename(dirPath);
  try {
    const stat = fs.statSync(dirPath);
    if (!stat.isDirectory()) {
      return { name, type: "file", size: stat.size };
    }
    const IGNORE = new Set(["node_modules", ".git", "__pycache__", ".venv", "venv", "dist", "build", ".next", "coverage"]);
    const children = fs
      .readdirSync(dirPath)
      .filter((e) => !IGNORE.has(e) && !e.startsWith("."))
      .map((entry) => scanTree(path.join(dirPath, entry), depth + 1, maxDepth))
      .filter(Boolean);
    return { name, type: "dir", children };
  } catch (_) {
    return null;
  }
}

function scanTodos(dirPath) {
  const results = [];
  const EXTS = new Set([".js", ".ts", ".jsx", ".tsx", ".py", ".go", ".java", ".rb", ".rs", ".c", ".cpp", ".cs"]);
  const TODO_RE = /\b(TODO|FIXME|BUG|HACK|XXX)\b[:\s]*(.*)/i;
  const IGNORE = new Set(["node_modules", ".git", "__pycache__", ".venv", "venv", "dist", "build", ".next"]);

  function walk(dir, base = "") {
    let entries;
    try { entries = fs.readdirSync(dir); } catch (_) { return; }
    for (const entry of entries) {
      if (IGNORE.has(entry) || entry.startsWith(".")) continue;
      const full = path.join(dir, entry);
      const rel = base ? `${base}/${entry}` : entry;
      let stat;
      try { stat = fs.statSync(full); } catch (_) { continue; }
      if (stat.isDirectory()) { walk(full, rel); continue; }
      if (!EXTS.has(path.extname(entry).toLowerCase())) continue;
      try {
        const lines = fs.readFileSync(full, "utf8").split("\n");
        lines.forEach((line, idx) => {
          const m = line.match(TODO_RE);
          if (m) {
            const type = m[1].toUpperCase();
            results.push({
              file: rel,
              line: idx + 1,
              type,
              text: m[2].trim().slice(0, 120),
              severity: type === "BUG" || type === "FIXME" ? "high" : "normal",
            });
          }
        });
      } catch (_) {}
    }
  }
  walk(dirPath);
  return results;
}

// ── Routes ──

// GET /api/projects  — list all registered projects
app.get("/api/projects", (req, res) => {
  res.json(registry);
});

// POST /api/projects  — register a new project
app.post("/api/projects", (req, res) => {
  const { name, path: projectPath, language, description, tags } = req.body;
  if (!name || !projectPath) return res.status(400).json({ error: "name and path are required" });

  const id = name
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/(^-|-$)/g, "");

  if (registry.find((p) => p.id === id)) {
    return res.status(409).json({ error: "A project with this name already exists" });
  }

  const project = {
    id,
    name,
    path: projectPath,
    language: language || "Unknown",
    description: description || "",
    tags: Array.isArray(tags) ? tags : [],
    registered: new Date().toISOString().split("T")[0],
  };

  registry.push(project);
  saveRegistry(registry);
  res.status(201).json(project);
});

// DELETE /api/projects/:id  — remove a project
app.delete("/api/projects/:id", (req, res) => {
  const { id } = req.params;
  const idx = registry.findIndex((p) => p.id === id);
  if (idx === -1) return res.status(404).json({ error: "Project not found" });
  registry.splice(idx, 1);
  saveRegistry(registry);
  res.json({ ok: true });
});

// GET /api/projects/:id  — single project metadata
app.get("/api/projects/:id", (req, res) => {
  const p = getProject(req.params.id);
  if (!p) return res.status(404).json({ error: "Project not found" });
  res.json(p);
});

// GET /api/projects/:id/tree  — folder tree
app.get("/api/projects/:id/tree", (req, res) => {
  const p = getProject(req.params.id);
  if (!p) return res.status(404).json({ error: "Project not found" });

  // Try real filesystem first; fall back to sample data
  const realTree = scanTree(p.path);
  if (realTree) return res.json({ source: "filesystem", tree: realTree });

  const sample = SAMPLE_TREES[p.id];
  if (sample) return res.json({ source: "sample", tree: sample });

  res.json({ source: "empty", tree: { name: path.basename(p.path), type: "dir", children: [] } });
});

// GET /api/projects/:id/todos  — TODO/FIXME/BUG annotations
app.get("/api/projects/:id/todos", (req, res) => {
  const p = getProject(req.params.id);
  if (!p) return res.status(404).json({ error: "Project not found" });

  try {
    const real = scanTodos(p.path);
    if (real.length > 0) return res.json({ source: "filesystem", todos: real });
  } catch (_) {}

  const sample = SAMPLE_TODOS[p.id];
  if (sample) return res.json({ source: "sample", todos: sample });

  res.json({ source: "empty", todos: [] });
});

// GET /api/projects/:id/git  — Git status
app.get("/api/projects/:id/git", (req, res) => {
  const p = getProject(req.params.id);
  if (!p) return res.status(404).json({ error: "Project not found" });

  const sample = SAMPLE_GIT[p.id];
  if (sample) return res.json({ source: "sample", git: sample });

  res.json({ source: "none", git: null });
});

// GET /api/projects/:id/summary  — project summary + stats
app.get("/api/projects/:id/summary", (req, res) => {
  const p = getProject(req.params.id);
  if (!p) return res.status(404).json({ error: "Project not found" });

  const sample = SAMPLE_SUMMARIES[p.id];
  if (sample) return res.json({ source: "sample", summary: sample });

  // Minimal computed summary for registered-but-unknown projects
  const todos = SAMPLE_TODOS[p.id] || [];
  const bugs = todos.filter((t) => t.type === "BUG").length;
  const fixmes = todos.filter((t) => t.type === "FIXME").length;
  res.json({
    source: "computed",
    summary: {
      stats: { files: 0, dirs: 0, loc: 0, todos: todos.length, bugs, fixmes },
      summary: `**${p.name}** — ${p.description || "No description provided."}`,
      health: "unknown",
      breakdown: {},
    },
  });
});

// GET /api/projects/:id/mindmap  — Mermaid mindmap source
app.get("/api/projects/:id/mindmap", (req, res) => {
  const p = getProject(req.params.id);
  if (!p) return res.status(404).json({ error: "Project not found" });

  const sample = SAMPLE_MINDMAPS[p.id];
  if (sample) return res.json({ source: "sample", mindmap: sample });

  // Generate minimal mindmap from tree if available
  const tree = SAMPLE_TREES[p.id];
  if (tree) {
    const lines = [`mindmap\n  root((${tree.name}))`];
    for (const child of tree.children || []) {
      lines.push(`    ${child.name}`);
      if (child.children) {
        for (const gc of child.children.slice(0, 5)) {
          lines.push(`      ${gc.name}`);
        }
      }
    }
    return res.json({ source: "generated", mindmap: lines.join("\n") });
  }

  res.json({ source: "empty", mindmap: `mindmap\n  root((${p.name}))` });
});

// Catch-all: serve the SPA
app.get("*", (req, res) => {
  res.sendFile(path.join(__dirname, "public", "index.html"));
});

app.listen(PORT, () => {
  console.log(`\n  Project Control Center running at http://localhost:${PORT}\n`);
});
