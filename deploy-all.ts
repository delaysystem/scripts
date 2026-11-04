#!/usr/bin/env bun

import { resolve, join } from "path";
import { performance } from "perf_hooks";
import { existsSync, mkdirSync, cpSync, chmodSync, readFileSync, readdirSync } from "fs";
import { checkObservability } from "./check-observability-guard";

// ============================================================================
// Environment Initialization
// ============================================================================
function ensureEnvironment() {
  const extraPaths = [
    join(process.env.HOME || "", ".local/bin"),
    join(process.env.HOME || "", ".bun/bin"),
    join(process.env.HOME || "", ".cargo/bin"),
    "/teamspace/studios/this_studio/.local/bin",
    "/teamspace/studios/this_studio/.bun/bin",
    "/teamspace/studios/this_studio/.cargo/bin",
  ];
  const currentPath = process.env.PATH || "";
  process.env.PATH = `${extraPaths.join(":")}:${currentPath}`;
  process.env.SF_USE_GENERIC_UNIX_KEYCHAIN = "true";
  process.env.SF_TEMP_SHOW_SECRETS = "true";

  // Ensure ~/.sfdx is initialized from sfdx/ if present
  const sourceSfdx = join(ROOT_DIR, "sfdx");
  const targetSfdx = join(process.env.HOME || "", ".sfdx");
  if (existsSync(sourceSfdx) && !existsSync(join(targetSfdx, "alias.json"))) {
    try {
      mkdirSync(targetSfdx, { recursive: true });
      cpSync(sourceSfdx, targetSfdx, { recursive: true });
    } catch {}
  }

  // Ensure ~/.wrangler and config files have user write permissions
  const wranglerDirs = [
    join(process.env.HOME || "", ".wrangler"),
    "/teamspace/studios/this_studio/.wrangler",
  ];
  for (const dir of wranglerDirs) {
    if (existsSync(dir)) {
      try {
        chmodSync(dir, 0o755);
        const configDir = join(dir, "config");
        if (existsSync(configDir)) chmodSync(configDir, 0o755);
        const defaultToml = join(configDir, "default.toml");
        if (existsSync(defaultToml)) chmodSync(defaultToml, 0o644);
      } catch {}
    }
  }
}

// ============================================================================
// ANSI Styling & Formatting
// ============================================================================
const BOLD = "\x1b[1m";
const RESET = "\x1b[0m";
const DIM = "\x1b[2m";
const GREEN = "\x1b[32m";
const RED = "\x1b[31m";
const YELLOW = "\x1b[33m";
const CYAN = "\x1b[36m";
const MAGENTA = "\x1b[35m";
const BLUE = "\x1b[34m";
const BRIGHT_CYAN = "\x1b[96m";
const BRIGHT_MAGENTA = "\x1b[95m";
const BRIGHT_GREEN = "\x1b[92m";
const BRIGHT_YELLOW = "\x1b[93m";
const BRIGHT_BLUE = "\x1b[94m";

// ============================================================================
// Project Definitions
// ============================================================================
export interface ProjectConfig {
  id: string;
  name: string;
  category: "core" | "satellite";
  cwd: string;
  aliases: string[];
  color: string;
  gitStatusExclude?: string[];
  getDeployCmd: (options: { sfOrg: string }) => string;
  getDryRunCmd: (options: { sfOrg: string }) => string;
}

const ROOT_DIR = resolve(import.meta.dir, "..");

export const PROJECTS: ProjectConfig[] = [
  // --- Core Services (AGENTS.md / GEMINI.md) ---
  {
    id: "gateway",
    name: "Gateway Worker",
    category: "core",
    cwd: "tubot-new-gateway",
    aliases: ["tubot-new-gateway", "new-gateway", "tubot-gateway", "gateway", "gw"],
    color: CYAN,
    getDeployCmd: () => "bun install && bunx wrangler deploy",
    getDryRunCmd: () => "bun install && bunx wrangler deploy --dry-run",
  },
  {
    id: "brain",
    name: "Brain Worker",
    category: "core",
    cwd: "tubot-brain",
    aliases: ["tubot-brain", "brain"],
    color: MAGENTA,
    getDeployCmd: () => "bun install && bun run prebuild && bunx wrangler deploy",
    getDryRunCmd: () => "bun install && bun run prebuild && bunx wrangler deploy --dry-run",
  },
  {
    id: "sf-system",
    name: "Salesforce System Worker",
    category: "core",
    cwd: "tubot-sf-system",
    aliases: ["tubot-sf-system", "sf-system", "system"],
    color: BLUE,
    getDeployCmd: () => "bun install && bunx wrangler deploy",
    getDryRunCmd: () => "bun install && bunx wrangler deploy --dry-run",
  },
  {
    id: "sf-proxy",
    name: "Proxy Worker",
    category: "core",
    cwd: "test-client/tubot-sf-proxy",
    aliases: ["tubot-sf-proxy", "sf-proxy", "proxy"],
    color: GREEN,
    getDeployCmd: () => "bun install && bunx wrangler deploy",
    getDryRunCmd: () => "bun install && bunx wrangler deploy --dry-run",
  },
  {
    id: "panel",
    name: "Panel Application",
    category: "core",
    cwd: "panel",
    aliases: ["panel", "dashboard"],
    color: YELLOW,
    getDeployCmd: () => "bun install && bun run deploy",
    getDryRunCmd: () => "bun install && bun run build:prod",
  },
  {
    id: "new-panel",
    name: "TuBot New Panel",
    category: "core",
    cwd: "tubot-new-panel",
    aliases: ["tubot-new-panel", "new-panel"],
    color: BRIGHT_YELLOW,
    getDeployCmd: () => "bun install && bun run deploy",
    getDryRunCmd: () => "bun install && bun run build:prod",
  },
  {
    id: "sf-auth",
    name: "Salesforce Auth Worker",
    category: "core",
    cwd: "tubot-sf-auth",
    aliases: ["tubot-sf-auth", "sf-auth"],
    color: BRIGHT_BLUE,
    getDeployCmd: () => "bun install && bunx wrangler deploy",
    getDryRunCmd: () => "bun install && bunx wrangler deploy --dry-run",
  },
  {
    id: "sf-tools",
    name: "Salesforce Tools Worker",
    category: "core",
    cwd: "tubot-sf-tools",
    aliases: ["tubot-sf-tools", "sf-tools", "tools"],
    color: BRIGHT_CYAN,
    getDeployCmd: () => "bun install && bunx wrangler deploy",
    getDryRunCmd: () => "bun install && bunx wrangler deploy --dry-run",
  },
  {
    id: "retrieve64",
    name: "Retrieve64 Worker",
    category: "core",
    cwd: "retrieve64",
    aliases: ["retrieve64", "retrieve"],
    color: BRIGHT_CYAN,
    getDeployCmd: () => "bun install && bunx wrangler deploy",
    getDryRunCmd: () => "bun install && bunx wrangler deploy --dry-run",
  },
  {
    id: "sf-app",
    name: "TuBot Salesforce App",
    category: "core",
    cwd: "tubot-sf-app",
    aliases: ["tubot-sf-app", "sf-app", "salesforce", "sf"],
    color: BRIGHT_CYAN,
    getDeployCmd: ({ sfOrg }) => `bun scripts/deploy-package.mjs --target-org "${sfOrg}"`,
    getDryRunCmd: ({ sfOrg }) => `bun scripts/deploy-package.mjs --target-org "${sfOrg}" --check-only`,
  },

  // --- Extended / Satellite Projects ---
  {
    id: "test-client",
    name: "Test Client Application",
    category: "satellite",
    cwd: "test-client",
    aliases: ["test-client", "client"],
    color: BRIGHT_MAGENTA,
    getDeployCmd: () => "bun install && bun run deploy",
    getDryRunCmd: () => "bun install && bun run build",
  },
  {
    id: "astro-stainless",
    name: "Stainless Portal & Docs",
    category: "satellite",
    cwd: "astro-stainless",
    aliases: ["astro-stainless", "stainless"],
    color: BRIGHT_YELLOW,
    getDeployCmd: () => "bun install && bun run deploy",
    getDryRunCmd: () => "bun install && bun run build",
  },
  {
    id: "museum",
    name: "Museum 3D Experience",
    category: "satellite",
    cwd: "museum",
    aliases: ["museum"],
    color: BRIGHT_GREEN,
    getDeployCmd: () => "bun install && bun run deploy",
    getDryRunCmd: () => "bun install && bun run build",
  },
  {
    id: "debug-client",
    name: "Debug Client Application",
    category: "satellite",
    cwd: "debug-client",
    aliases: ["debug-client", "debug"],
    color: BRIGHT_BLUE,
    getDeployCmd: () => "bun install && bun run deploy",
    getDryRunCmd: () => "bun install && bun run build",
  },
  {
    id: "afx",
    name: "Agentforce Experience (AFX)",
    category: "satellite",
    cwd: "afx",
    aliases: ["afx"],
    color: RED,
    getDeployCmd: () => "bun install && bun run build && bunx wrangler deploy",
    getDryRunCmd: () => "bun install && bun run build",
  },
  {
    id: "needle",
    name: "TuBot Needle 3 Worker",
    category: "satellite",
    cwd: "tubot-needle",
    aliases: ["tubot-needle", "needle"],
    color: BRIGHT_GREEN,
    getDeployCmd: () => "bun install && bunx wrangler deploy",
    getDryRunCmd: () => "bun install && bunx wrangler deploy --dry-run",
  },
  {
    id: "laya",
    name: "TuBot Laya Worker",
    category: "satellite",
    cwd: "tubot-laya",
    aliases: ["tubot-laya", "laya"],
    color: BRIGHT_CYAN,
    getDeployCmd: () => "bun install && bunx wrangler deploy",
    getDryRunCmd: () => "bun install && bunx wrangler deploy --dry-run",
  },
  {
    id: "trust-layer",
    name: "TuBot Trust Layer Worker",
    category: "satellite",
    cwd: "tubot-trust-layer",
    aliases: ["tubot-trust-layer", "trust-layer", "trust"],
    color: BRIGHT_MAGENTA,
    getDeployCmd: () => "bun install && bunx wrangler deploy",
    getDryRunCmd: () => "bun install && bunx wrangler deploy --dry-run",
  },
  {
    id: "sf-data360",
    name: "Salesforce Data 360 Worker",
    category: "core",
    cwd: "tubot-sf-data360",
    aliases: ["tubot-sf-data360", "sf-data360", "data360"],
    color: BRIGHT_BLUE,
    getDeployCmd: () => "bun install && bunx wrangler deploy",
    getDryRunCmd: () => "bun install && bunx wrangler deploy --dry-run",
  },
  {
    id: "n-cel",
    name: "TuBot Agent Code CEL Worker",
    category: "core",
    cwd: "n-cel",
    aliases: ["n-cel", "tubot-agentcode", "agentcode", "cel"],
    color: BRIGHT_GREEN,
    getDeployCmd: () => "bun install && bun run build:wasm && bunx wrangler deploy",
    getDryRunCmd: () => "bun install && bun run build:wasm && bunx wrangler deploy --dry-run",
  },
  {
    id: "sf-parser",
    name: "TuBot Salesforce Parser Worker",
    category: "core",
    cwd: "tubot-sf-parser",
    aliases: ["tubot-sf-parser", "sf-parser", "parser"],
    color: CYAN,
    getDeployCmd: () => "bun install && bunx wrangler deploy",
    getDryRunCmd: () => "bun install && bunx wrangler deploy --dry-run",
  },
  {
    id: "flash-agent-script",
    name: "Flash AgentScript Compatibility Worker",
    category: "core",
    cwd: "flash-agent-script",
    aliases: ["flash-agent-script", "flash-agent", "compatibility-worker"],
    color: BRIGHT_YELLOW,
    getDeployCmd: () => "bun install && bunx wrangler deploy",
    getDryRunCmd: () => "bun install && bunx wrangler deploy --dry-run",
  },
  {
    id: "flash-new-retrieve",
    name: "Flash New Retrieve Worker",
    category: "core",
    cwd: "flash-new-retrieve",
    aliases: ["flash-new-retrieve", "flash-retrieve", "retrieve-worker"],
    color: GREEN,
    getDeployCmd: () => "bun install && bunx wrangler deploy",
    getDryRunCmd: () => "bun install && bunx wrangler deploy --dry-run",
  },
];

// ============================================================================
// CLI Options & Help
// ============================================================================
interface CliOptions {
  mode: "core" | "all" | "changed" | "custom";
  only: string[];
  skip: string[];
  dryRun: boolean;
  sfOrg: string;
  d1Env: string; // wrangler env for the R1 D1 migration gate
  concurrency: number; // 0 means unconstrained parallel
  help: boolean;
  list: boolean;
}

function printHelp() {
  console.log(`
${BOLD}${CYAN}TuBot Parallel Deployment Runner (Bun)${RESET}

Deploy projects in parallel across Cloudflare Workers, Next.js/Vinext apps, and Salesforce.

${BOLD}USAGE:${RESET}
  bun scripts/deploy-all.ts [OPTIONS]
  ./scripts/deploy-all.ts [OPTIONS]

${BOLD}PROJECT SELECTION:${RESET}
  ${GREEN}--core${RESET}               Deploy only the 6 core TuBot services ${DIM}(default)${RESET}
                         ${DIM}(gateway, brain, sf-system, sf-proxy, panel, sf-package)${RESET}
  ${GREEN}--all${RESET}                Deploy all 11 projects across the workspace ${DIM}(core + satellite)${RESET}
  ${GREEN}--changed${RESET}            Detect git changes and deploy ONLY modified projects in parallel
                         ${DIM}(per-project repos; no parent git needed — cwds without a repo are skipped loudly)${RESET}
  ${GREEN}--only <projects>${RESET}    Comma-separated list of projects to deploy ${DIM}(e.g. --only brain,gateway)${RESET}
  ${GREEN}--skip <projects>${RESET}    Comma-separated list of projects to skip ${DIM}(e.g. --skip sf-package)${RESET}
  ${GREEN}--list${RESET}               List all recognized projects and exit

${BOLD}EXECUTION MODES:${RESET}
  ${YELLOW}--dry-run${RESET}            Validate/build in parallel without deploying live changes
  ${YELLOW}--concurrency <N>${RESET}    Limit maximum concurrent deployments ${DIM}(default: unlimited / all in parallel)${RESET}
  ${YELLOW}--sf-org <alias>${RESET}     Target Salesforce org alias ${DIM}(default: test1empty)${RESET}
  ${YELLOW}--d1-env <name>${RESET}      Wrangler env for the D1 migration gate ${DIM}(default: staging;${RESET}
                         ${DIM}workers without that env block gate their top-level DB instead)${RESET}

${BOLD}EXAMPLES:${RESET}
  ${DIM}# Deploy all core projects in parallel:${RESET}
  bun scripts/deploy-all.ts

  ${DIM}# Dry-run validation of all projects in parallel:${RESET}
  bun scripts/deploy-all.ts --all --dry-run

  ${DIM}# Deploy only projects with active git edits in parallel:${RESET}
  bun scripts/deploy-all.ts --changed

  ${DIM}# Deploy only specific workers in parallel:${RESET}
  bun scripts/deploy-all.ts --only brain,gateway,panel
`);
}

function parseArgs(args: string[]): CliOptions {
  const options: CliOptions = {
    mode: "core",
    only: [],
    skip: [],
    dryRun: false,
    sfOrg: "test1empty",
    d1Env: "staging",
    concurrency: 0,
    help: false,
    list: false,
  };

  for (let i = 0; i < args.length; i++) {
    const arg = args[i];

    if (arg === "--help" || arg === "-h") {
      options.help = true;
    } else if (arg === "--list" || arg === "-l") {
      options.list = true;
    } else if (arg === "--all") {
      options.mode = "all";
    } else if (arg === "--core") {
      options.mode = "core";
    } else if (arg === "--changed") {
      options.mode = "changed";
    } else if (arg === "--dry-run" || arg === "-n") {
      options.dryRun = true;
    } else if (arg.startsWith("--only=")) {
      options.only = arg.slice(7).split(",").map((s) => s.trim().toLowerCase());
      options.mode = "custom";
    } else if (arg === "--only" && i + 1 < args.length) {
      options.only = args[++i].split(",").map((s) => s.trim().toLowerCase());
      options.mode = "custom";
    } else if (arg.startsWith("--skip=")) {
      options.skip = arg.slice(7).split(",").map((s) => s.trim().toLowerCase());
    } else if (arg === "--skip" && i + 1 < args.length) {
      options.skip = args[++i].split(",").map((s) => s.trim().toLowerCase());
    } else if (arg.startsWith("--sf-org=")) {
      options.sfOrg = arg.slice(9);
    } else if (arg === "--sf-org" && i + 1 < args.length) {
      options.sfOrg = args[++i];
    } else if (arg.startsWith("--d1-env=")) {
      options.d1Env = arg.slice(9);
    } else if (arg === "--d1-env" && i + 1 < args.length) {
      options.d1Env = args[++i];
    } else if (arg.startsWith("--concurrency=")) {
      options.concurrency = parseInt(arg.slice(14), 10) || 0;
    } else if (arg === "--concurrency" && i + 1 < args.length) {
      options.concurrency = parseInt(args[++i], 10) || 0;
    }
  }

  return options;
}

// ============================================================================
// Git Change Detection
// ============================================================================
// Change detection is per-project: each project cwd carries its OWN git
// repo and no parent/root repo is required. A cwd with no repo (or no
// checkout dir, in partial snapshots) is skipped LOUDLY — never silently
// read as "clean". Selection semantics otherwise unchanged.
export const CHANGED_COMMIT_WINDOW_SEC = 900;

export async function gitDirHasChanges(
  absDir: string,
  tag: string,
  excludes: string[] = [],
): Promise<boolean> {
  if (!existsSync(absDir)) {
    console.log(`${DIM}[${tag}] no checkout dir; skipping change detection${RESET}`);
    return false;
  }
  const probe = Bun.spawnSync(["git", "-C", absDir, "rev-parse", "--git-dir"], {
    stdout: "pipe",
    stderr: "pipe",
  });
  if (probe.exitCode !== 0) {
    console.log(
      `${YELLOW}[${tag}] no git repo here; skipping change detection (use --only to force)${RESET}`,
    );
    return false;
  }
  const excludeArgs = excludes.map((path) => `:(exclude)${path}`);
  try {
    const proc = Bun.spawn(
      ["git", "-c", "core.fileMode=false", "status", "--porcelain", "--", ".", ...excludeArgs],
      { cwd: absDir, stdout: "pipe", stderr: "pipe" },
    );
    const output = (await new Response(proc.stdout).text()).trim();
    const statusCode = await proc.exited;
    if (statusCode !== 0) {
      console.log(
        `${YELLOW}[${tag}] git status failed (exit ${statusCode}); treating as unchanged${RESET}`,
      );
      return false;
    }
    if (output.length > 0) return true;

    // Most recent commit newer than the window counts as changed.
    // A failing log after a clean status means "no commits yet" — clean.
    const commitProc = Bun.spawn(
      ["git", "log", "-1", "--format=%ct", "--", ".", ...excludeArgs],
      { cwd: absDir, stdout: "pipe", stderr: "pipe" },
    );
    const commitTimestamp = (await new Response(commitProc.stdout).text()).trim();
    const logCode = await commitProc.exited;
    if (logCode !== 0 || !commitTimestamp) return false;
    const commitAgeSec = Math.floor(Date.now() / 1000) - parseInt(commitTimestamp, 10);
    return commitAgeSec >= 0 && commitAgeSec < CHANGED_COMMIT_WINDOW_SEC;
  } catch (e) {
    console.log(
      `${YELLOW}[${tag}] git spawn failed (${String(e).slice(0, 120)}); treating as unchanged${RESET}`,
    );
    return false;
  }
}

export async function hasGitChanges(project: ProjectConfig): Promise<boolean> {
  return gitDirHasChanges(join(ROOT_DIR, project.cwd), project.id, project.gitStatusExclude ?? []);
}

// ============================================================================
// D1 Migration Gate (R1)
// ============================================================================
// Evidence: the staging journal stopped at 0016 while 0017 was believed
// applied; the missing panel_disconnected_channels table broke disconnect
// archiving silently. deploy-all ran only `wrangler deploy` — migrations
// were manual. Every deploy now runs, per worker with D1 migrations:
//   1. `wrangler d1 migrations apply <db> --env <env> --remote` (live only)
//   2. a journal check: the applied set must cover every *.sql file in that
//      worker's migrations_dir, else the deploy FAILS loudly on drift.
// Dry-run mode runs the journal check only (no apply): a planted pending
// migration fails the gate. Pure helpers are exported for unit tests
// (tubot-sf-app/e2e/tests/deploy-gate.test.ts).

export const DEFAULT_D1_ENV = "staging";
// Wrangler's DEFAULT_MIGRATION_TABLE (verified in wrangler-dist/cli.js).
export const DEFAULT_MIGRATIONS_TABLE = "d1_migrations";

export interface D1GateBinding {
  database: string;
  migrationsDir: string;
  migrationsTable: string;
}

export interface WranglerD1Layout {
  file: string;
  top: D1GateBinding[];
  envs: Record<string, D1GateBinding[]>;
}

// String-aware JSONC comment stripper (twin of the observability guard's
// private stripJsonc, which that module does not export; the ~25 lines
// live here to keep deploy-all standalone).
export function stripJsoncGate(src: string): string {
  let out = "";
  let i = 0;
  let inStr = false;
  let esc = false;
  while (i < src.length) {
    const c = src[i];
    const n = src[i + 1];
    if (inStr) {
      out += c;
      if (esc) esc = false;
      else if (c === "\\") esc = true;
      else if (c === '"') inStr = false;
      i++;
      continue;
    }
    if (c === '"') { inStr = true; out += c; i++; continue; }
    if (c === "/" && n === "/") { while (i < src.length && src[i] !== "\n") i++; continue; }
    if (c === "/" && n === "*") {
      i += 2;
      while (i < src.length && !(src[i] === "*" && src[i + 1] === "/")) i++;
      i += 2;
      continue;
    }
    out += c;
    i++;
  }
  return out.replace(/,(\s*[}\]])/g, "$1");
}

function d1BindingsOf(block: any): D1GateBinding[] {
  const out: D1GateBinding[] = [];
  const arr = block?.d1_databases;
  if (!Array.isArray(arr)) return out;
  for (const d of arr) {
    if (!d || typeof d !== "object") continue;
    const database = (d as any).database_name;
    const migrationsDir = (d as any).migrations_dir;
    if (typeof database !== "string" || !database) continue;
    // Execute-only bindings (no migrations_dir) have no journal to gate.
    if (typeof migrationsDir !== "string" || !migrationsDir) continue;
    const table = (d as any).migrations_table;
    out.push({
      database,
      migrationsDir,
      migrationsTable:
        typeof table === "string" && table ? table : DEFAULT_MIGRATIONS_TABLE,
    });
  }
  return out;
}

export function parseWranglerD1(relFile: string, src: string): WranglerD1Layout {
  const cfg = JSON.parse(stripJsoncGate(src));
  const envs: Record<string, D1GateBinding[]> = {};
  const rawEnvs = cfg?.env;
  if (rawEnvs && typeof rawEnvs === "object") {
    for (const [name, block] of Object.entries<any>(rawEnvs)) {
      const b = d1BindingsOf(block);
      if (b.length) envs[name] = b;
    }
  }
  return { file: relFile, top: d1BindingsOf(cfg), envs };
}

export function discoverWranglerD1(cwd: string): WranglerD1Layout | null {
  // JSON/JSONC only: no wrangler.toml exists in this repo. A TOML-only
  // project fails loud so the gate is extended instead of silently skipped.
  for (const name of ["wrangler.jsonc", "wrangler.json"]) {
    const full = join(cwd, name);
    if (existsSync(full)) return parseWranglerD1(name, readFileSync(full, "utf8"));
  }
  if (existsSync(join(cwd, "wrangler.toml")))
    throw Error(
      `D1 gate: ${cwd}/wrangler.toml is not supported (JSON/JSONC only); extend discoverWranglerD1`,
    );
  return null;
}

// Resolve which bindings the gate targets: the --d1-env block when the
// worker defines it, else the top-level bindings (e.g. staging-only
// workers with no env block still get gated).
export function resolveGateBindings(
  layout: WranglerD1Layout,
  d1Env: string,
): { bindings: D1GateBinding[]; envArgs: string[] } {
  if (layout.envs[d1Env]?.length)
    return { bindings: layout.envs[d1Env], envArgs: ["--env", d1Env] };
  return { bindings: layout.top, envArgs: [] };
}

export function listMigrationFiles(dir: string): string[] {
  return readdirSync(dir)
    .filter((f) => f.endsWith(".sql"))
    .sort();
}

export function findPendingMigrations(files: string[], applied: string[]): string[] {
  const have = new Set(applied);
  return files.filter((f) => !have.has(f));
}

// Parse `wrangler d1 execute --json` ([{success, results:[{name,...}]}]),
// tolerating stdout preamble by seeking the first array/object start.
export function parseJournalNames(stdout: string): string[] {
  const iArr = stdout.indexOf("[");
  const iObj = stdout.indexOf("{");
  let start = -1;
  if (iArr >= 0 && iObj >= 0) start = Math.min(iArr, iObj);
  else start = Math.max(iArr, iObj);
  if (start < 0)
    throw Error("D1 gate: journal query returned no JSON: " + stdout.slice(0, 200));
  const parsed = JSON.parse(stdout.slice(start));
  const first = Array.isArray(parsed) ? parsed[0] : parsed;
  if (!first || first.success !== true)
    throw Error("D1 gate: journal query failed: " + JSON.stringify(first).slice(0, 300));
  const rows = first.results ?? [];
  return (rows as any[])
    .map((r: any) => r?.name)
    .filter((n: any) => typeof n === "string");
}

export function buildD1ApplyArgs(
  database: string,
  envArgs: string[],
  configFile: string,
): string[] {
  return ["d1", "migrations", "apply", database, ...envArgs, "--remote", "-c", configFile];
}

export function buildJournalArgs(
  database: string,
  table: string,
  envArgs: string[],
  configFile: string,
): string[] {
  if (!/^[A-Za-z_][A-Za-z0-9_]*$/.test(table))
    throw Error(`D1 gate: refusing to interpolate suspicious table name ${JSON.stringify(table)}`);
  return [
    "d1", "execute", database, ...envArgs, "--remote", "--json",
    "--command", `SELECT name FROM ${table}`, "-c", configFile,
  ];
}

// Direct-path wrangler resolution (twin of e2e resolveWranglerBin; kept
// local so deploy-all stays standalone). Never bunx: first-run downloads
// pollute stdout and break JSON parsing.
export function resolveGateWrangler(cwd: string): string {
  for (const c of [
    join(cwd, "node_modules", ".bin", "wrangler"),
    join(ROOT_DIR, "node_modules", ".bin", "wrangler"),
  ]) {
    if (existsSync(c)) return c;
  }
  return "wrangler"; // PATH exec; spawn failure below carries the hint
}

// Split out so the Bun.spawn call-site type (stdout: ReadableStream via
// the "pipe" literal) is preserved by inference; annotating
// ReturnType<typeof Bun.spawn> widens stdout to number|ReadableStream.
function spawnGateWrangler(bin: string, args: string[], cwd: string) {
  try {
    return Bun.spawn([bin, ...args], {
      cwd,
      stdout: "pipe",
      stderr: "pipe",
      env: {
        ...process.env,
        WRANGLER_HIDE_BANNER: "true",
        WRANGLER_SEND_METRICS: "false",
      },
    });
  } catch (e) {
    throw Error(
      `D1 gate: wrangler spawn failed (${bin}): ${String(e).slice(0, 160)} — run bun install or put wrangler on PATH`,
    );
  }
}

async function runGateSpawn(
  bin: string,
  args: string[],
  cwd: string,
): Promise<{ code: number; out: string; err: string }> {
  const proc = spawnGateWrangler(bin, args, cwd);
  const [out, err] = await Promise.all([
    new Response(proc.stdout).text(),
    new Response(proc.stderr).text(),
  ]);
  const code = await proc.exited;
  return { code, out, err };
}

async function runD1Gate(
  project: ProjectConfig,
  d1Env: string,
  dryRun: boolean,
): Promise<void> {
  const tag = `${project.color}[${project.id}:d1]${RESET}`;
  const cwd = join(ROOT_DIR, project.cwd);
  if (!existsSync(cwd)) {
    console.log(`${tag} ${DIM}no checkout dir; skipping D1 gate${RESET}`);
    return;
  }
  const layout = discoverWranglerD1(cwd);
  if (!layout) return; // no wrangler config: nothing to gate
  const { bindings, envArgs } = resolveGateBindings(layout, d1Env);
  if (!bindings.length) {
    console.log(`${tag} ${DIM}no D1 migrations configured; skipping${RESET}`);
    return;
  }
  const bin = resolveGateWrangler(cwd);
  const envLabel = envArgs.length ? envArgs.join(" ") : "top-level";
  for (const b of bindings) {
    const migDir = join(cwd, b.migrationsDir);
    if (!existsSync(migDir))
      throw Error(
        `D1 gate: ${project.cwd}/${b.migrationsDir} missing for database ${b.database}`,
      );
    const files = listMigrationFiles(migDir);
    if (!files.length) {
      console.log(`${tag} ${DIM}${b.database}: no *.sql in ${b.migrationsDir}; skipping${RESET}`);
      continue;
    }
    if (!dryRun) {
      const apply = await runGateSpawn(bin, buildD1ApplyArgs(b.database, envArgs, layout.file), cwd);
      if (apply.code !== 0)
        throw Error(
          `D1 gate: migrations apply failed for ${b.database} (${envLabel}): ${(apply.err || apply.out).slice(-500)}`,
        );
      console.log(`${tag} apply ${b.database} (${envLabel}): ok`);
    }
    const q = await runGateSpawn(bin, buildJournalArgs(b.database, b.migrationsTable, envArgs, layout.file), cwd);
    if (q.code !== 0)
      throw Error(
        `D1 gate: journal query failed for ${b.database} (${envLabel}): ${(q.err || q.out).slice(-500)}`,
      );
    const applied = parseJournalNames(q.out);
    const pending = findPendingMigrations(files, applied);
    const orphans = applied.filter((a) => !files.includes(a));
    if (orphans.length)
      console.log(
        `${tag} ${YELLOW}WARN journal lists ${orphans.length} migration(s) with no file: ${orphans.join(", ")}${RESET}`,
      );
    if (pending.length)
      throw Error(
        `D1 MIGRATION DRIFT on ${b.database} (${envLabel}): journal is missing ${pending.length} file(s): ${pending.join(", ")} (applied ${applied.length}/${files.length})`,
      );
    console.log(
      `${tag} ${GREEN}journal ok: ${applied.length}/${files.length} applied (${envLabel})${RESET}`,
    );
  }
}

// ============================================================================
// Parallel Execution & Log Streamer
// ============================================================================
interface ExecutionResult {
  project: ProjectConfig;
  status: "success" | "failed" | "skipped";
  durationSeconds: number;
  exitCode: number;
  errorLog?: string;
}

// Stream child process output line-by-line with real-time colored prefix
async function streamProcessOutput(
  stream: ReadableStream,
  prefix: string,
  logCollector: string[]
): Promise<void> {
  const reader = stream.getReader();
  const decoder = new TextDecoder();
  let buffer = "";

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    const lines = buffer.split("\n");
    buffer = lines.pop() ?? "";

    for (const line of lines) {
      logCollector.push(line);
      console.log(`${prefix} ${line}`);
    }
  }

  if (buffer.trim().length > 0) {
    logCollector.push(buffer);
    console.log(`${prefix} ${buffer}`);
  }
}

// Active child processes for clean SIGINT / SIGTERM cancellation
const activeProcesses = new Set<ReturnType<typeof Bun.spawn>>();

process.on("SIGINT", () => {
  console.log(`\n${RED}${BOLD}Deployment interrupted. Terminating child processes...${RESET}`);
  for (const proc of activeProcesses) {
    try {
      proc.kill("SIGTERM");
    } catch {}
  }
  process.exit(130);
});

async function runProjectDeployment(
  project: ProjectConfig,
  options: CliOptions
): Promise<ExecutionResult> {
  const tag = `${project.color}[${project.id}]${RESET}`;
  const command = options.dryRun
    ? project.getDryRunCmd({ sfOrg: options.sfOrg })
    : project.getDeployCmd({ sfOrg: options.sfOrg });

  console.log(`${tag} ${BOLD}Starting deployment in ${project.cwd}...${RESET}`);
  console.log(`${tag} ${DIM}$ ${command}${RESET}`);

  const startTime = performance.now();
  const logs: string[] = [];

  // R1 D1 migration gate (live: apply + journal check; dry-run: journal
  // check only). A drift failure fails the project BEFORE any deploy.
  try {
    await runD1Gate(project, options.d1Env, options.dryRun);
  } catch (err: any) {
    const durationSeconds = Number(((performance.now() - startTime) / 1000).toFixed(2));
    console.log(
      `${tag} ${RED}${BOLD}✖ D1 migration gate FAILED: ${err?.message || err}${RESET}`
    );
    return {
      project,
      status: "failed",
      durationSeconds,
      exitCode: 1,
      errorLog: String(err?.message || err),
    };
  }

  try {
    const proc = Bun.spawn(["bash", "-c", command], {
      cwd: join(ROOT_DIR, project.cwd),
      env: {
        ...process.env,
        FORCE_COLOR: "1",
      },
      stdout: "pipe",
      stderr: "pipe",
    });

    activeProcesses.add(proc);

    await Promise.all([
      streamProcessOutput(proc.stdout, tag, logs),
      streamProcessOutput(proc.stderr, `${RED}${tag}${RESET}`, logs),
    ]);

    const exitCode = await proc.exited;
    activeProcesses.delete(proc);

    const durationSeconds = Number(((performance.now() - startTime) / 1000).toFixed(2));

    if (exitCode === 0) {
      console.log(`${tag} ${GREEN}${BOLD}✔ Successfully completed in ${durationSeconds}s${RESET}`);
      return {
        project,
        status: "success",
        durationSeconds,
        exitCode: 0,
      };
    } else {
      console.log(
        `${tag} ${RED}${BOLD}✖ Deployment failed with exit code ${exitCode} after ${durationSeconds}s${RESET}`
      );
      return {
        project,
        status: "failed",
        durationSeconds,
        exitCode,
        errorLog: logs.slice(-25).join("\n"),
      };
    }
  } catch (err: any) {
    const durationSeconds = Number(((performance.now() - startTime) / 1000).toFixed(2));
    console.log(`${tag} ${RED}${BOLD}✖ Failed to start process: ${err?.message || err}${RESET}`);
    return {
      project,
      status: "failed",
      durationSeconds,
      exitCode: 1,
      errorLog: String(err),
    };
  }
}

// Concurrency pool runner
async function runParallelPool<T, R>(
  items: T[],
  limit: number,
  fn: (item: T) => Promise<R>
): Promise<R[]> {
  if (limit <= 0 || limit >= items.length) {
    return Promise.all(items.map((item) => fn(item)));
  }

  const results: R[] = new Array(items.length);
  let currentIndex = 0;

  const workers = Array.from({ length: Math.min(limit, items.length) }, async () => {
    while (currentIndex < items.length) {
      const idx = currentIndex++;
      results[idx] = await fn(items[idx]);
    }
  });

  await Promise.all(workers);
  return results;
}

// ============================================================================
// Summary Presentation
// ============================================================================
function printSummary(results: ExecutionResult[], totalDurationSeconds: number) {
  console.log("\n" + "=".repeat(78));
  console.log(`${BOLD}               PARALLEL DEPLOYMENT SUMMARY (BUN RUNTIME)             ${RESET}`);
  console.log("=".repeat(78));

  const pad = (str: string, len: number) => (str + " ".repeat(len)).slice(0, len);

  console.log(
    `${BOLD}${pad("Project", 26)} ${pad("Directory", 26)} ${pad("Time", 10)} ${pad("Status", 12)}${RESET}`
  );
  console.log("-".repeat(78));

  let successCount = 0;
  let failedCount = 0;

  for (const res of results) {
    let statusFormatted = "";
    if (res.status === "success") {
      statusFormatted = `${GREEN}${BOLD}✔ SUCCESS${RESET}`;
      successCount++;
    } else if (res.status === "failed") {
      statusFormatted = `${RED}${BOLD}✖ FAILED${RESET}`;
      failedCount++;
    } else {
      statusFormatted = `${YELLOW}${BOLD}⚠ SKIPPED${RESET}`;
    }

    console.log(
      `${res.project.color}${pad(res.project.name, 26)}${RESET} ${pad(
        res.project.cwd,
        26
      )} ${pad(`${res.durationSeconds}s`, 10)} ${statusFormatted}`
    );
  }

  console.log("=".repeat(78));
  console.log(
    `${BOLD}Total Wall Time:${RESET} ${totalDurationSeconds}s | ` +
      `${GREEN}${BOLD}${successCount} succeeded${RESET}, ` +
      `${failedCount > 0 ? RED : DIM}${BOLD}${failedCount} failed${RESET}`
  );
  console.log("=".repeat(78) + "\n");

  if (failedCount > 0) {
    console.log(`${RED}${BOLD}Failure Details:${RESET}`);
    for (const res of results) {
      if (res.status === "failed") {
        console.log(`\n${RED}${BOLD}● ${res.project.name} (${res.project.cwd})${RESET}`);
        if (res.errorLog) {
          console.log(`${DIM}${res.errorLog}${RESET}`);
        }
      }
    }
  }
}

// ============================================================================
// Main Entrypoint
// ============================================================================
async function main() {
  ensureEnvironment();
  const options = parseArgs(Bun.argv.slice(2));

  if (options.help) {
    printHelp();
    process.exit(0);
  }

  if (options.list) {
    console.log(`\n${BOLD}Available Projects:${RESET}\n`);
    for (const p of PROJECTS) {
      console.log(
        `  ${p.color}${p.id.padEnd(16)}${RESET} ${DIM}[${p.category.toUpperCase()}]${RESET} ` +
          `${p.name} (${p.cwd})`
      );
    }
    console.log("");
    process.exit(0);
  }

  // Filter projects based on CLI options
  let targetProjects: ProjectConfig[] = [];

  if (options.mode === "custom") {
    targetProjects = PROJECTS.filter((p) =>
      options.only.some((target) => p.id === target || p.aliases.includes(target))
    );
  } else if (options.mode === "all") {
    targetProjects = [...PROJECTS];
  } else if (options.mode === "changed") {
    console.log(`${CYAN}Checking git status across project repositories...${RESET}`);
    const checkPromises = PROJECTS.map(async (p) => ({
      project: p,
      changed: await hasGitChanges(p),
    }));
    const statuses = await Promise.all(checkPromises);
    targetProjects = statuses.filter((s) => s.changed).map((s) => s.project);

    if (targetProjects.length === 0) {
      console.log(
        `${GREEN}${BOLD}✔ No projects have uncommitted git changes. Nothing to deploy!${RESET}`
      );
      process.exit(0);
    }
  } else {
    // Default: core projects
    targetProjects = PROJECTS.filter((p) => p.category === "core");
  }

  // Apply --skip filter if specified
  if (options.skip.length > 0) {
    targetProjects = targetProjects.filter(
      (p) => !options.skip.some((s) => p.id === s || p.aliases.includes(s))
    );
  }

  if (targetProjects.length === 0) {
    console.error(
      `${RED}Error: No matching projects found to deploy. Use --list to see available projects.${RESET}`
    );
    process.exit(1);
  }

  // Observability billing preflight (Oct 2026: ~5M events/mo overage):
  // refuse to deploy any target whose wrangler config would re-enable
  // automatic invocation logs or traces.
  {
    const cwds = [...new Set(targetProjects.map((p) => p.cwd))];
    const { files, violations } = checkObservability(ROOT_DIR, cwds);
    if (violations.length > 0) {
      for (const v of violations) {
        console.error(`${RED}observability guard: ${v.file} [${v.block}]: ${v.message}${RESET}`);
      }
      console.error(
        `${RED}Error: refusing to deploy with observability billing violations ` +
          `(run \`bun run check:observability\` for details).${RESET}`
      );
      process.exit(1);
    }
    console.log(`${GREEN}observability guard passed (${files.length} configs in deploy scope)${RESET}`);
  }

  // Header Banner
  console.log("\n" + "=".repeat(78));
  console.log(`${BOLD}${CYAN}  ⚡ TUBOT PARALLEL DEPLOYMENT RUNNER (BUN) ⚡${RESET}`);
  console.log("=".repeat(78));
  console.log(`${BOLD}Mode:${RESET}          ${options.dryRun ? `${YELLOW}DRY RUN (Validation only)${RESET}` : `${GREEN}LIVE PRODUCTION DEPLOY${RESET}`}`);
  console.log(`${BOLD}Concurrency:${RESET}   ${options.concurrency === 0 ? "Unlimited (All in parallel)" : `${options.concurrency} concurrent workers`}`);
  console.log(`${BOLD}Target Org:${RESET}    ${options.sfOrg}`);
  console.log(`${BOLD}D1 Env:${RESET}       ${options.d1Env} ${DIM}(migration gate; workers without this env block gate top-level)${RESET}`);
  console.log(`${BOLD}Projects (${targetProjects.length}):${RESET} ${targetProjects.map((p) => `${p.color}${p.id}${RESET}`).join(", ")}`);
  console.log("=".repeat(78) + "\n");

  const overallStartTime = performance.now();

  const results = await runParallelPool(targetProjects, options.concurrency, (project) =>
    runProjectDeployment(project, options)
  );

  const totalDuration = Number(((performance.now() - overallStartTime) / 1000).toFixed(2));

  printSummary(results, totalDuration);

  const hasFailures = results.some((r) => r.status === "failed");
  process.exit(hasFailures ? 1 : 0);
}

// import.meta.main-guarded so unit tests can import the R1 gate helpers
// without launching a deploy.
if (import.meta.main) {
  main().catch((err) => {
    console.error(`${RED}${BOLD}Fatal execution error:${RESET}`, err);
    process.exit(1);
  });
}
