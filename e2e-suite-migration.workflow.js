export default async function workflow(host) {
  const ROOT = "/home/saul/Music/tuff";
  const NOTMP = " Never write work products to /tmp or scratch dirs; all files live under " + ROOT + ".";
  const evidenceSchema = {
    type: "object",
    required: ["complete", "evidence", "unresolved"],
    properties: {
      complete: { type: "boolean" },
      evidence: { type: "array", items: { type: "string" } },
      unresolved: { type: "array", items: { type: "string" } }
    }
  };
  const implSchema = {
    type: "object",
    required: ["complete", "files_written", "evidence", "unresolved"],
    properties: {
      complete: { type: "boolean" },
      files_written: { type: "array", items: { type: "string" } },
      evidence: { type: "array", items: { type: "string" } },
      unresolved: { type: "array", items: { type: "string" } }
    }
  };
  function getData(result) {
    if (result === null || result.error_kind) return null;
    if (result.data && typeof result.data === "object") return result.data;
    return null;
  }
  function strList(data, key) {
    if (!data || !Array.isArray(data[key])) return [];
    return data[key].filter(function (x) { return Boolean(x); });
  }
  function compact(result, scope) {
    const data = getData(result);
    const evidence = strList(data, "evidence");
    const declared = strList(data, "unresolved");
    const files = strList(data, "files_written");
    const complete = data !== null && data.complete === true && evidence.length > 0 && declared.length === 0;
    const ref = result && result.ref ? result.ref : null;
    const text = result && result.text ? result.text : null;
    return {
      scope: scope, ref: ref, text: text, complete: complete, evidence: evidence, files_written: files,
      unresolved: complete ? [] : (declared.length ? declared : [scope + ": missing complete result"])
    };
  }
  function refsOf(list) {
    return list.map(function (r) { return r.ref; }).filter(Boolean).join(" ");
  }

  log("audit batch");
  const audits = await host.parallel([
    { label: "audit-journey", schema: evidenceSchema, input: "READ-ONLY audit in " + ROOT + ". Do not write any files. Read fully every file body you cite (search output alone is not evidence): .local-e2e/phase1-teardown.sh, phase1-verify.sh, phase2-install.ts, phase3-setup.ts, phase4-live.ts, phase4-ui.ts, phase5-proxy-agent.ts, phase5-proxy-agent-test1empty.ts, phase5-retest-test1empty.ts, phase6-handoff-e2e.ts, phase6-proxy-gap.ts, phase6-sf-shots.ts, phase7-clone.ts, phase7-clone-ui.ts, phase7-latch-test2.ts, phase7-t2-agentbind.ts, phase7-t2-bind.ts, phase7-register-test2.ts, phase7-inspect-test2.ts, phase7-clone-perms.ts, phase7-clone-closure.ts. For EVERY sf CLI call, fetch-to-API call, wrangler call, and Apex execution, classify JOURNEY (user-visible tubot-sf-app behavior: install package, setup, activate, clone/replace deployment, chat - must become Patchright UI clicks) vs SCAFFOLDING (SF login/frontdoor, Panel staging account/test-login, package version lookup, seeding - may stay CLI/API). Return complete/evidence/unresolved; evidence = per-file classification lines." },
    { label: "audit-harness", schema: evidenceSchema, input: "READ-ONLY audit in " + ROOT + ". Do not write any files. Read fully: .local-e2e/setup-harness.ts, .local-e2e/activation-ui.ts, .local-e2e/final-tests-runner.ts, .local-e2e/final-tests-scenarios.ts, and the test-login endpoint section of tubot-new-panel/worker/index.ts (search for test-login first). Report: (1) harness consolidation plan - what moves into tubot-sf-app/e2e/harness/ (login, video, shotter, LWC helpers), (2) Panel staging login scaffolding approach (test-login endpoint usage, cookies), (3) exact patchright import path used, (4) video recording approach per script. Return complete/evidence/unresolved." },
    { label: "audit-coral-video", schema: evidenceSchema, input: "READ-ONLY audit in " + ROOT + ". Do not write any files. Read fully the Coral/agent portions of .local-e2e/phase5-proxy-agent.ts, phase6-handoff-e2e.ts, retest-agent-probe.ts, retest-agent-snapshot.ts, retest-real-turn.ts; check ffmpeg on PATH; list existing recorded .webm video outputs under .local-e2e/shots-*/video/. Report: (1) CLI SURVEY for agent-agnostic detection: find which CLI calls (sf data/metadata queries or repo CLIs) detect which AI agent exists in an org and enumerate its actions/topics - inspect real metadata or code; detection is scaffolding, journeys stay UI. (2) coral stage design - agent-agnostic and org-agnostic: CLI-detected action list, then AFTER the UI clone/replace stages the LAST stage tests EACH detected action individually (one focused conversation per action) with per-action verdict + per-turn latency, clean skip when the org has no agent; (3) video stitch plan to produce ONE normal-path.webm and ONE clone-path.webm (single continuous Patchright context preferred, ffmpeg concat fallback); (4) satisfaction verdict metrics (error strings, replies under 10s, stage gates). Return complete/evidence/unresolved." }
  ]);
  const auditReports = audits.map(function (r, i) { return compact(r, "audit-" + i); });

  log("synthesis");
  const synthesis = await host.agent({ label: "synthesis", schema: evidenceSchema,
    input: "Synthesize these audit results into ONE build spec (use refs for full data: " + refsOf(auditReports) + "). Spec must define: (a) directory layout under " + ROOT + "/tubot-sf-app/e2e/ (harness/, scaffolding/, stages/, videos/), (b) ordered stage list with source-file mapping covering install, panel-connect, setup/activate, replace-deployment, clone-deployment, live-conversation, proxy-agent, handoff, then coral-agent LAST (agent-agnostic: CLI-detected actions, each tested individually after UI clone/replace), (c) journey-vs-scaffolding line table (CLI agent/action detection = scaffolding), (d) env contract (org alias CLI arg, DEPLOYMENT_MATCH/CHANNEL_MATCH/AGENT_MATCH regexes, staging URLs, zero hardcoded org/channel IDs), (e) runner CLI (run.ts ORG [--path normal|clone|both] [--list-stages]), per-stage JSON verdicts, SATISFACTION.md rules. Keep custom data compact. Return complete/evidence/unresolved." });
  const synReport = compact(synthesis, "synthesis");
  const priorRefs = refsOf(auditReports) + " " + (synReport.ref || "");

  log("impl-1 scaffold");
  const impl1 = await host.agent({ label: "impl-scaffold", schema: implSchema,
    input: "Implement scaffold per build spec refs: " + priorRefs + ". Root " + ROOT + "." + NOTMP + " You are the ONLY writer running; shared checkout. Create tubot-sf-app/e2e/{harness,scaffolding,stages,videos}/ plus run.ts skeleton with --path/--list-stages and a stage interface (setup/run/verdict/teardown, per-stage JSON verdict). Write PHILOSOPHY.md (UI-only tubot-sf-app journeys; CLI/API scaffolding-only; org-agnostic; zero manual setup; real-human simulation; fail loud with video timestamp+screenshot+UI text, fix root cause, never hidden remediation). Port .local-e2e/setup-harness.ts into harness/ (split login/video/lwc helpers, keep sf frontdoor login + panel test-login as scaffolding). Put version lookup + account creation in scaffolding/. Use bun only, absolute paths, read-before-edit, no commits. Verify touched files parse. Return complete/files_written/evidence/unresolved." });

  log("impl-2 early stages");
  const impl2 = await host.agent({ label: "impl-early", schema: implSchema,
    input: "Implement EARLY stages per spec refs: " + priorRefs + " plus scaffold ref " + (impl1 && impl1.ref ? impl1.ref : "none") + ". Root " + ROOT + "." + NOTMP + " ONLY writer running. In tubot-sf-app/e2e/stages/ port UI journeys (hardened selectors + fallbacks, bounded retries, screenshot+transcript+timing evidence, per-stage verdict JSON): install (from .local-e2e/phase2-install.ts, browser install UI; version lookup stays scaffolding), panel-connect (user-visible connect clicks; test-login/account creation stays scaffolding), setup-activate (from phase3-setup.ts), replace-deployment (normal path; from phase3/activation flows). No sf/API/Apex for journey behavior. Reuse e2e/harness + e2e/scaffolding from impl-1 (read those files first). bun only, absolute paths, no commits. Verify files parse. Return complete/files_written/evidence/unresolved." });

  log("impl-3 late stages");
  const impl3 = await host.agent({ label: "impl-late", schema: implSchema,
    input: "Implement LATE stages per spec refs: " + priorRefs + " plus scaffold ref " + (impl1 && impl1.ref ? impl1.ref : "none") + " and early-stages ref " + (impl2 && impl2.ref ? impl2.ref : "none") + ". Root " + ROOT + "." + NOTMP + " ONLY writer running. In tubot-sf-app/e2e/stages/ port UI journeys (same hardening/evidence/verdict standards): clone-deployment (from .local-e2e/phase7-clone-ui.ts + journey parts of phase7-clone.ts), live-conversation (from phase4-ui.ts journey parts, real chat widget), proxy-agent (from phase5-proxy-agent.ts journey parts), handoff (from phase6-handoff-e2e.ts journey parts, UI-observable asserts only). No sf/API/Apex for journey behavior; replace SOQL/D1 blind checks with UI read-back assertions. Reuse e2e/harness + scaffolding. bun only, absolute paths, no commits. Verify files parse. Return complete/files_written/evidence/unresolved." });

  log("impl-4 coral runner cutover");
  const impl4 = await host.agent({ label: "impl-coral-runner", schema: implSchema,
    input: "Finish suite per spec refs: " + priorRefs + " plus refs " + (impl1 && impl1.ref ? impl1.ref : "none") + " " + (impl2 && impl2.ref ? impl2.ref : "none") + " " + (impl3 && impl3.ref ? impl3.ref : "none") + ". Root " + ROOT + "." + NOTMP + " ONLY writer running. (1) coral-agent stage in tubot-sf-app/e2e/stages/, running LAST after the UI clone/replace stages: agent-agnostic AND org-agnostic - detect which agent exists + enumerate its actions via CLI in scaffolding (per audit survey), then test EACH detected action individually (one focused conversation per action, per-action verdict + latency), clean skip when the org has no agent. (2) Fully wire tubot-sf-app/e2e/run.ts: one-shot ORG [--path normal|clone|both], ordered stages per path, continuous video context per path, ffmpeg stitch fallback into videos/normal-path.webm + videos/clone-path.webm, per-stage verdicts + SATISFACTION.md (PASS only if zero error strings, all replies under 10s, all stages green). (3) Cutover: move superseded .local-e2e phase scripts to .local-e2e/legacy/ (keep logs/shots), update docs pointers. bun only, absolute paths, no commits. Verify files parse. Return complete/files_written/evidence/unresolved." });

  log("verify");
  const verify = await host.agent({ label: "verify", schema: evidenceSchema,
    input: "STATIC verification only in " + ROOT + " (no org-mutating runs, no commits)." + NOTMP + " Refs for context: " + priorRefs + " " + (impl4 && impl4.ref ? impl4.ref : "") + ". Checks: (1) grep audit: no sf/wrangler/Apex/direct-API usage under tubot-sf-app/e2e/stages/ (scaffolding/ + harness login + coral CLI-detection exempt) - report exact violations or clean; (2) no hardcoded org/channel/agent IDs in e2e/ except tests/fixtures - report hits; (3) run list-stages and help flags of tubot-sf-app/e2e/run.ts with bun from " + ROOT + " - report output/exit codes; (4) parse-check every new .ts file; (5) confirm PHILOSOPHY.md + legacy move + ffmpeg presence. Do NOT run a live org journey. Report the exact live-run command for the user. Return complete/evidence/unresolved; unresolved must list anything failing plus live org run not attempted." });
  const verifyReport = compact(verify, "verify");

  const implReports = [compact(impl1, "impl-scaffold"), compact(impl2, "impl-early"), compact(impl3, "impl-late"), compact(impl4, "impl-coral-runner")];
  const all = auditReports.concat([synReport], implReports, [verifyReport]);
  const unresolved = [];
  const fileList = [];
  const evList = [];
  all.forEach(function (r) {
    r.unresolved.forEach(function (u) { unresolved.push(u); });
    r.files_written.forEach(function (f) { fileList.push(f); });
    r.evidence.forEach(function (v) { evList.push({ source: r.scope, ref: r.ref, value: v }); });
  });
  const status = unresolved.length ? "partial" : "complete";
  const summary = JSON.stringify({ status: status, unresolved: unresolved, files: fileList.length });
  return { status: status, unresolved: unresolved, refs: refsOf(all), files_written: fileList, evidence: evList, summary: summary };
}
