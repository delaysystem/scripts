#!/usr/bin/env bun
/**
 * Observability billing guard (Oct 2026: ~5M events/mo ≈ $0.72 overage).
 *
 * Every deployable wrangler config must explicitly persist app logs only:
 *   - logs.invocation_logs === false (automatic per-request events off)
 *   - traces.enabled === false (spans bill since Oct 1 2026)
 * A missing observability block is a violation: new workers default to full
 * logging. Escape hatch for a file that is never deployed or has an approved
 * reason: a `observability-exception: <reason>` comment anywhere in the file.
 *
 * Usage: bun scripts/check-observability-guard.ts [--root <dir>] [subdir...]
 * Exit 0 when clean, 1 on any violation. Importable by deploy-all preflight.
 */
import { readdirSync, readFileSync, statSync } from "node:fs";
import { join, relative, resolve } from "node:path";

const SKIP_DIRS = new Set([
  "node_modules", "dist", "build", ".local-e2e", ".muse", ".wrangler",
  ".git", "agentscript-source-code",
]);

export type Violation = { file: string; block: string; message: string };

function stripJsonc(src: string): string {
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

function findConfigs(root: string, subdirs: string[]): string[] {
  const bases = subdirs.length ? subdirs.map((d) => join(root, d)) : [root];
  const found: string[] = [];
  const walk = (dir: string): void => {
    let entries: string[];
    try {
      entries = readdirSync(dir);
    } catch {
      return;
    }
    for (const entry of entries) {
      if (SKIP_DIRS.has(entry)) continue;
      const full = join(dir, entry);
      let st;
      try {
        st = statSync(full);
      } catch {
        continue;
      }
      if (st.isDirectory()) {
        walk(full);
        continue;
      }
      if (!/^wrangler(\..+)?\.jsonc$/.test(entry)) continue;
      if (entry.startsWith("wrangler.e2e.")) continue; // ephemeral local e2e (wrangler dev only)
      found.push(full);
    }
  };
  for (const base of bases) {
    try {
      if (statSync(base).isDirectory()) walk(base);
    } catch {
      // missing subdir: nothing to guard
    }
  }
  return found.sort();
}

function blocksOf(cfg: any): Array<[string, any]> {
  const blocks: Array<[string, any]> = [];
  if (cfg && typeof cfg === "object") {
    if (cfg.observability !== undefined) blocks.push(["top", cfg.observability]);
    const envs = cfg.env;
    if (envs && typeof envs === "object") {
      for (const [name, envCfg] of Object.entries<any>(envs)) {
        if (envCfg && typeof envCfg === "object" && envCfg.observability !== undefined) {
          blocks.push([`env.${name}`, envCfg.observability]);
        }
      }
    }
  }
  return blocks;
}

export function checkObservability(
  root: string,
  subdirs: string[] = [],
): { files: string[]; violations: Violation[]; skipped: string[] } {
  const files = findConfigs(root, subdirs);
  const violations: Violation[] = [];
  const skipped: string[] = [];
  for (const file of files) {
    const rel = relative(root, file);
    const src = readFileSync(file, "utf8");
    if (src.includes("observability-exception:")) {
      skipped.push(rel);
      continue;
    }
    let cfg: any;
    try {
      cfg = JSON.parse(stripJsonc(src));
    } catch (err) {
      violations.push({ file: rel, block: "-", message: `unparseable JSONC: ${(err as Error).message}` });
      continue;
    }
    const blocks = blocksOf(cfg);
    if (blocks.length === 0) {
      violations.push({
        file: rel,
        block: "-",
        message: "missing observability block (platform defaults bill full logs)",
      });
      continue;
    }
    for (const [name, block] of blocks) {
      if (!block || typeof block !== "object") {
        violations.push({ file: rel, block: name, message: "observability block is not an object" });
        continue;
      }
      if (block.logs?.invocation_logs !== false) {
        violations.push({
          file: rel,
          block: name,
          message: "logs.invocation_logs must be false (automatic per-request events bill)",
        });
      }
      if (block.traces?.enabled !== false) {
        violations.push({
          file: rel,
          block: name,
          message: "traces.enabled must be explicitly false (spans bill since Oct 2026)",
        });
      }
    }
  }
  return { files: files.map((f) => relative(root, f)), violations, skipped };
}

function main(): void {
  const args = Bun.argv.slice(2);
  let root = resolve(import.meta.dir, "..");
  const subdirs: string[] = [];
  for (let i = 0; i < args.length; i++) {
    if (args[i] === "--root" && args[i + 1]) {
      root = resolve(args[++i]);
    } else {
      subdirs.push(args[i]);
    }
  }
  const { files, violations, skipped } = checkObservability(root, subdirs);
  for (const file of skipped) console.log(`SKIP ${file} (observability-exception)`);
  if (violations.length === 0) {
    console.log(`observability guard passed (${files.length} configs checked)`);
    return;
  }
  for (const v of violations) console.log(`VIOLATION ${v.file} [${v.block}]: ${v.message}`);
  console.log(`observability guard FAILED (${violations.length} violations in ${files.length} configs)`);
  process.exit(1);
}

if (import.meta.main) main();
