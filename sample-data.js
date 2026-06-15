// Sample project fixtures — used when the server cannot access real filesystem paths

const SAMPLE_PROJECTS = [
  {
    id: "todo-app",
    name: "TodoApp (React)",
    path: "/home/xx/projects/todo-app",
    language: "JavaScript",
    description: "A full-stack React + Node todo application with authentication.",
    tags: ["react", "node", "mongodb"],
    registered: "2026-05-10",
  },
  {
    id: "api-service",
    name: "API Service (Node)",
    path: "/home/xx/projects/api-service",
    language: "TypeScript",
    description: "REST API microservice with JWT auth, rate limiting, and OpenAPI docs.",
    tags: ["typescript", "express", "postgres"],
    registered: "2026-04-22",
  },
  {
    id: "data-pipeline",
    name: "Data Pipeline (Python)",
    path: "/home/xx/projects/data-pipeline",
    language: "Python",
    description: "ETL pipeline for ingesting, transforming and loading sensor data.",
    tags: ["python", "pandas", "airflow"],
    registered: "2026-03-15",
  },
];

const SAMPLE_TREES = {
  "todo-app": {
    name: "todo-app",
    type: "dir",
    children: [
      {
        name: "src",
        type: "dir",
        children: [
          { name: "App.tsx", type: "file", size: 2340, important: true },
          { name: "index.tsx", type: "file", size: 512 },
          {
            name: "components",
            type: "dir",
            children: [
              { name: "TodoList.tsx", type: "file", size: 1820, important: true },
              { name: "TodoItem.tsx", type: "file", size: 940 },
              { name: "AddTodo.tsx", type: "file", size: 760 },
              { name: "Auth.tsx", type: "file", size: 1400 },
            ],
          },
          {
            name: "hooks",
            type: "dir",
            children: [
              { name: "useAuth.ts", type: "file", size: 680 },
              { name: "useTodos.ts", type: "file", size: 920, important: true },
            ],
          },
          {
            name: "api",
            type: "dir",
            children: [
              { name: "client.ts", type: "file", size: 540 },
              { name: "todos.ts", type: "file", size: 870 },
            ],
          },
        ],
      },
      {
        name: "server",
        type: "dir",
        children: [
          { name: "index.js", type: "file", size: 380, important: true },
          { name: "routes.js", type: "file", size: 1240 },
          { name: "models.js", type: "file", size: 660 },
          { name: "middleware.js", type: "file", size: 480 },
        ],
      },
      { name: "package.json", type: "file", size: 1120, important: true },
      { name: "tsconfig.json", type: "file", size: 420 },
      { name: "README.md", type: "file", size: 2800, important: true },
      { name: ".env.example", type: "file", size: 210 },
      { name: "docker-compose.yml", type: "file", size: 560, important: true },
    ],
  },

  "api-service": {
    name: "api-service",
    type: "dir",
    children: [
      {
        name: "src",
        type: "dir",
        children: [
          { name: "main.ts", type: "file", size: 620, important: true },
          { name: "app.ts", type: "file", size: 1100 },
          {
            name: "routes",
            type: "dir",
            children: [
              { name: "auth.ts", type: "file", size: 1340, important: true },
              { name: "users.ts", type: "file", size: 980 },
              { name: "items.ts", type: "file", size: 870 },
            ],
          },
          {
            name: "middleware",
            type: "dir",
            children: [
              { name: "auth.ts", type: "file", size: 540 },
              { name: "rateLimit.ts", type: "file", size: 320 },
              { name: "validate.ts", type: "file", size: 420 },
            ],
          },
          {
            name: "db",
            type: "dir",
            children: [
              { name: "client.ts", type: "file", size: 280 },
              { name: "migrations", type: "dir", children: [
                { name: "001_init.sql", type: "file", size: 1840 },
                { name: "002_add_items.sql", type: "file", size: 660 },
              ]},
            ],
          },
          {
            name: "types",
            type: "dir",
            children: [
              { name: "index.ts", type: "file", size: 740 },
            ],
          },
        ],
      },
      {
        name: "tests",
        type: "dir",
        children: [
          { name: "auth.test.ts", type: "file", size: 1640 },
          { name: "users.test.ts", type: "file", size: 1280 },
        ],
      },
      { name: "package.json", type: "file", size: 1340, important: true },
      { name: "tsconfig.json", type: "file", size: 560 },
      { name: "openapi.yaml", type: "file", size: 4200, important: true },
      { name: "Dockerfile", type: "file", size: 380, important: true },
      { name: "README.md", type: "file", size: 3100, important: true },
    ],
  },

  "data-pipeline": {
    name: "data-pipeline",
    type: "dir",
    children: [
      {
        name: "pipeline",
        type: "dir",
        children: [
          { name: "__init__.py", type: "file", size: 120 },
          { name: "extract.py", type: "file", size: 1640, important: true },
          { name: "transform.py", type: "file", size: 2180, important: true },
          { name: "load.py", type: "file", size: 1120, important: true },
          { name: "config.py", type: "file", size: 480 },
        ],
      },
      {
        name: "dags",
        type: "dir",
        children: [
          { name: "sensor_etl.py", type: "file", size: 1320, important: true },
          { name: "cleanup.py", type: "file", size: 560 },
        ],
      },
      {
        name: "tests",
        type: "dir",
        children: [
          { name: "test_extract.py", type: "file", size: 980 },
          { name: "test_transform.py", type: "file", size: 1240 },
        ],
      },
      {
        name: "notebooks",
        type: "dir",
        children: [
          { name: "exploration.ipynb", type: "file", size: 8400 },
          { name: "validation.ipynb", type: "file", size: 4200 },
        ],
      },
      { name: "requirements.txt", type: "file", size: 340, important: true },
      { name: "setup.py", type: "file", size: 420 },
      { name: "airflow.cfg", type: "file", size: 2100, important: true },
      { name: "README.md", type: "file", size: 2600, important: true },
    ],
  },
};

const SAMPLE_TODOS = {
  "todo-app": [
    { file: "src/components/TodoList.tsx", line: 42, type: "TODO", text: "Add pagination support for large todo lists", severity: "normal" },
    { file: "src/components/TodoList.tsx", line: 87, type: "FIXME", text: "Race condition when multiple todos deleted simultaneously", severity: "high" },
    { file: "src/hooks/useTodos.ts", line: 23, type: "TODO", text: "Implement optimistic updates for better UX", severity: "normal" },
    { file: "src/hooks/useTodos.ts", line: 61, type: "BUG", text: "Cache invalidation fails when token expires mid-session", severity: "high" },
    { file: "server/routes.js", line: 14, type: "TODO", text: "Add request validation middleware to all POST routes", severity: "normal" },
    { file: "server/routes.js", line: 98, type: "FIXME", text: "Error response leaks internal stack trace in production", severity: "high" },
    { file: "server/middleware.js", line: 7, type: "TODO", text: "Replace custom logger with winston", severity: "low" },
    { file: "src/components/Auth.tsx", line: 55, type: "TODO", text: "Add OAuth2 Google sign-in", severity: "low" },
    { file: "src/api/todos.ts", line: 31, type: "FIXME", text: "Retry logic missing on network timeout", severity: "normal" },
  ],

  "api-service": [
    { file: "src/routes/auth.ts", line: 18, type: "TODO", text: "Implement refresh token rotation", severity: "normal" },
    { file: "src/routes/auth.ts", line: 67, type: "BUG", text: "Bcrypt compare returns true for empty string on old hash", severity: "high" },
    { file: "src/middleware/rateLimit.ts", line: 11, type: "TODO", text: "Move rate limit config to environment variables", severity: "low" },
    { file: "src/middleware/validate.ts", line: 34, type: "FIXME", text: "Zod errors not properly serialised to client-friendly format", severity: "normal" },
    { file: "src/db/client.ts", line: 5, type: "TODO", text: "Add connection pool monitoring and health check endpoint", severity: "normal" },
    { file: "src/routes/items.ts", line: 88, type: "TODO", text: "Support cursor-based pagination instead of offset", severity: "low" },
    { file: "tests/auth.test.ts", line: 120, type: "FIXME", text: "Flaky test — depends on timing of token expiry", severity: "normal" },
  ],

  "data-pipeline": [
    { file: "pipeline/extract.py", line: 33, type: "TODO", text: "Add retry logic with exponential backoff for API calls", severity: "normal" },
    { file: "pipeline/extract.py", line: 78, type: "BUG", text: "Timestamp parsing fails for non-UTC sensor data from EU nodes", severity: "high" },
    { file: "pipeline/transform.py", line: 55, type: "TODO", text: "Vectorise rolling-window calculation — currently O(n²)", severity: "normal" },
    { file: "pipeline/transform.py", line: 112, type: "FIXME", text: "NaN propagation breaks downstream aggregations silently", severity: "high" },
    { file: "pipeline/load.py", line: 29, type: "TODO", text: "Implement upsert instead of insert to handle re-runs", severity: "normal" },
    { file: "dags/sensor_etl.py", line: 14, type: "TODO", text: "Parameterise DAG schedule via Airflow Variables", severity: "low" },
    { file: "dags/sensor_etl.py", line: 52, type: "FIXME", text: "Backfill logic skips last partition boundary", severity: "normal" },
    { file: "tests/test_transform.py", line: 88, type: "TODO", text: "Add property-based tests with Hypothesis", severity: "low" },
  ],
};

const SAMPLE_GIT = {
  "todo-app": {
    branch: "feature/pagination",
    ahead: 3,
    behind: 0,
    status: [
      { state: "M", file: "src/components/TodoList.tsx" },
      { state: "M", file: "src/hooks/useTodos.ts" },
      { state: "A", file: "src/components/Pagination.tsx" },
      { state: "?", file: "src/components/Pagination.test.tsx" },
    ],
    lastCommit: {
      hash: "a3f8c12",
      message: "Add skeleton UI for pagination component",
      author: "Alex Dev",
      date: "2026-06-14T18:32:00Z",
    },
    recentCommits: [
      { hash: "a3f8c12", message: "Add skeleton UI for pagination component", author: "Alex Dev", date: "2026-06-14" },
      { hash: "9d21e44", message: "Fix race condition in todo deletion handler", author: "Alex Dev", date: "2026-06-13" },
      { hash: "b7a3091", message: "Refactor useTodos hook to use React Query", author: "Alex Dev", date: "2026-06-12" },
      { hash: "e4c8f55", message: "Add JWT refresh token support to server", author: "Sam Ops", date: "2026-06-11" },
      { hash: "12dc730", message: "Initial docker-compose setup", author: "Sam Ops", date: "2026-06-10" },
    ],
  },

  "api-service": {
    branch: "main",
    ahead: 0,
    behind: 2,
    status: [
      { state: "M", file: "src/middleware/validate.ts" },
      { state: "D", file: "src/utils/deprecated.ts" },
    ],
    lastCommit: {
      hash: "c91ba37",
      message: "Upgrade zod to v3.23 and update validation schemas",
      author: "Jordan Eng",
      date: "2026-06-13T09:15:00Z",
    },
    recentCommits: [
      { hash: "c91ba37", message: "Upgrade zod to v3.23 and update validation schemas", author: "Jordan Eng", date: "2026-06-13" },
      { hash: "5f2a018", message: "Add OpenAPI tags and operation summaries", author: "Jordan Eng", date: "2026-06-11" },
      { hash: "8b3e294", message: "Implement cursor-based pagination for /items", author: "Taylor B", date: "2026-06-09" },
      { hash: "3d9c461", message: "Rate limit Redis backend integration", author: "Taylor B", date: "2026-06-07" },
    ],
  },

  "data-pipeline": {
    branch: "hotfix/timestamp-parsing",
    ahead: 1,
    behind: 0,
    status: [
      { state: "M", file: "pipeline/extract.py" },
      { state: "M", file: "tests/test_extract.py" },
    ],
    lastCommit: {
      hash: "7e6d209",
      message: "Fix: handle non-UTC timestamps from EU sensor nodes",
      author: "Morgan DS",
      date: "2026-06-15T08:20:00Z",
    },
    recentCommits: [
      { hash: "7e6d209", message: "Fix: handle non-UTC timestamps from EU sensor nodes", author: "Morgan DS", date: "2026-06-15" },
      { hash: "1a4b83f", message: "Vectorise transform rolling window — 40x speedup", author: "Morgan DS", date: "2026-06-12" },
      { hash: "d2c5e97", message: "Add Hypothesis property-based tests for transform", author: "Robin ML", date: "2026-06-10" },
      { hash: "f9a1b44", message: "Parameterise DAG schedule via Airflow Variables", author: "Robin ML", date: "2026-06-08" },
      { hash: "04c8d71", message: "Initial pipeline scaffolding with Airflow integration", author: "Morgan DS", date: "2026-05-30" },
    ],
  },
};

const SAMPLE_SUMMARIES = {
  "todo-app": {
    stats: { files: 15, dirs: 5, loc: 1840, todos: 9, bugs: 2, fixmes: 3 },
    summary: `**TodoApp** is a full-stack TypeScript React application backed by a Node.js/Express server and MongoDB. The frontend is component-driven with custom hooks (useAuth, useTodos) and a thin API client layer. Authentication is JWT-based with plans for OAuth2. The current focus branch adds paginated todo lists. There are 2 high-severity issues: a race condition during bulk deletion and a cache-invalidation bug on token expiry.`,
    health: "fair",
    breakdown: {
      "Source Files": 11,
      "Config Files": 3,
      "Docs": 1,
    },
  },

  "api-service": {
    stats: { files: 16, dirs: 6, loc: 2240, todos: 7, bugs: 1, fixmes: 2 },
    summary: `**API Service** is a TypeScript Express microservice with PostgreSQL persistence. It exposes a documented REST API (OpenAPI YAML) covering auth, users, and items resources. Middleware includes JWT validation, Zod-based request validation, and Redis-backed rate limiting. The project has integration tests but is currently 2 commits behind origin/main. One high-severity bug: empty-string bcrypt bypass on legacy hashes.`,
    health: "good",
    breakdown: {
      "Source Files": 11,
      "Tests": 2,
      "Config & Schema": 3,
    },
  },

  "data-pipeline": {
    stats: { files: 14, dirs: 4, loc: 1980, todos: 8, bugs: 1, fixmes: 3 },
    summary: `**Data Pipeline** is a Python ETL system orchestrated by Apache Airflow. It ingests raw sensor readings (extract), normalises and aggregates them (transform), then persists to a target store (load). A hotfix branch is active to address timestamp parsing failures on EU-region sensors. One high-severity NaN propagation bug silently corrupts downstream aggregations. Notebooks provide exploratory analysis and data validation.`,
    health: "fair",
    breakdown: {
      "Pipeline Modules": 5,
      "DAGs": 2,
      "Tests": 2,
      "Notebooks": 2,
      "Config": 3,
    },
  },
};

const SAMPLE_MINDMAPS = {
  "todo-app": `mindmap
  root((TodoApp))
    Frontend
      src/
        App.tsx
        components/
          TodoList.tsx
          TodoItem.tsx
          AddTodo.tsx
          Auth.tsx
        hooks/
          useAuth.ts
          useTodos.ts
        api/
          client.ts
          todos.ts
    Backend
      server/
        index.js
        routes.js
        models.js
        middleware.js
    Config
      package.json
      tsconfig.json
      docker-compose.yml
      .env.example
    Docs
      README.md`,

  "api-service": `mindmap
  root((API Service))
    Source
      src/
        main.ts
        app.ts
        routes/
          auth.ts
          users.ts
          items.ts
        middleware/
          auth.ts
          rateLimit.ts
          validate.ts
        db/
          client.ts
          migrations/
            001_init.sql
            002_add_items.sql
        types/
          index.ts
    Tests
      tests/
        auth.test.ts
        users.test.ts
    Config
      package.json
      tsconfig.json
      Dockerfile
    Docs
      openapi.yaml
      README.md`,

  "data-pipeline": `mindmap
  root((Data Pipeline))
    Pipeline
      pipeline/
        extract.py
        transform.py
        load.py
        config.py
    Orchestration
      dags/
        sensor_etl.py
        cleanup.py
    Tests
      tests/
        test_extract.py
        test_transform.py
    Analysis
      notebooks/
        exploration.ipynb
        validation.ipynb
    Config
      requirements.txt
      setup.py
      airflow.cfg
    Docs
      README.md`,
};

module.exports = {
  SAMPLE_PROJECTS,
  SAMPLE_TREES,
  SAMPLE_TODOS,
  SAMPLE_GIT,
  SAMPLE_SUMMARIES,
  SAMPLE_MINDMAPS,
};
