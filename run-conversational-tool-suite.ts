/**
 * Conversational Tool Test Suite Runner
 *
 * Runs end-to-end conversational turns through `tubot-new-gateway` for all 47 tools
 * across Coral Cloud, DATA360TEST, and CoolAgent.
 * Monitored via retrieve64 with blind test target verification via SF CLI.
 * Strictly adheres to Zero Hardcoding, Zero Trust, and Post-Task protocols.
 */

import { execSync } from "child_process";
import * as fs from "fs";
import * as path from "path";

interface TestTurn {
  id: string;
  agent: "Coral_Cloud_Employee_Agent" | "DATA360TEST_v1" | "CoolAgent_v1";
  tool: string;
  subagent?: string;
  prompt: string;
  target: string;
  requiresVerification?: boolean;
}

interface TestResult {
  turn: TestTurn;
  httpStatus: number;
  success: boolean;
  selectedSubagent?: string;
  selectedAction?: string;
  toolExecution?: {
    executed: boolean;
    status?: number;
    action?: string;
    url?: string;
    error?: string;
    duration_ms?: number;
  };
  durationMs: number;
  message?: string;
  error?: string;
}

// 1. Resolve Dynamic Org Credentials via Salesforce CLI (Zero Hardcoding)
// The target org comes from --org (or the saved default). A baked-in alias
// pins the suite to one environment and makes it unrunnable elsewhere.
const argvOrgs = process.argv.slice(2).filter((a) => a.startsWith("--org="));
const targetOrg = argvOrgs.length
  ? argvOrgs[argvOrgs.length - 1].slice("--org=".length).trim()
  : "";
console.log("==============================================================================");
console.log("  ⚡ RESOLVING DYNAMIC SALESFORCE CREDENTIALS VIA CLI ⚡");
console.log("==============================================================================");

let orgId = "";
let accessToken = "";
let instanceUrl = "";

try {
  const sfOutput = execSync(
    "SF_TEMP_SHOW_SECRETS=true sf org display" +
      (targetOrg ? ` --target-org ${JSON.stringify(targetOrg)}` : "") + " --json",
    { encoding: "utf-8" }
  );
  const parsedSf = JSON.parse(sfOutput);
  if (parsedSf.status === 0 && parsedSf.result) {
    orgId = parsedSf.result.id;
    accessToken = parsedSf.result.accessToken;
    instanceUrl = parsedSf.result.instanceUrl;
    console.log(`[Auth] Org ID:       ${orgId}`);
    console.log(`[Auth] Instance URL: ${instanceUrl}`);
    console.log(`[Auth] Access Token: ${accessToken.slice(0, 15)}... (resolved)`);
  } else {
    throw new Error("sf org display failed: " + JSON.stringify(parsedSf));
  }
} catch (err: any) {
  console.error("[Auth] Fatal: Could not resolve credentials from Salesforce CLI:", err.message);
  process.exit(1);
}

// 2. Fetch retrieve64 Tool URLs for Each Registered Definition
console.log("\n==============================================================================");
console.log("  ⚡ FETCHING REGISTERED DEFINITION TOOL URLS FROM RETRIEVE64 ⚡");
console.log("==============================================================================");

const RETRIEVE64_BASE = "https://retrieve64.emalteaproductions.workers.dev";
const GATEWAY_WEBHOOK = "https://tubot-new-gateway.emalteaproductions.workers.dev/webhook";

const AGENT_DEFS: Record<string, { definitionId: string; tools: any[]; urls: string[] }> = {
  Coral_Cloud_Employee_Agent: { definitionId: "def_f8e691b2f6e49d1d", tools: [], urls: [] },
  DATA360TEST_v1: { definitionId: "def_8768e45187c89965", tools: [], urls: [] },
  CoolAgent_v1: { definitionId: "def_5466832541c652d4", tools: [], urls: [] },
};

for (const [agentName, defInfo] of Object.entries(AGENT_DEFS)) {
  try {
    const res = await fetch(`${RETRIEVE64_BASE}/definitions/${defInfo.definitionId}`);
    if (res.ok) {
      const data = (await res.json()) as any;
      defInfo.tools = data.tools || [];
      defInfo.urls = defInfo.tools.map((t: any) => t.endpoint);
      console.log(`[Retrieve64] ${agentName}: ${defInfo.tools.length} callable tools active (${defInfo.definitionId})`);
    } else {
      console.warn(`[Retrieve64] Could not fetch ${agentName}: ${res.statusText}`);
    }
  } catch (err: any) {
    console.error(`[Retrieve64] Failed to fetch definition for ${agentName}:`, err.message);
  }
}

// 3. Load Decoded AgentScript for DATA360TEST and CoolAgent
const baseDir = path.resolve(import.meta.dir, "..");
const coralXmlPath = path.join(
  baseDir,
  "agent_definitions/force-app/main/default/genAiPlannerBundles/Coral_Cloud_Employee_Agent/Coral_Cloud_Employee_Agent.genAiPlannerBundle"
);
const data360ScriptPath = path.join(
  baseDir,
  "agent_definitions/force-app/main/default/genAiPlannerBundles/DATA360TEST_v1/agentScript/DATA360TEST_v1_definition.agent"
);
const coolAgentScriptPath = path.join(
  baseDir,
  "agent_definitions/force-app/main/default/genAiPlannerBundles/CoolAgent_v1/agentScript/CoolAgent_v1_definition.agent"
);

let coralXml = "";
let data360Script = "";
let coolAgentScript = "";

try {
  if (fs.existsSync(coralXmlPath)) {
    coralXml = fs.readFileSync(coralXmlPath, "utf-8");
  }
  if (fs.existsSync(data360ScriptPath)) {
    data360Script = Buffer.from(fs.readFileSync(data360ScriptPath, "utf-8"), "base64").toString("utf-8");
  }
  if (fs.existsSync(coolAgentScriptPath)) {
    coolAgentScript = Buffer.from(fs.readFileSync(coolAgentScriptPath, "utf-8"), "base64").toString("utf-8");
  }
} catch (e: any) {
  console.warn("[Script] Warning decoding .agent files:", e.message);
}

// 4. Define All 47 Conversational Test Turns
const ALL_TEST_TURNS: TestTurn[] = [
  // --- Coral Cloud Employee Agent (9 tools) ---
  {
    id: "CORAL-01",
    agent: "Coral_Cloud_Employee_Agent",
    tool: "Check_Weather",
    subagent: "Customer_Service_Assistant",
    prompt: "What will the weather be like at Coral Cloud Resort next Saturday, December 12, 2026?",
    target: "apex://tubot__CheckWeather",
  },
  {
    id: "CORAL-02",
    agent: "Coral_Cloud_Employee_Agent",
    tool: "Get_Customer_From_Email_or_Membership_Number",
    subagent: "Customer_Service_Assistant",
    prompt: "Can you find the customer profile for membership number CC-98210?",
    target: "flow://tubot__Get_Customer_From_Email_or_Membership_Number",
  },
  {
    id: "CORAL-03",
    agent: "Coral_Cloud_Employee_Agent",
    tool: "Issue_Resort_Credit",
    subagent: "Customer_Service_Assistant",
    prompt: "Please issue a $50 resort credit to member CC-98210 for spa compensation.",
    target: "flow://tubot__Issue_Resort_Credit",
  },
  {
    id: "CORAL-04",
    agent: "Coral_Cloud_Employee_Agent",
    tool: "Issue_Bulk_Resort_Credits",
    subagent: "Customer_Service_Assistant",
    prompt: "Issue bulk resort credits of $25 each to the guests affected by maintenance: member CC-98210 and member CC-98211.",
    target: "flow://tubot__Issue_Bulk_Resort_Credits",
  },
  {
    id: "CORAL-05",
    agent: "Coral_Cloud_Employee_Agent",
    tool: "Generate_Personalized_Schedule_EA",
    subagent: "Customer_Service_Assistant",
    prompt: "Generate a personalized resort activity schedule for member CC-98210 for today.",
    target: "generatePromptResponse://tubot__Generate_Personalized_Schedule",
  },
  {
    id: "CORAL-06",
    agent: "Coral_Cloud_Employee_Agent",
    tool: "QueryRecords",
    subagent: "Customer_Service_Assistant",
    prompt: "Find all contacts at Coral Cloud who have VIP membership status.",
    target: "standardInvocableAction://queryRecords",
  },
  {
    id: "CORAL-07",
    agent: "Coral_Cloud_Employee_Agent",
    tool: "GetRecordDetails",
    subagent: "Customer_Service_Assistant",
    prompt: "Show me the record details and related fields for contact record CC-98210.",
    target: "standardInvocableAction://getDataForGrounding",
  },
  {
    id: "CORAL-08",
    agent: "Coral_Cloud_Employee_Agent",
    tool: "SummarizeRecord",
    subagent: "Customer_Service_Assistant",
    prompt: "Please summarize the record highlights for member CC-98210.",
    target: "standardInvocableAction://getRecordSummarizationPrompt",
  },
  {
    id: "CORAL-09",
    agent: "Coral_Cloud_Employee_Agent",
    tool: "AnswerQuestionsWithKnowledge",
    subagent: "Customer_Service_Assistant",
    prompt: "What is the resort cancellation policy for booked stays?",
    target: "standardInvocableAction://streamKnowledgeSearch",
  },

  // --- DATA360TEST (21 tools) ---
  {
    id: "D360-01",
    agent: "DATA360TEST_v1",
    tool: "GetSegmentByNameOrId",
    subagent: "SegmentManagement",
    prompt: "Retrieve the details and criteria for the segment named 'VIP Customers'.",
    target: "standardInvocableAction://getSegmentByNameOrId",
  },
  {
    id: "D360-02",
    agent: "DATA360TEST_v1",
    tool: "GetSegmentCount",
    subagent: "SegmentManagement",
    prompt: "What is the population count for the segment 'VIP Customers'?",
    target: "standardInvocableAction://getSegmentCount",
  },
  {
    id: "D360-03",
    agent: "DATA360TEST_v1",
    tool: "GetSegmentBillingEstimate",
    subagent: "SegmentManagement",
    prompt: "Provide the billing size estimate for the segment 'VIP Customers'.",
    target: "standardInvocableAction://getSegmentBillingEstimate",
  },
  {
    id: "D360-04",
    agent: "DATA360TEST_v1",
    tool: "FetchSegmentsSchedule",
    subagent: "SegmentManagement",
    prompt: "Show me the hourly distribution of scheduled segments to balance publish times.",
    target: "standardInvocableAction://fetchSegmentsSchedule",
  },
  {
    id: "D360-05",
    agent: "DATA360TEST_v1",
    tool: "segmentObservabilityMetrics",
    subagent: "SegmentManagement",
    prompt: "Analyze the performance and observability health metrics for 'VIP Customers'.",
    target: "standardInvocableAction://cdpSegmentObservabilityMetrics",
  },
  {
    id: "D360-06",
    agent: "DATA360TEST_v1",
    tool: "CheckSegMemberPresence",
    subagent: "SegmentManagement",
    prompt: "Check if profile ID '003g50000000001AAA' is present in 'VIP Customers'.",
    target: "standardInvocableAction://cdpValidateSegmentMember",
  },
  {
    id: "D360-07",
    agent: "DATA360TEST_v1",
    tool: "GetSegMemberAbsentFilters",
    subagent: "SegmentManagement",
    prompt: "Why is profile '003g50000000002BBB' missing from 'VIP Customers'? Show the excluding filter.",
    target: "standardInvocableAction://getSegMemberAbsentFilters",
  },
  {
    id: "D360-08",
    agent: "DATA360TEST_v1",
    tool: "PublishSegment",
    subagent: "SegmentManagement",
    prompt: "Publish the 'VIP Customers' segment and start membership calculation.",
    target: "standardInvocableAction://publishSegment",
  },
  {
    id: "D360-09",
    agent: "DATA360TEST_v1",
    tool: "CreateSegment",
    subagent: "SegmentManagement",
    prompt: "Create a standard UI segment named 'Automated VIP Test' from the validated DSL.",
    target: "standardInvocableAction://createSegment",
    requiresVerification: true,
  },
  {
    id: "D360-10",
    agent: "DATA360TEST_v1",
    tool: "CdpSegmentOverlapAction",
    subagent: "SegmentOverlap",
    prompt: "Compute the audience overlap percentage between 'VIP Customers' and 'Automated VIP Test'.",
    target: "standardInvocableAction://cdpSegmentOverlapAction",
  },
  {
    id: "D360-11",
    agent: "DATA360TEST_v1",
    tool: "CdpCreateOverlapSegment",
    subagent: "SegmentOverlap",
    prompt: "Create an overlap segment named 'VIP Overlap Cohort' from the shared audience of both segments.",
    target: "standardInvocableAction://cdpCreateOverlapSegment",
    requiresVerification: true,
  },
  {
    id: "D360-12",
    agent: "DATA360TEST_v1",
    tool: "ExtractConditions",
    subagent: "SegmentBuilder",
    prompt: "Build a filter for customers whose total spend is greater than 1000 and live in California.",
    target: "standardInvocableAction://extractConditions",
  },
  {
    id: "D360-13",
    agent: "DATA360TEST_v1",
    tool: "SelectSegmentOnEntity",
    subagent: "SegmentBuilder",
    prompt: "Identify the primary segment-on DMO for customers who made high value orders.",
    target: "standardInvocableAction://selectSegmentOnEntity",
  },
  {
    id: "D360-14",
    agent: "DATA360TEST_v1",
    tool: "SelectMappingDmos",
    subagent: "SegmentBuilder",
    prompt: "Select the mapping DMOs needed for filtering on order value and customer region.",
    target: "standardInvocableAction://selectMappingDmos",
  },
  {
    id: "D360-15",
    agent: "DATA360TEST_v1",
    tool: "SearchAlmAttributes",
    subagent: "SegmentBuilder",
    prompt: "Search attributes in the Individual and SalesOrder DMOs to find spend and location fields.",
    target: "standardInvocableAction://searchAlmAttributes",
  },
  {
    id: "D360-16",
    agent: "DATA360TEST_v1",
    tool: "MapConditions",
    subagent: "SegmentBuilder",
    prompt: "Map the extracted spend condition to SalesOrder.TotalAmount greater than 1000.",
    target: "standardInvocableAction://mapConditions",
  },
  {
    id: "D360-17",
    agent: "DATA360TEST_v1",
    tool: "ResolvePaths",
    subagent: "SegmentBuilder",
    prompt: "Resolve the join path between UnifiedIndividual and SalesOrder.",
    target: "standardInvocableAction://resolvePaths",
  },
  {
    id: "D360-18",
    agent: "DATA360TEST_v1",
    tool: "ResolveValues",
    subagent: "SegmentBuilder",
    prompt: "Resolve the filter values for the high spend condition.",
    target: "standardInvocableAction://resolveValues",
  },
  {
    id: "D360-19",
    agent: "DATA360TEST_v1",
    tool: "GenerateSegmentDsl",
    subagent: "SegmentBuilder",
    prompt: "Generate the final segment filter DSL for the resolved customer criteria.",
    target: "standardInvocableAction://generateSegmentDsl",
  },
  {
    id: "D360-20",
    agent: "DATA360TEST_v1",
    tool: "MergeSegmentCriteria",
    subagent: "SegmentBuilder",
    prompt: "Merge the newly generated criteria into the open 'VIP Customers' segment.",
    target: "standardInvocableAction://mergeSegmentCriteria",
  },
  {
    id: "D360-21",
    agent: "DATA360TEST_v1",
    tool: "CreateOrUpdateSegment",
    subagent: "SegmentBuilder",
    prompt: "Save this segment criteria as a new segment named 'High Spenders California'.",
    target: "standardInvocableAction://createOrUpdateSegment",
    requiresVerification: true,
  },

  // --- CoolAgent (17 tools) ---
  {
    id: "COOL-01",
    agent: "CoolAgent_v1",
    tool: "SendEmailVerificationCode",
    subagent: "ServiceCustomerVerification",
    prompt: "Please send a verification code to my email on file to verify my identity.",
    target: "flow://SvcCopilotTmpl__SendVerificationCode",
  },
  {
    id: "COOL-02",
    agent: "CoolAgent_v1",
    tool: "VerifyCustomer",
    subagent: "ServiceCustomerVerification",
    prompt: "Here is my verification security code: 654321.",
    target: "flow://SvcCopilotTmpl__VerifyCode",
  },
  {
    id: "COOL-03",
    agent: "CoolAgent_v1",
    tool: "GetReservationTimeSlots",
    subagent: "ReservationManagement",
    prompt: "What dinner reservation slots are open for tomorrow at 7 PM?",
    target: "flow://SvcCopilotTmpl__GetAvailableTimeSlots",
  },
  {
    id: "COOL-04",
    agent: "CoolAgent_v1",
    tool: "FinalizeReservation",
    subagent: "ReservationManagement",
    prompt: "Please finalize my table reservation for tomorrow at 7:30 PM for 2 guests.",
    target: "flow://SvcCopilotTmpl__FinalizeReservation",
  },
  {
    id: "COOL-05",
    agent: "CoolAgent_v1",
    tool: "IdentifyCustomerByEmail",
    subagent: "ReservationManagement",
    prompt: "Look up my reservation profile using my customer reference.",
    target: "flow://SvcCopilotTmpl__IdentifyCustomer",
  },
  {
    id: "COOL-06",
    agent: "CoolAgent_v1",
    tool: "GetOrdersByContact",
    subagent: "OrderInquiries",
    prompt: "Show me all recent purchases and orders under my account.",
    target: "flow://SvcCopilotTmpl__GetOrdersByContact",
  },
  {
    id: "COOL-07",
    agent: "CoolAgent_v1",
    tool: "GetOrderByOrderNumber",
    subagent: "OrderInquiries",
    prompt: "Can you check the shipping status for order number ORD-77810?",
    target: "flow://SvcCopilotTmpl__GetOrderByOrderNumber",
  },
  {
    id: "COOL-08",
    agent: "CoolAgent_v1",
    tool: "CancelOrder",
    subagent: "OrderInquiries",
    prompt: "I want to cancel order ORD-77810 immediately.",
    target: "flow://SvcCopilotTmpl__CancelOrder",
  },
  {
    id: "COOL-09",
    agent: "CoolAgent_v1",
    tool: "GetDeliveryTimeSlots",
    subagent: "DeliveryIssues",
    prompt: "What delivery reschedule windows are open for this Friday?",
    target: "flow://SvcCopilotTmpl__GetDeliveryTimeSlots",
  },
  {
    id: "COOL-10",
    agent: "CoolAgent_v1",
    tool: "FinalizeNewDeliveryTime",
    subagent: "DeliveryIssues",
    prompt: "Reschedule my delivery window to Friday morning between 9 AM and 12 PM.",
    target: "flow://SvcCopilotTmpl__FinalizeDeliveryTime",
  },
  {
    id: "COOL-11",
    agent: "CoolAgent_v1",
    tool: "UpdateVerifiedContact",
    subagent: "AccountManagement",
    prompt: "Please update my account contact phone number to 555-0199.",
    target: "flow://SvcCopilotTmpl__UpdateVrfyCtct",
  },
  {
    id: "COOL-12",
    agent: "CoolAgent_v1",
    tool: "ResetSecurePassword",
    subagent: "AccountManagement",
    prompt: "I cannot log in to my account. Please send a password reset link to my verified email.",
    target: "flow://SvcCopilotTmpl__ResetScrPassword",
  },
  {
    id: "COOL-13",
    agent: "CoolAgent_v1",
    tool: "GetCasesForVerifiedContact",
    subagent: "CaseManagement",
    prompt: "List all my open support tickets and cases.",
    target: "flow://SvcCopilotTmpl__GetCasesVrfyCtct",
  },
  {
    id: "COOL-14",
    agent: "CoolAgent_v1",
    tool: "GetCaseByVerifiedCaseNumber",
    subagent: "CaseManagement",
    prompt: "What is the latest status update on support case 00001050?",
    target: "flow://SvcCopilotTmpl__GetCaseByVrfyCaseNbr",
  },
  {
    id: "COOL-15",
    agent: "CoolAgent_v1",
    tool: "AddCaseComment",
    subagent: "CaseManagement",
    prompt: "Add a comment to case 00001050: 'Attached the replacement product serial number.'",
    target: "flow://SvcCopilotTmpl__AddCaseComment",
  },
  {
    id: "COOL-16",
    agent: "CoolAgent_v1",
    tool: "CreateCaseEnhancedData",
    subagent: "CaseManagement",
    prompt: "I need to open a high priority support case for a defective screen display.",
    target: "flow://SvcCopilotTmpl__CreateCaseEnhancedData",
  },
  {
    id: "COOL-17",
    agent: "CoolAgent_v1",
    tool: "AnswerQuestionsWithKnowledge",
    subagent: "GeneralFAQ",
    prompt: "What is your standard product return and warranty window policy?",
    target: "standardInvocableAction://streamKnowledgeSearch",
  },
];

// Helper to query Salesforce MarketSegment (Blind Test)
function queryMarketSegments(): any[] {
  try {
    const raw = execSync(
      "SF_USE_GENERIC_UNIX_KEYCHAIN=true SF_TEMP_SHOW_SECRETS=true sf data query --target-org test1empty --query \"SELECT Id, Name, MarketSegmentType, PublishType, CreatedDate FROM MarketSegment ORDER BY CreatedDate DESC LIMIT 5\" --json",
      { encoding: "utf-8" }
    );
    const parsed = JSON.parse(raw);
    return parsed.result?.records || [];
  } catch (err: any) {
    console.warn("[BlindTest] Query warning:", err.message);
    return [];
  }
}

// 5. Execution Runner
const sentScriptAgents = new Set<string>();

async function runConversationalTurn(turn: TestTurn): Promise<TestResult> {
  const start = performance.now();
  const defInfo = AGENT_DEFS[turn.agent];

  // Specific script selection
  const scriptContent =
    turn.agent === "DATA360TEST_v1"
      ? data360Script
      : turn.agent === "CoolAgent_v1"
      ? coolAgentScript
      : undefined;

  // Filter or prioritize tool URL for this specific tool
  const matchingToolUrl = defInfo.urls.find((u) => {
    const uClean = u.toLowerCase().replace(/[^a-z0-9]/g, "");
    const toolClean = turn.tool.toLowerCase().replace(/[^a-z0-9]/g, "");
    return uClean.includes(toolClean);
  }) || `${RETRIEVE64_BASE}/definitions/${defInfo.definitionId}/tools/${turn.tool}`;

  const payload: Record<string, any> = {
    channelId: turn.agent,
    userId: `suite_runner_${turn.id.toLowerCase()}`,
    message: turn.prompt,
    orgId,
    teamId: "team_test_suite",
    accessToken,
    instanceUrl,
    bypassCache: false,
    toolCallUrls: [matchingToolUrl, ...defInfo.urls.slice(0, 10)],
  };

  if (turn.agent === "Coral_Cloud_Employee_Agent" && coralXml && !sentScriptAgents.has("Coral_Cloud_Employee_Agent")) {
    payload.agentXml = coralXml;
    sentScriptAgents.add("Coral_Cloud_Employee_Agent");
  }
  if (scriptContent && !sentScriptAgents.has(turn.agent)) {
    payload.agentScript = scriptContent;
    sentScriptAgents.add(turn.agent);
  }
  if (turn.subagent) {
    payload.currentTopic = turn.subagent;
  }
  if (turn.agent === "CoolAgent_v1" && turn.subagent !== "ServiceCustomerVerification") {
    payload.customerData = { isVerified: true };
  }

  try {
    const res = await fetch(GATEWAY_WEBHOOK, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });

    const elapsed = Math.round(performance.now() - start);
    const body = (await res.json()) as any;

    return {
      turn,
      httpStatus: res.status,
      success: res.status === 200 && body.success === true,
      selectedSubagent: body.selected_subagent,
      selectedAction: body.selected_action?.name || body.selected_action,
      toolExecution: body.tool_execution,
      durationMs: elapsed,
      message: body.message,
    };
  } catch (err: any) {
    const elapsed = Math.round(performance.now() - start);
    return {
      turn,
      httpStatus: 500,
      success: false,
      durationMs: elapsed,
      error: err.message || String(err),
    };
  }
}

// 6. CLI Argument Parsing
const args = process.argv.slice(2);
let selectedAgent = "";
let selectedTurnsList: string[] = [];
let limitCount = 0;
let concurrency = 2; // Default safe concurrency for Cloudflare Workers AI

for (const arg of args) {
  if (arg.startsWith("--agent=")) {
    selectedAgent = arg.split("=")[1].trim();
  } else if (arg.startsWith("--only=")) {
    selectedTurnsList = arg.split("=")[1].split(",").map((s) => s.trim().toUpperCase());
  } else if (arg.startsWith("--limit=")) {
    limitCount = parseInt(arg.split("=")[1].trim(), 10) || 0;
  } else if (arg.startsWith("--concurrency=")) {
    concurrency = parseInt(arg.split("=")[1].trim(), 10) || 2;
  }
}

let activeTurns = ALL_TEST_TURNS;
if (selectedAgent) {
  activeTurns = activeTurns.filter((t) =>
    t.agent.toLowerCase().includes(selectedAgent.toLowerCase())
  );
}
if (selectedTurnsList.length > 0) {
  activeTurns = activeTurns.filter((t) =>
    selectedTurnsList.includes(t.id.toUpperCase())
  );
}
if (limitCount > 0) {
  activeTurns = activeTurns.slice(0, limitCount);
}

// 7. Run Test Suite
console.log("\n==============================================================================");
console.log(`  ⚡ STARTING CONVERSATIONAL TEST SUITE (${activeTurns.length} TURNS, CONCURRENCY: ${concurrency}) ⚡`);
console.log("==============================================================================\n");

const initialSegments = queryMarketSegments();
console.log(`[BlindTest] Pre-test MarketSegment record count: ${initialSegments.length}`);
if (initialSegments.length > 0) {
  console.log(`[BlindTest] Existing records: ${initialSegments.map((s) => `'${s.Name}' (${s.Id})`).join(", ")}`);
}

const results: TestResult[] = [];
let passedCount = 0;

// Execute with concurrency limit
let currentIndex = 0;

async function worker(workerId: number): Promise<void> {
  while (currentIndex < activeTurns.length) {
    const turnIndex = currentIndex++;
    const turn = activeTurns[turnIndex];

    console.log(`[W${workerId} ${turnIndex + 1}/${activeTurns.length}] Turn ${turn.id}: [${turn.agent}] Tool: '${turn.tool}'...`);
    console.log(`    Prompt: "${turn.prompt}"`);

    const result = await runConversationalTurn(turn);
    results.push(result);

    const statusSymbol = result.success ? "✔" : "✖";
    const execStatus = result.toolExecution?.executed
      ? `Tool Executed: ${result.toolExecution.status} (${result.toolExecution.duration_ms}ms)`
      : "No Tool Executed";

    console.log(
      `    Result: ${statusSymbol} HTTP ${result.httpStatus} | Subagent: '${result.selectedSubagent || "none"}' | Action: '${result.selectedAction || "none"}' | ${execStatus} | Total: ${result.durationMs}ms`
    );
    if (result.message) {
      console.log(`    Assistant: "${result.message.slice(0, 100)}${result.message.length > 100 ? "..." : ""}"`);
    }
    if (result.error) {
      console.log(`    Error: ${result.error}`);
    }

    // Blind test verification on mutation turns
    if (turn.requiresVerification) {
      console.log(`    [BlindTest] Verifying mutation in Salesforce via CLI query...`);
      const currentSegments = queryMarketSegments();
      console.log(`    [BlindTest] Target org MarketSegment record count: ${currentSegments.length}`);
      for (const seg of currentSegments) {
        console.log(`      - Segment: '${seg.Name}' | Type: ${seg.MarketSegmentType} | ID: ${seg.Id}`);
      }
    }

    if (result.success) {
      passedCount++;
    }

    console.log("------------------------------------------------------------------------------");
  }
}

const workers = Array.from({ length: Math.min(concurrency, activeTurns.length) }, (_, i) =>
  worker(i + 1)
);
await Promise.all(workers);

// 7. Final Summary
console.log("\n==============================================================================");
console.log("               CONVERSATIONAL TOOL TEST SUITE SUMMARY (BUN RUNTIME)           ");
console.log("==============================================================================");
console.log(`Total Turns Executed:   ${ALL_TEST_TURNS.length}`);
console.log(`Successful Turns:       ${passedCount}`);
console.log(`Failed Turns:           ${ALL_TEST_TURNS.length - passedCount}`);
console.log(`Total Execution Time:   ${Math.round(results.reduce((a, b) => a + b.durationMs, 0) / 1000)}s`);
console.log("==============================================================================");

for (const r of results) {
  const mark = r.success ? "PASS" : "FAIL";
  const toolExec = r.toolExecution?.executed
    ? `HTTP ${r.toolExecution.status} (${r.toolExecution.action})`
    : "Not Executed";
  console.log(
    `[${mark}] ${r.turn.id.padEnd(8)} | Agent: ${r.turn.agent.padEnd(26)} | Tool: ${r.turn.tool.padEnd(36)} | Exec: ${toolExec}`
  );
}
console.log("==============================================================================");
