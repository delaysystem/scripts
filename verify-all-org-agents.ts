import { readdirSync, readFileSync, statSync, existsSync } from "fs";
import { join, basename } from "path";
import { translateToCel } from "../tubot-sf-parser/src/translator";
import { getCelService } from "../tubot-agentcode/src/index";
import type { AgentTranslationResult } from "../tubot-sf-parser/src/types";

interface AgentSourceFile {
  org: string;
  agentName: string;
  filePath: string;
  fileType: "agent_script" | "gen_ai_planner" | "bot_version";
}

function findAgentFiles(baseDir: string, orgName: string): AgentSourceFile[] {
  const results: AgentSourceFile[] = [];
  if (!existsSync(baseDir)) return results;

  function walk(currentDir: string) {
    const entries = readdirSync(currentDir);
    for (const entry of entries) {
      const fullPath = join(currentDir, entry);
      const stat = statSync(fullPath);
      if (stat.isDirectory()) {
        walk(fullPath);
      } else {
        if (entry.endsWith(".agent")) {
          const parentDir = basename(currentDir);
          const agentName = parentDir === "agentScript" ? basename(join(currentDir, "..")) : entry.replace(/\.agent$/, "");
          results.push({
            org: orgName,
            agentName,
            filePath: fullPath,
            fileType: "agent_script",
          });
        } else if (entry.endsWith(".genAiPlannerBundle")) {
          const agentName = entry.replace(/\.genAiPlannerBundle$/, "");
          results.push({
            org: orgName,
            agentName,
            filePath: fullPath,
            fileType: "gen_ai_planner",
          });
        } else if (entry.endsWith(".botVersion-meta.xml")) {
          const parentDir = basename(currentDir);
          results.push({
            org: orgName,
            agentName: parentDir,
            filePath: fullPath,
            fileType: "bot_version",
          });
        }
      }
    }
  }

  walk(baseDir);
  return results;
}

async function main() {
  console.log("===============================================================================");
  console.log("TuBot Salesforce Agent Parser & CEL Engine Verification");
  console.log("===============================================================================\n");

  const celService = await getCelService();
  console.log("✅ tubot-agentcode CEL service initialized with WebAssembly\n");

  const sources: AgentSourceFile[] = [
    ...findAgentFiles(
      join(process.cwd(), "tubot-sf-app/retrieved_orgs/test1empty"),
      "test1empty"
    ),
    ...findAgentFiles(
      join(process.cwd(), "tubot-sf-app/retrieved_orgs/test2"),
      "test2"
    ),
    ...findAgentFiles(
      join(process.cwd(), "scripts/retrieved_agents/unpackaged/aiAuthoringBundles"),
      "local_bundle"
    ),
  ];

  console.log(`Found ${sources.length} agent metadata files across orgs:\n`);
  for (const s of sources) {
    console.log(`  • [${s.org}] ${s.agentName} (${s.fileType}) -> ${basename(s.filePath)}`);
  }
  console.log("\n-------------------------------------------------------------------------------\n");

  let totalParsed = 0;
  let totalExpressions = 0;
  let totalCompiled = 0;
  let totalEvaluated = 0;
  let totalFailed = 0;

  const agentReports: Array<{
    org: string;
    agentName: string;
    format: string;
    topicsCount: number;
    variablesCount: number;
    expressionsCount: number;
    expressions: Array<{
      category: string;
      source: string;
      cel: string;
      valid: boolean;
      sampleEval?: any;
    }>;
  }> = [];

  for (const src of sources) {
    try {
      const rawContent = readFileSync(src.filePath, "utf-8");
      const translation = await translateToCel(rawContent, {
        validateWithAgentCode: true,
      });

      totalParsed++;
      const report = {
        org: src.org,
        agentName: translation.agentName || src.agentName,
        format: translation.format,
        topicsCount: translation.topics.length,
        variablesCount: Object.keys(translation.variables).length,
        expressionsCount: translation.allCelExpressions.length,
        expressions: [] as any[],
      };

      console.log(`🔍 [${src.org}] Parsing ${src.agentName} (${src.fileType})...`);
      console.log(`   Format: ${translation.format}`);
      console.log(`   Topics (${translation.topics.length}): ${translation.topics.map(t => t.name).join(", ") || "(none)"}`);
      console.log(`   Variables (${Object.keys(translation.variables).length}): ${Object.keys(translation.variables).join(", ") || "(none)"}`);
      console.log(`   CEL Expressions (${translation.allCelExpressions.length})`);

      for (const expr of translation.allCelExpressions) {
        totalExpressions++;
        const pre = celService.precompiler.precompile(expr.cel);
        if (pre.valid) {
          totalCompiled++;
        } else {
          totalFailed++;
          console.error(`   ❌ CEL Precompile Error on "${expr.cel}": ${pre.error}`);
        }

        // Test evaluations with representative contexts
        let sampleEval: any = undefined;
        try {
          const testContexts = [
            {
              variables: {
                isVerified: false,
                credit_score: 500,
                sentiment_score: 0.2,
                attempt_count: 3,
                channel: "web",
                stepCount: 1,
              },
              outputs: { isVerified: false },
              actions: {},
              system: { input_text: "Help me with my order" },
            },
            {
              variables: {
                isVerified: true,
                credit_score: 750,
                sentiment_score: 0.9,
                attempt_count: 0,
                channel: "slack",
                stepCount: 5,
              },
              outputs: { isVerified: true },
              actions: {},
              system: { input_text: "Check my cases" },
            },
          ];

          for (const ctx of testContexts) {
            try {
              const res = celService.runner.eval(expr.cel, ctx);
              sampleEval = res;
              totalEvaluated++;
            } catch {}
          }
        } catch {}

        report.expressions.push({
          category: expr.category,
          source: expr.source,
          cel: expr.cel,
          valid: pre.valid,
          sampleEval,
        });

        console.log(`      • [${expr.category}] ${expr.source}  ==>  CEL: ${expr.cel} (valid: ${pre.valid})`);
      }

      agentReports.push(report);
      console.log("");
    } catch (err: any) {
      console.error(`❌ Failed to parse ${src.agentName}: ${err.message}\n`);
      totalFailed++;
    }
  }

  // Functional behavioral simulation: Test topic routing logic for CoolAgent & Test_v1
  console.log("-------------------------------------------------------------------------------");
  console.log("Functional Simulation: Agentforce Router & Topic Transition Verification");
  console.log("-------------------------------------------------------------------------------\n");

  const coolAgentDef = sources.find(s => s.agentName.includes("CoolAgent") && s.fileType === "agent_script");
  if (coolAgentDef) {
    const raw = readFileSync(coolAgentDef.filePath, "utf-8");
    const parsed = await translateToCel(raw);
    const routerTopic = parsed.topics.find(t => t.name === "agent_router");

    console.log(`Simulating CoolAgent Router Topic Gates:`);
    if (routerTopic) {
      console.log(`Router has ${routerTopic.transitionGates.length} transition gates:`);
      for (const gate of routerTopic.transitionGates) {
        console.log(`  -> Target: @subagent.${gate.targetTopic} | CEL: ${gate.condition}`);
      }

      // Scenario A: Unverified customer
      console.log("\nScenario A: Unverified Customer (variables.isVerified == false)");
      const unverifiedCtx = { variables: { isVerified: false } };
      for (const gate of routerTopic.transitionGates) {
        const evalRes = celService.runner.eval(gate.condition, unverifiedCtx);
        const allowed = Boolean(evalRes && typeof evalRes === "object" && "value" in evalRes ? evalRes.value : evalRes);
        console.log(`   Gate to [${gate.targetTopic}]: ${allowed ? "✅ ACTIVE (Allowed)" : "⛔ LOCKED (Blocked)"}`);
      }

      // Scenario B: Verified customer
      console.log("\nScenario B: Verified Customer (variables.isVerified == true)");
      const verifiedCtx = { variables: { isVerified: true } };
      for (const gate of routerTopic.transitionGates) {
        const evalRes = celService.runner.eval(gate.condition, verifiedCtx);
        const allowed = Boolean(evalRes && typeof evalRes === "object" && "value" in evalRes ? evalRes.value : evalRes);
        console.log(`   Gate to [${gate.targetTopic}]: ${allowed ? "✅ ACTIVE (Allowed)" : "⛔ LOCKED (Blocked)"}`);
      }
    }
  }

  console.log("\n===============================================================================");
  console.log("SUMMARY OF EXECUTION:");
  console.log(`Total Agent Metadata Files Parsed: ${totalParsed} / ${sources.length}`);
  console.log(`Total Google CEL Expressions Generated: ${totalExpressions}`);
  console.log(`Total Precompiled Successfully in AgentCode: ${totalCompiled}`);
  console.log(`Total Evaluated in CEL Interpreter: ${totalEvaluated}`);
  console.log(`Total Failures: ${totalFailed}`);
  console.log("===============================================================================");
}

main().catch(err => {
  console.error("Verification script failed:", err);
  process.exit(1);
});
