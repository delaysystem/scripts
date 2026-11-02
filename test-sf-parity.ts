import { readFileSync, existsSync } from "fs";
import { join } from "path";
import {
  getSalesforceAuth,
  getLiveFlowActions,
  executeLiveAction,
  SfEngineTester,
} from "../tubot-sf-parser/src/testing/sf-engine-tester";

async function runParitySuite() {
  console.log("===============================================================================");
  console.log("Salesforce Real Engine Parity & Verification Harness");
  console.log("===============================================================================\n");

  const orgsToTest = [
    {
      alias: "test1empty",
      agentPath: "tubot-sf-app/retrieved_orgs/test1empty/genAiPlannerBundles/CoolAgent_v1/agentScript/CoolAgent_v1_definition.agent",
      agentName: "CoolAgent",
    },
    {
      alias: "test2",
      agentPath: "tubot-sf-app/retrieved_orgs/test2/genAiPlannerBundles/Test_v1/agentScript/Test_v1_definition.agent",
      agentName: "Test_v1",
    },
  ];

  for (const target of orgsToTest) {
    console.log(`-------------------------------------------------------------------------------`);
    console.log(`Testing Live Salesforce Org: [${target.alias}] for Agent: [${target.agentName}]`);
    console.log(`-------------------------------------------------------------------------------\n`);

    try {
      console.log(`1. Authenticating with org '${target.alias}' via CLI keychain...`);
      const auth = getSalesforceAuth(target.alias);
      console.log(`   Connected to Org ID: ${auth.orgId}`);
      console.log(`   Instance URL: ${auth.instanceUrl}\n`);

      const fullAgentPath = join(process.cwd(), target.agentPath);
      if (!existsSync(fullAgentPath)) {
        console.error(`   ❌ Agent file not found at ${fullAgentPath}`);
        continue;
      }

      const scriptContent = readFileSync(fullAgentPath, "utf-8");
      const tester = new SfEngineTester(auth);

      console.log(`2. Running end-to-end parity test and CEL gate evaluation...`);
      const report = await tester.runParityTest(scriptContent, target.agentName);

      console.log(`   Agent Name: ${report.agentName}`);
      console.log(`   CEL Evaluation Latency: ${report.celLatencyUs} µs`);
      console.log(`   Parity Status: ${report.paritySuccess ? "✅ PERFECT MATCH (100% PARITY)" : "⚠️ DISCREPANCY"}`);
      console.log(`   Summary: ${report.summary}\n`);

      console.log(`3. Gate Evaluation Scenarios:`);
      for (const sc of report.scenarios) {
        console.log(`   Scenario: "${sc.name}" (context: ${JSON.stringify(sc.context.variables)})`);
        for (const g of sc.gates) {
          const statusIcon = g.isAllowed ? "🟢 ALLOWED" : "🔴 BLOCKED";
          console.log(`      -> @subagent.${g.targetTopic.padEnd(28)}: ${statusIcon} [CEL: ${g.conditionCel}]`);
        }
      }
      console.log("");

      console.log(`4. Live Salesforce Flow Actions Cross-Check (${report.liveActionChecks.length} actions):`);
      for (const act of report.liveActionChecks) {
        const icon = act.existsInOrg ? "✅" : "⚠️";
        console.log(`   ${icon} Action [${act.actionName}] -> Flow: ${act.flowApiName} (found in org: ${act.existsInOrg}, latency: ${act.liveLatencyMs}ms)`);
      }
      console.log("");

      // 5. Test Live Invocation of an action on Salesforce Engine
      const testAction = report.liveActionChecks.find(a => a.existsInOrg && a.flowApiName.includes("SendVerificationCode"));
      if (testAction) {
        console.log(`5. Testing live Flow action execution against Salesforce Engine (${testAction.flowApiName})...`);
        const invokeResult = await executeLiveAction(auth, testAction.flowApiName, {
          customerToVerify: "parity_test@agentforce.test",
        });
        console.log(`   Live Execution Status: ${invokeResult.success ? "✅ SUCCESS" : "ℹ️ ENGINE RESPONSE"}`);
        console.log(`   Salesforce Engine Latency: ${invokeResult.latencyMs} ms`);
        if (invokeResult.outputValues) {
          console.log(`   Output values:`, JSON.stringify(invokeResult.outputValues));
        }
        if (invokeResult.errors) {
          console.log(`   Engine details:`, JSON.stringify(invokeResult.errors));
        }
        console.log("");
      }

    } catch (err: any) {
      console.error(`❌ Parity test failed for ${target.alias}:`, err.message);
    }
  }

  console.log("===============================================================================");
  console.log("PARITY TESTING COMPLETE");
  console.log("===============================================================================");
}

runParitySuite().catch(err => {
  console.error("Fatal error:", err);
  process.exit(1);
});
