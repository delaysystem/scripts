const fs = require('fs');

const tokenData = JSON.parse(
  fs.readFileSync('/home/saul/.mcp-auth/mcp-remote-v1/642c053ec78bc2e5b1d1307efc65aaef_tokens.json', 'utf8')
);
const token = tokenData.access_token;

const dashboard = {
  name: "TuBot 360 - Mission Control (Unified Command Center)",
  description: "Unified 360-degree command center spanning Golden Signals, AI & QuickJS WASM Sandbox, Salesforce CRM limits, WhatsApp Delivery Latency, Platform Margins, and Forensic Tracing.",
  datasets: ["tubot-telemetry"],
  schemaVersion: 2,
  refreshTime: 60,
  timeWindowStart: "qr-now-1h",
  timeWindowEnd: "qr-now",
  owner: "X-AXIOM-EVERYONE",
  charts: [
    {
      id: "header-banner",
      type: "Note",
      name: "Mission Control Overview",
      text: "## 🚀 TuBot 360 - Unified Command Center\nComprehensive single-pane-of-glass observability across **Edge Ingress** (WhatsApp WABA / Meta Graph), **Brain Engine** (Mistral LLM, QuickJS WASM Sandbox, MCP Tools), **CRM Routing** (Salesforce SCRT 2.0, Data Cloud, Apex Governor Limits), and **FinOps** (Gross Margins, Wholesale Consumption)."
    },
    // Row 1: Golden Signals
    {
      id: "stat-total-events",
      type: "Statistic",
      datasetId: "tubot-telemetry",
      name: "Total Turns & Invocations",
      query: {
        apl: "['tubot-telemetry']\n| summarize count()",
        queryOptions: { datasets: "tubot-telemetry" }
      }
    },
    {
      id: "stat-p95-latency",
      type: "Statistic",
      datasetId: "tubot-telemetry",
      name: "Global P95 Turnaround",
      customUnits: "ms",
      query: {
        apl: "['tubot-telemetry']\n| summarize p95 = percentile(duration_ms, 95)",
        queryOptions: { datasets: "tubot-telemetry" }
      }
    },
    {
      id: "stat-error-rate",
      type: "Statistic",
      datasetId: "tubot-telemetry",
      name: "Critical & 5xx Errors",
      colorScheme: "Red",
      query: {
        apl: "['tubot-telemetry']\n| where severity in ('error', 'critical') or status_code >= 500\n| summarize count()",
        queryOptions: { datasets: "tubot-telemetry" }
      }
    },
    {
      id: "stat-total-spend",
      type: "Statistic",
      datasetId: "tubot-telemetry",
      name: "Total Estimated Spend ($)",
      customUnits: "$",
      query: {
        apl: "['tubot-telemetry']\n| summarize total_cost = sum(['cost.total_estimated_usd'])",
        queryOptions: { datasets: "tubot-telemetry" }
      }
    },
    // Row 2: Throughput & Cost Rate
    {
      id: "ts-traffic-flow",
      type: "TimeSeries",
      datasetId: "tubot-telemetry",
      name: "Traffic & Invocations by Service",
      query: {
        apl: "['tubot-telemetry']\n| summarize throughput = count() by bin_auto(_time), service",
        queryOptions: { datasets: "tubot-telemetry" }
      }
    },
    {
      id: "ts-spend-rate",
      type: "TimeSeries",
      datasetId: "tubot-telemetry",
      name: "Infrastructure & LLM Spend Rate ($)",
      customUnits: "$",
      query: {
        apl: "['tubot-telemetry']\n| summarize spend = sum(['cost.total_estimated_usd']) by bin_auto(_time), service",
        queryOptions: { datasets: "tubot-telemetry" }
      }
    },
    // Row 3: AI Engine & QuickJS WASM Sandbox
    {
      id: "ts-ai-tokens",
      type: "TimeSeries",
      datasetId: "tubot-telemetry",
      name: "AI Tokens: Prompt vs Completion",
      query: {
        apl: "['tubot-telemetry']\n| summarize prompt_tokens = sum(['cost.prompt_tokens']), completion_tokens = sum(['cost.completion_tokens']) by bin_auto(_time)",
        queryOptions: { datasets: "tubot-telemetry" }
      }
    },
    {
      id: "ts-quickjs-wasm",
      type: "TimeSeries",
      datasetId: "tubot-telemetry",
      name: "QuickJS Sandbox: Cycles (P95) & Watchdog Timeouts",
      query: {
        apl: "['tubot-telemetry']\n| where isnotnull(['ai.quickjs.interrupt_cycles'])\n| summarize p95_cycles = percentile(['ai.quickjs.interrupt_cycles'], 95), timeouts = countif(['ai.quickjs.timeout_aborted'] == true) by bin_auto(_time)",
        queryOptions: { datasets: "tubot-telemetry" }
      }
    },
    // Row 4: CRM & WhatsApp
    {
      id: "ts-sf-headroom",
      type: "TimeSeries",
      datasetId: "tubot-telemetry",
      name: "Salesforce Apex Governor Limits Headroom (%)",
      customUnits: "%",
      query: {
        apl: "['tubot-telemetry']\n| where isnotnull(['salesforce.limits.cpu_percent'])\n| summarize max_cpu = max(['salesforce.limits.cpu_percent']), max_soql = max(['salesforce.limits.soql_percent']), max_heap = max(['salesforce.limits.heap_percent']) by bin_auto(_time)",
        queryOptions: { datasets: "tubot-telemetry" }
      }
    },
    {
      id: "ts-whatsapp-latency",
      type: "TimeSeries",
      datasetId: "tubot-telemetry",
      name: "WhatsApp Message Delivery Latency (ms)",
      customUnits: "ms",
      query: {
        apl: "['tubot-telemetry']\n| where isnotnull(['ingress.delivery.t_sent_to_delivered_ms'])\n| summarize p50 = percentile(['ingress.delivery.t_sent_to_delivered_ms'], 50), p90 = percentile(['ingress.delivery.t_sent_to_delivered_ms'], 90), p99 = percentile(['ingress.delivery.t_sent_to_delivered_ms'], 99) by bin_auto(_time)",
        queryOptions: { datasets: "tubot-telemetry" }
      }
    },
    // Row 5: Business Intelligence & Containment
    {
      id: "pie-containment-360",
      type: "Pie",
      datasetId: "tubot-telemetry",
      name: "Autonomous Resolution vs Human Transfer",
      query: {
        apl: "['tubot-telemetry']\n| where isnotnull(['business.containment.resolution_type'])\n| summarize count() by ['business.containment.resolution_type']",
        queryOptions: { datasets: "tubot-telemetry" }
      }
    },
    {
      id: "stat-margin-total",
      type: "Statistic",
      datasetId: "tubot-telemetry",
      name: "Platform Gross Margin Realized ($)",
      customUnits: "$",
      query: {
        apl: "['tubot-telemetry']\n| where isnotnull(['billing.platform_margin_micro_cents'])\n| extend margin_usd = toreal(['billing.platform_margin_micro_cents']) / 100000000.0\n| summarize total_margin = sum(margin_usd)",
        queryOptions: { datasets: "tubot-telemetry" }
      }
    },
    {
      id: "tbl-funnel-stages",
      type: "Table",
      datasetId: "tubot-telemetry",
      name: "Sales Funnel Transitions & Velocity",
      query: {
        apl: "['tubot-telemetry']\n| where isnotnull(['business.funnel.state_to'])\n| summarize transitions = count(), avg_dwell_sec = avg(['business.funnel.dwell_time_seconds']) by from_stage = ['business.funnel.state_from'], to_stage = ['business.funnel.state_to']\n| top 10 by transitions desc",
        queryOptions: { datasets: "tubot-telemetry" }
      }
    },
    // Row 6: Probes & Active Agents
    {
      id: "tbl-probes-health",
      type: "Table",
      datasetId: "tubot-telemetry",
      name: "Outside-In Dependency Probes (Meta & CRM)",
      query: {
        apl: "['tubot-telemetry']\n| where event_type == 'outside_in_probe'\n| project _time, service, target = ['outside_in.target_service'], status = ['outside_in.health_status'], latency_ms = ['outside_in.latency_ms']\n| top 10 by _time desc",
        queryOptions: { datasets: "tubot-telemetry" }
      }
    },
    {
      id: "tbl-agent-activity",
      type: "Table",
      datasetId: "tubot-telemetry",
      name: "Top Active Agents & Invocations",
      query: {
        apl: "['tubot-telemetry']\n| where isnotempty(agent_name)\n| summarize total_turns = count(), avg_latency_ms = avg(duration_ms) by agent_name\n| top 10 by total_turns desc",
        queryOptions: { datasets: "tubot-telemetry" }
      }
    },
    // Row 7: Forensics
    {
      id: "log-live-forensics",
      type: "LogStream",
      datasetId: "tubot-telemetry",
      name: "Live Error & Incident Forensic Stream",
      query: {
        apl: "['tubot-telemetry']\n| where severity in ('error', 'critical') or isnotempty(['error.message']) or ['anomaly.detected'] == true\n| project _time, service, event_name, status_code, error_msg = ['error.message'], error_type = ['error.type'], trace_id\n| take 100",
        queryOptions: { datasets: "tubot-telemetry" }
      }
    }
  ],
  layout: [
    // Header
    { i: "header-banner", x: 0, y: 0, w: 12, h: 2 },
    // Row 1: 4 KPIs (3x3)
    { i: "stat-total-events", x: 0, y: 2, w: 3, h: 3 },
    { i: "stat-p95-latency", x: 3, y: 2, w: 3, h: 3 },
    { i: "stat-error-rate", x: 6, y: 2, w: 3, h: 3 },
    { i: "stat-total-spend", x: 9, y: 2, w: 3, h: 3 },
    // Row 2: Throughput & Spend (6x4)
    { i: "ts-traffic-flow", x: 0, y: 5, w: 6, h: 4 },
    { i: "ts-spend-rate", x: 6, y: 5, w: 6, h: 4 },
    // Row 3: AI & QuickJS (6x4)
    { i: "ts-ai-tokens", x: 0, y: 9, w: 6, h: 4 },
    { i: "ts-quickjs-wasm", x: 6, y: 9, w: 6, h: 4 },
    // Row 4: CRM & WhatsApp (6x4)
    { i: "ts-sf-headroom", x: 0, y: 13, w: 6, h: 4 },
    { i: "ts-whatsapp-latency", x: 6, y: 13, w: 6, h: 4 },
    // Row 5: Business & Funnel (4x4)
    { i: "pie-containment-360", x: 0, y: 17, w: 4, h: 4 },
    { i: "stat-margin-total", x: 4, y: 17, w: 4, h: 4 },
    { i: "tbl-funnel-stages", x: 8, y: 17, w: 4, h: 4 },
    // Row 6: Probes & Active Agents (6x4)
    { i: "tbl-probes-health", x: 0, y: 21, w: 6, h: 4 },
    { i: "tbl-agent-activity", x: 6, y: 21, w: 6, h: 4 },
    // Row 7: LogStream (12x5)
    { i: "log-live-forensics", x: 0, y: 25, w: 12, h: 5 }
  ]
};

async function createMissionControl() {
  console.log("Creating TuBot 360 Mission Control Dashboard...");
  const res = await fetch("https://api.axiom.co/api/v2/dashboards", {
    method: "POST",
    headers: {
      "Authorization": `Bearer ${token}`,
      "Content-Type": "application/json",
      "X-Axiom-Org-Id": "tubot-vcww"
    },
    body: JSON.stringify({ dashboard })
  });

  console.log("POST status:", res.status);
  const data = await res.json();
  if (!res.ok) {
    console.error("Error:", JSON.stringify(data, null, 2));
    process.exit(1);
  }

  console.log("✔ Created Successfully!");
  console.log("UID:", data.uid);
  console.log("ID:", data.id);
  console.log("Name:", data.dashboard?.name);
  console.log("Datasets:", data.dashboard?.datasets);
  console.log("Charts:", data.dashboard?.charts?.length);
}

createMissionControl();
