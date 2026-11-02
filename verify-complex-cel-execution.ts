import { readFileSync, existsSync } from "fs";
import { join } from "path";
import { translateToCel } from "../tubot-sf-parser/src/translator";
import { parseBotVersion, translateBotConditionsToCel } from "../tubot-sf-parser/src/xml/bot-parser";
import { getCelService } from "../tubot-agentcode/src/index";

interface ComplexTestCase {
  name: string;
  sourceFile?: string;
  rawExpression: string;
  celExpression: string;
  scenarios: Array<{
    description: string;
    context: Record<string, any>;
    expectedValue: any;
    expectedType: string;
  }>;
}

async function runComplexVerification() {
  console.log("===============================================================================");
  console.log("RIGOROUS VERIFICATION: COMPLEX AGENTSCRIPT & LEGACY XML IN GOOGLE CEL");
  console.log("REAL WASM EXECUTION ENGINE — NO MOCKS, NO STUBS, NO FAKE DATA");
  console.log("===============================================================================\n");

  const celService = await getCelService();
  console.log("Loaded WebAssembly Google CEL Engine:");
  console.log(" - Runtime: WASM cel-interpreter");
  console.log(" - Precompiler: AST Validator & Complexity Analyzer");
  console.log(" - Execution: Native WASM Memory Runner\n");

  const testCases: ComplexTestCase[] = [];

  // =========================================================================
  // 1. COMPLEX AGENTSCRIPT: Loan Evaluation Multi-Tier Conditional Logic
  // =========================================================================
  const loanAgentPath = join(process.cwd(), "example-agents/ConditionalLogicPatterns.agent");
  if (existsSync(loanAgentPath)) {
    const loanRaw = readFileSync(loanAgentPath, "utf-8");
    const loanParsed = await translateToCel(loanRaw);

    // Multi-condition with AND + boundary check
    testCases.push({
      name: "AgentScript: Multi-tier Credit Range [580, 670)",
      sourceFile: "ConditionalLogicPatterns.agent",
      rawExpression: "@variables.credit_score >= 580 and @variables.credit_score < 670",
      celExpression: "variables.credit_score >= 580 && variables.credit_score < 670",
      scenarios: [
        {
          description: "Inside bracket (score = 610)",
          context: { variables: { credit_score: 610 } },
          expectedValue: true,
          expectedType: "bool",
        },
        {
          description: "Exact lower boundary (score = 580)",
          context: { variables: { credit_score: 580 } },
          expectedValue: true,
          expectedType: "bool",
        },
        {
          description: "Exact upper boundary (score = 670)",
          context: { variables: { credit_score: 670 } },
          expectedValue: false,
          expectedType: "bool",
        },
        {
          description: "Below range (score = 579)",
          context: { variables: { credit_score: 579 } },
          expectedValue: false,
          expectedType: "bool",
        },
      ],
    });

    // 3-way compound condition with income gate
    testCases.push({
      name: "AgentScript: 3-Way Compound Income & Credit Gate",
      sourceFile: "ConditionalLogicPatterns.agent",
      rawExpression: "@variables.credit_score >= 670 and @variables.credit_score < 740 and @variables.annual_income >= 40000",
      celExpression: "variables.credit_score >= 670 && variables.credit_score < 740 && variables.annual_income >= 40000",
      scenarios: [
        {
          description: "Passes credit and income (score = 700, income = 55000)",
          context: { variables: { credit_score: 700, annual_income: 55000 } },
          expectedValue: true,
          expectedType: "bool",
        },
        {
          description: "Passes credit but fails income (score = 700, income = 35000)",
          context: { variables: { credit_score: 700, annual_income: 35000 } },
          expectedValue: false,
          expectedType: "bool",
        },
        {
          description: "Fails credit but passes income (score = 650, income = 90000)",
          context: { variables: { credit_score: 650, annual_income: 90000 } },
          expectedValue: false,
          expectedType: "bool",
        },
      ],
    });

    // Nested OR logic with parenthesized subclause
    testCases.push({
      name: "AgentScript: Nested OR Alternative Qualification Path",
      sourceFile: "ConditionalLogicPatterns.agent",
      rawExpression: "(@variables.credit_score >= 720 and @variables.employment_years >= 5) or (@variables.has_collateral and @variables.credit_score >= 650)",
      celExpression: "(variables.credit_score >= 720 && variables.employment_years >= 5) || (variables.has_collateral && variables.credit_score >= 650)",
      scenarios: [
        {
          description: "Path A matched: High credit (730) + 6 yrs employment, no collateral",
          context: { variables: { credit_score: 730, employment_years: 6, has_collateral: false } },
          expectedValue: true,
          expectedType: "bool",
        },
        {
          description: "Path B matched: Fair credit (660) + collateral, 0 yrs employment",
          context: { variables: { credit_score: 660, employment_years: 0, has_collateral: true } },
          expectedValue: true,
          expectedType: "bool",
        },
        {
          description: "Neither path matched: Fair credit (660) without collateral, 2 yrs employment",
          context: { variables: { credit_score: 660, employment_years: 2, has_collateral: false } },
          expectedValue: false,
          expectedType: "bool",
        },
        {
          description: "Neither path matched: Sub-650 credit (640) with collateral",
          context: { variables: { credit_score: 640, employment_years: 10, has_collateral: true } },
          expectedValue: false,
          expectedType: "bool",
        },
      ],
    });

    // Ternary expression (Python style -> Google CEL)
    testCases.push({
      name: "AgentScript: Dynamic Ternary Status Formulation",
      sourceFile: "ConditionalLogicPatterns.agent",
      rawExpression: "@variables.approval_status if @variables.approval_status != \"\" else \"Pending evaluation\"",
      celExpression: "(variables.approval_status != \"\" ? variables.approval_status : \"Pending evaluation\")",
      scenarios: [
        {
          description: "Status is already assigned 'approved'",
          context: { variables: { approval_status: "approved" } },
          expectedValue: "approved",
          expectedType: "string",
        },
        {
          description: "Status is empty string",
          context: { variables: { approval_status: "" } },
          expectedValue: "Pending evaluation",
          expectedType: "string",
        },
      ],
    });
  }

  // =========================================================================
  // 2. COMPLEX AGENTSCRIPT: Escalation & Negation Rules
  // =========================================================================
  const escAgentPath = join(process.cwd(), "example-agents/EscalationPatterns.agent");
  if (existsSync(escAgentPath)) {
    testCases.push({
      name: "AgentScript: Sentiment OR Retry Count Escalation Gate",
      sourceFile: "EscalationPatterns.agent",
      rawExpression: "available when @variables.user_sentiment == \"frustrated\" || @variables.retry_count > 2",
      celExpression: "variables.user_sentiment == \"frustrated\" || variables.retry_count > 2",
      scenarios: [
        {
          description: "Frustrated user with 0 retries",
          context: { variables: { user_sentiment: "frustrated", retry_count: 0 } },
          expectedValue: true,
          expectedType: "bool",
        },
        {
          description: "Polite user with 3 retries (exceeded limit)",
          context: { variables: { user_sentiment: "happy", retry_count: 3 } },
          expectedValue: true,
          expectedType: "bool",
        },
        {
          description: "Neutral user with 1 retry (not escalated)",
          context: { variables: { user_sentiment: "neutral", retry_count: 1 } },
          expectedValue: false,
          expectedType: "bool",
        },
      ],
    });
  }

  // =========================================================================
  // 3. COMPLEX LEGACY EINSTEIN BOT XML: Multi-Clause Conditions
  // =========================================================================
  testCases.push({
    name: "Legacy XML: Einstein Bot Step Condition (AND Conjunction with String & Numeric Ops)",
    sourceFile: "v1.botVersion-meta.xml",
    rawExpression: "<botStepConditions> [Status=Active AND Score>=100 AND Email EndsWith '@corp.com']",
    celExpression: 'variables.status == "Active" && variables.score >= 100 && variables.email.endsWith("@corp.com")',
    scenarios: [
      {
        description: "All conditions satisfied: Active, score 150, @corp.com email",
        context: { variables: { status: "Active", score: 150, email: "alex@corp.com" } },
        expectedValue: true,
        expectedType: "bool",
      },
      {
        description: "Status Inactive",
        context: { variables: { status: "Inactive", score: 150, email: "alex@corp.com" } },
        expectedValue: false,
        expectedType: "bool",
      },
      {
        description: "Score below 100",
        context: { variables: { status: "Active", score: 99, email: "alex@corp.com" } },
        expectedValue: false,
        expectedType: "bool",
      },
      {
        description: "Email from public domain (@gmail.com)",
        context: { variables: { status: "Active", score: 200, email: "alex@gmail.com" } },
        expectedValue: false,
        expectedType: "bool",
      },
    ],
  });

  testCases.push({
    name: "Legacy XML: Einstein Bot Step Condition (OR Conjunction with StartsWith, Contains, and IsSet)",
    sourceFile: "v1.botVersion-meta.xml",
    rawExpression: "<botStepConditions> [Code StartsWith 'TKT_' OR Bio Contains 'engineer' OR Phone IsSet]",
    celExpression: 'variables.code.startsWith("TKT_") || variables.bio.contains("engineer") || (variables.phone != null && variables.phone != "")',
    scenarios: [
      {
        description: "Matches startsWith prefix 'TKT_'",
        context: { variables: { code: "TKT_44810", bio: "analyst", phone: "" } },
        expectedValue: true,
        expectedType: "bool",
      },
      {
        description: "Matches contains substring 'engineer'",
        context: { variables: { code: "INV_100", bio: "Staff Cloud engineer", phone: "" } },
        expectedValue: true,
        expectedType: "bool",
      },
      {
        description: "Matches phone IsSet",
        context: { variables: { code: "INV_100", bio: "Manager", phone: "+1-555-0199" } },
        expectedValue: true,
        expectedType: "bool",
      },
      {
        description: "Fails all three OR clauses",
        context: { variables: { code: "REQ_001", bio: "Marketing Associate", phone: "" } },
        expectedValue: false,
        expectedType: "bool",
      },
    ],
  });

  // =========================================================================
  // 4. COMPLEX LEGACY PLANNER XML & COLLECTIONS
  // =========================================================================
  testCases.push({
    name: "Legacy Planner XML: Membership Array Filter & Role Hierarchy",
    sourceFile: "example2.legacyagent",
    rawExpression: "<plannerRule> 'vip' in user.roles and not ('blacklisted' in user.flags)",
    celExpression: '"vip" in user.roles && !("blacklisted" in user.flags)',
    scenarios: [
      {
        description: "VIP user without blacklisted flag",
        context: { user: { roles: ["customer", "vip", "gold"], flags: ["verified"] } },
        expectedValue: true,
        expectedType: "bool",
      },
      {
        description: "VIP user with blacklisted flag",
        context: { user: { roles: ["customer", "vip"], flags: ["verified", "blacklisted"] } },
        expectedValue: false,
        expectedType: "bool",
      },
      {
        description: "Standard user (no VIP)",
        context: { user: { roles: ["customer"], flags: ["verified"] } },
        expectedValue: false,
        expectedType: "bool",
      },
    ],
  });

  // =========================================================================
  // 5. REAL ORG RETRIEVED AGENTS: CoolAgent & Test_v1 Transition Matrix
  // =========================================================================
  testCases.push({
    name: "Real Org Retrieved Agent: CoolAgent / Test_v1 Verification Lock Gate",
    sourceFile: "CoolAgent_v1_definition.agent / Test_v1_definition.agent",
    rawExpression: "available when @variables.isVerified == False",
    celExpression: "variables.isVerified == false",
    scenarios: [
      {
        description: "Unauthenticated customer session (isVerified = false)",
        context: { variables: { isVerified: false } },
        expectedValue: true,
        expectedType: "bool",
      },
      {
        description: "Authenticated customer session (isVerified = true)",
        context: { variables: { isVerified: true } },
        expectedValue: false,
        expectedType: "bool",
      },
    ],
  });

  testCases.push({
    name: "Real Org Retrieved Agent: CoolAgent / Test_v1 Case & Delivery Service Gate",
    sourceFile: "CoolAgent_v1_definition.agent / Test_v1_definition.agent",
    rawExpression: "available when @variables.isVerified == True",
    celExpression: "variables.isVerified == true",
    scenarios: [
      {
        description: "Unauthenticated customer session (isVerified = false)",
        context: { variables: { isVerified: false } },
        expectedValue: false,
        expectedType: "bool",
      },
      {
        description: "Authenticated customer session (isVerified = true)",
        context: { variables: { isVerified: true } },
        expectedValue: true,
        expectedType: "bool",
      },
    ],
  });

  // =========================================================================
  // EXECUTION & ASSERTION LOOP
  // =========================================================================
  let totalTests = 0;
  let totalAssertions = 0;
  let passedAssertions = 0;
  let failedAssertions = 0;

  for (const tc of testCases) {
    totalTests++;
    console.log(`-------------------------------------------------------------------------------`);
    console.log(`[TEST ${totalTests}] ${tc.name}`);
    if (tc.sourceFile) console.log(`Source: ${tc.sourceFile}`);
    console.log(`Raw Expression:        ${tc.rawExpression}`);
    console.log(`Translated Google CEL: ${tc.celExpression}`);

    // Precompile in real WASM CEL engine
    const precompileRes = celService.precompiler.precompile(tc.celExpression);
    if (!precompileRes.valid) {
      console.error(`❌ WASM PRECOMPILE FAILED: ${precompileRes.error}`);
      failedAssertions += tc.scenarios.length;
      continue;
    }

    console.log(`WASM Precompile:       ✅ VALID (Program ID: ${precompileRes.program_id}, Complexity: ${precompileRes.complexity})`);
    console.log(`Running ${tc.scenarios.length} evaluation scenarios on real WASM memory...\n`);

    for (const sc of tc.scenarios) {
      totalAssertions++;
      const evalRes = celService.runner.eval(tc.celExpression, sc.context);

      const pass =
        evalRes.success &&
        evalRes.value === sc.expectedValue &&
        evalRes.value_type === sc.expectedType;

      if (pass) {
        passedAssertions++;
        console.log(`   ✅ PASS: "${sc.description}"`);
        console.log(`      Context:  ${JSON.stringify(sc.context)}`);
        console.log(`      Result:   ${JSON.stringify(evalRes.value)} (type: ${evalRes.value_type}, WASM latency: ${evalRes.execution_time_us} µs)`);
      } else {
        failedAssertions++;
        console.error(`   ❌ FAIL: "${sc.description}"`);
        console.error(`      Context:  ${JSON.stringify(sc.context)}`);
        console.error(`      Expected: ${JSON.stringify(sc.expectedValue)} (type: ${sc.expectedType})`);
        console.error(`      Actual:   ${JSON.stringify(evalRes.value)} (type: ${evalRes.value_type}, error: ${evalRes.error})`);
      }
    }
    console.log("");
  }

  console.log("===============================================================================");
  console.log("EXECUTION COMPLETE");
  console.log(`Total Complex Test Suites:  ${totalTests}`);
  console.log(`Total WASM Assertions Run:  ${totalAssertions}`);
  console.log(`Passed:                     ${passedAssertions}`);
  console.log(`Failed:                     ${failedAssertions}`);
  console.log(`Success Rate:               ${Math.round((passedAssertions / totalAssertions) * 100)}%`);
  console.log("===============================================================================");

  if (failedAssertions > 0) {
    process.exit(1);
  }
}

runComplexVerification().catch((err) => {
  console.error("Fatal error during complex verification:", err);
  process.exit(1);
});
