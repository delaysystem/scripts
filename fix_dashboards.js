const fs = require('fs');

// Load exported dashboards
const sreRaw = JSON.parse(fs.readFileSync('/home/saul/.gemini/antigravity-cli/brain/64bc5998-a486-454d-afe2-976990ca0103/.system_generated/steps/1391/output.txt', 'utf8'));
const costRaw = JSON.parse(fs.readFileSync('/home/saul/.gemini/antigravity-cli/brain/64bc5998-a486-454d-afe2-976990ca0103/.system_generated/steps/1407/output.txt', 'utf8'));

// ---------------------------------------------------------
// FIX SRE DASHBOARD
// ---------------------------------------------------------
const sreDashboard = sreRaw.dashboard;
sreDashboard.datasets = ['tubot-telemetry'];
sreDashboard.schemaVersion = 2;
sreDashboard.timeWindowStart = 'qr-now-1h';
sreDashboard.timeWindowEnd = 'qr-now';
sreDashboard.refreshTime = 60;
sreDashboard.owner = 'X-AXIOM-EVERYONE';

for (const chart of sreDashboard.charts) {
  if (chart.type !== 'Note') {
    chart.datasetId = 'tubot-telemetry';
    if (!chart.query) chart.query = {};
    if (!chart.query.queryOptions) chart.query.queryOptions = {};
    chart.query.queryOptions.datasets = 'tubot-telemetry';
  }

  if (chart.id === 'tbl-probes') {
    chart.query.apl = `['tubot-telemetry']
| where event_type == 'outside_in_probe'
| project _time, service, target = ['outside_in.target_service'], status = ['outside_in.health_status'], latency_ms = ['outside_in.latency_ms']
| top 20 by _time desc`;
  }

  if (chart.id === 'tbl-incidents') {
    chart.query.apl = `['tubot-telemetry']
| where ['anomaly.detected'] == true or ['incident.should_alert'] == true
| project _time, service, anomaly_type = ['anomaly.type'], actual_value = ['anomaly.actual_value'], incident_severity = ['incident.severity'], reason = ['incident.trigger_reason']
| top 25 by _time desc`;
  }

  if (chart.id === 'log-errors') {
    chart.query.apl = `['tubot-telemetry']
| where severity in ('error', 'critical') or isnotempty(['error.message'])
| project _time, service, event_name, status_code, error_msg = ['error.message'], error_type = ['error.type'], trace_id
| take 100`;
  }
}

fs.writeFileSync('/tmp/sre_dashboard_fixed.json', JSON.stringify(sreDashboard, null, 2));
console.log('Fixed SRE Dashboard written to /tmp/sre_dashboard_fixed.json');

// ---------------------------------------------------------
// FIX COST DASHBOARD
// ---------------------------------------------------------
const costDashboard = costRaw.dashboard;
costDashboard.datasets = ['tubot-telemetry'];
costDashboard.schemaVersion = 2;
costDashboard.timeWindowStart = 'qr-now-1h';
costDashboard.timeWindowEnd = 'qr-now';
costDashboard.refreshTime = 300;
costDashboard.owner = 'X-AXIOM-EVERYONE';

for (const chart of costDashboard.charts) {
  if (chart.type !== 'Note') {
    chart.datasetId = 'tubot-telemetry';
    if (!chart.query) chart.query = {};
    if (!chart.query.queryOptions) chart.query.queryOptions = {};
    chart.query.queryOptions.datasets = 'tubot-telemetry';
  }

  if (chart.id === 'stat-total-cost') {
    chart.query.apl = `['tubot-telemetry']
| summarize total_cost = sum(['cost.total_estimated_usd'])`;
  }

  if (chart.id === 'stat-llm-cost') {
    chart.query.apl = `['tubot-telemetry']
| summarize llm_cost = sum(['cost.mistral_cost_usd'])`;
  }

  if (chart.id === 'stat-workers-cost') {
    chart.query.apl = `['tubot-telemetry']
| summarize workers_cost = sum(['cost.workers_cost_usd'])`;
  }

  if (chart.id === 'stat-meta-cost') {
    chart.query.apl = `['tubot-telemetry']
| summarize meta_cost = sum(['cost.meta_cost_usd'])`;
  }

  if (chart.id === 'ts-cost-service') {
    chart.query.apl = `['tubot-telemetry']
| summarize spend = sum(['cost.total_estimated_usd']) by bin_auto(_time), service`;
  }

  if (chart.id === 'ts-tokens') {
    chart.query.apl = `['tubot-telemetry']
| summarize prompt = sum(['cost.prompt_tokens']), completion = sum(['cost.completion_tokens']) by bin_auto(_time)`;
  }

  if (chart.id === 'ts-d1') {
    chart.query.apl = `['tubot-telemetry']
| summarize reads = sum(['cost.d1_reads']), writes = sum(['cost.d1_writes']) by bin_auto(_time)`;
  }

  if (chart.id === 'tbl-cost-breakdown') {
    chart.query.apl = `['tubot-telemetry']
| summarize total = sum(['cost.total_estimated_usd']), mistral = sum(['cost.mistral_cost_usd']), workers = sum(['cost.workers_cost_usd']), d1 = sum(['cost.d1_cost_usd']), meta = sum(['cost.meta_cost_usd']) by service
| top 10 by total desc`;
  }

  if (chart.id === 'tbl-tenant-spend') {
    chart.query.apl = `['tubot-telemetry']
| where isnotempty(agent_name) or isnotempty(agent_id)
| summarize total_cost = sum(['cost.total_estimated_usd']), turns = count() by agent = coalesce(agent_name, agent_id)
| top 15 by total_cost desc`;
  }

  if (chart.id === 'ts-margin-revenue') {
    chart.query.apl = `['tubot-telemetry']
| where isnotnull(['billing.platform_margin_micro_cents'])
| extend margin_usd = toreal(['billing.platform_margin_micro_cents']) / 100000000.0
| summarize total_margin = sum(margin_usd) by bin_auto(_time), tostring(['billing.tier_wholesale_rate'])`;
  }

  if (chart.id === 'pie-containment') {
    chart.query.apl = `['tubot-telemetry']
| where isnotnull(['business.containment.resolution_type'])
| summarize count() by ['business.containment.resolution_type']`;
  }

  if (chart.id === 'tbl-funnel-transitions') {
    chart.query.apl = `['tubot-telemetry']
| where isnotnull(['business.funnel.state_to'])
| summarize transitions = count(), avg_dwell_sec = avg(['business.funnel.dwell_time_seconds']) by ['business.funnel.state_from'], ['business.funnel.state_to']`;
  }
}

fs.writeFileSync('/tmp/cost_dashboard_fixed.json', JSON.stringify(costDashboard, null, 2));
console.log('Fixed Cost Dashboard written to /tmp/cost_dashboard_fixed.json');
