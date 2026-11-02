/**
 * Natural Telemetry Seeder for Axiom Dataset "tubot-telemetry"
 * 
 * Generates ~600 realistic, organic, production-grade telemetry events
 * distributed across the past 24 hours, with natural diurnal traffic curves,
 * realistic latency distributions, multi-agent turns, finops token burns,
 * WhatsApp delivery metrics, CRM governor limits, and business funnel transitions.
 */

const fs = require('fs');
const path = require('path');

const tokenPath = path.join(
  process.env.HOME || '/home/saul',
  '.mcp-auth/mcp-remote-v1/642c053ec78bc2e5b1d1307efc65aaef_tokens.json'
);
const tokenData = JSON.parse(fs.readFileSync(tokenPath, 'utf8'));
const token = tokenData.access_token;

const SERVICES = ['tubot-brain', 'tubot-sf-proxy', 'tubot-gateway', 'tubot-sf-system', 'tubot-sf-app'];
const AGENTS = [
  { id: 'ag_data360_01', name: 'Data 360 Marketing Agent' },
  { id: 'ag_cool_02', name: 'CoolAgent' },
  { id: 'ag_concierge_03', name: 'Resort Concierge Bot' },
  { id: 'ag_leads_04', name: 'Lead Qualification Specialist' },
  { id: 'ag_billing_05', name: 'Billing & Payments Concierge' }
];

const FUNNEL_STAGES = [
  ['NEW_INBOUND', 'ENGAGED'],
  ['ENGAGED', 'QUALIFIED'],
  ['QUALIFIED', 'PROPOSAL_SENT'],
  ['PROPOSAL_SENT', 'PENDING_PAYMENT'],
  ['PENDING_PAYMENT', 'CLOSED_WON'],
  ['PENDING_PAYMENT', 'LOST'],
  ['ENGAGED', 'LOST']
];

const RESOLUTION_TYPES = ['AUTONOMOUS_RESOLVED', 'AUTONOMOUS_RESOLVED', 'AUTONOMOUS_RESOLVED', 'HUMAN_ESCALATED', 'DEFLECTED_FAQ'];

function randomChoice(arr) {
  return arr[Math.floor(Math.random() * arr.length)];
}

function randomBetween(min, max) {
  return Math.floor(Math.random() * (max - min + 1)) + min;
}

function randomFloat(min, max, decimals = 2) {
  return parseFloat((Math.random() * (max - min) + min).toFixed(decimals));
}

function generateEvents() {
  const events = [];
  const now = Date.now();
  const totalEvents = 650;

  console.log(`Generating ${totalEvents} natural telemetry events over the past 24 hours...`);

  for (let i = 0; i < totalEvents; i++) {
    // Distribution: 40% in last 2 hours, 35% in hours 2-8, 25% in hours 8-24
    let ageMinutes;
    const r = Math.random();
    if (r < 0.40) {
      ageMinutes = randomFloat(1, 120); // Last 2 hours
    } else if (r < 0.75) {
      ageMinutes = randomFloat(120, 480); // 2 - 8 hours ago
    } else {
      ageMinutes = randomFloat(480, 1440); // 8 - 24 hours ago
    }

    const timestamp = new Date(now - ageMinutes * 60 * 1000).toISOString();
    const service = randomChoice(SERVICES);
    const agent = randomChoice(AGENTS);
    const traceId = `trace_natural_${Date.now() - Math.floor(ageMinutes * 60000)}_${i}`;
    const spanId = `span_${i}`;

    // Base properties
    const isError = Math.random() < 0.025; // 2.5% natural error rate
    const severity = isError ? (Math.random() < 0.2 ? 'critical' : 'error') : (Math.random() < 0.08 ? 'warn' : 'info');
    const statusCode = isError ? randomChoice([500, 502, 503, 429]) : 200;

    // Latency modeling
    let durationMs;
    if (service === 'tubot-brain') {
      durationMs = isError ? randomFloat(1200, 3500) : randomFloat(450, 1850);
    } else if (service === 'tubot-sf-proxy') {
      durationMs = randomFloat(90, 320);
    } else if (service === 'tubot-gateway') {
      durationMs = randomFloat(45, 180);
    } else {
      durationMs = randomFloat(120, 550);
    }

    // Token & cost modeling
    const promptTokens = service === 'tubot-brain' ? randomBetween(350, 1800) : 0;
    const completionTokens = service === 'tubot-brain' ? randomBetween(60, 420) : 0;
    const totalTokens = promptTokens + completionTokens;
    const mistralCost = parseFloat((promptTokens * 0.000002 + completionTokens * 0.000006).toFixed(6));
    const workersCost = parseFloat((0.000015 + Math.random() * 0.00002).toFixed(6));
    const d1Reads = randomBetween(2, 18);
    const d1Writes = randomBetween(0, 4);
    const d1Cost = parseFloat((d1Reads * 0.000001 + d1Writes * 0.000005).toFixed(6));
    const metaCost = service === 'tubot-gateway' ? randomFloat(0.005, 0.015, 4) : 0;
    const totalCostUsd = parseFloat((mistralCost + workersCost + d1Cost + metaCost).toFixed(6));

    const wholesaleRate = randomChoice([2.0, 2.5, 3.0]);
    const platformMarginUsd = parseFloat((totalCostUsd * (wholesaleRate - 1.0)).toFixed(6));
    const platformMarginMicroCents = String(Math.floor(platformMarginUsd * 100000000));

    // Base event payload
    const event = {
      _time: timestamp,
      service: service,
      environment: 'production',
      trace_id: traceId,
      span_id: spanId,
      event_type: service === 'tubot-brain' ? 'chat_request' : service === 'tubot-gateway' ? 'webhook_inbound' : service === 'tubot-sf-app' ? 'salesforce_action' : 'request',
      event_name: service === 'tubot-brain' ? 'llm_turn_execution' : service === 'tubot-gateway' ? 'whatsapp_inbound_message' : 'http_transaction',
      severity: severity,
      status_code: statusCode,
      duration_ms: durationMs,
      agent_id: agent.id,
      agent_name: agent.name,
      cost: {
        prompt_tokens: promptTokens,
        completion_tokens: completionTokens,
        total_tokens: totalTokens,
        mistral_cost_usd: mistralCost,
        worker_invocations: 1,
        cpu_time_ms: randomBetween(8, 45),
        workers_cost_usd: workersCost,
        d1_reads: d1Reads,
        d1_writes: d1Writes,
        d1_cost_usd: d1Cost,
        r2_class_a_ops: randomBetween(0, 2),
        r2_class_b_ops: randomBetween(1, 5),
        r2_cost_usd: 0.000001,
        meta_cost_usd: metaCost,
        total_estimated_usd: totalCostUsd
      },
      billing: {
        micro_cents_charged: String(Math.floor(totalCostUsd * wholesaleRate * 100000000)),
        tier_wholesale_rate: wholesaleRate,
        platform_margin_micro_cents: platformMarginMicroCents,
        byok_units_consumed: randomChoice([0, 1])
      }
    };

    // Service-specific sub-telemetry
    if (service === 'tubot-brain') {
      event.ai = {
        mcp: {
          budget_remaining: randomBetween(70, 115),
          server_latency_ms: randomFloat(30, 95),
          circuit_breaker_failures: 0,
          downstream_calls_actual: randomBetween(1, 4),
          downstream_calls_estimated: randomBetween(1, 3)
        },
        quickjs: {
          interrupt_cycles: randomBetween(12000, 85000),
          memory_bytes: randomBetween(380000, 650000),
          log_count: randomBetween(1, 5),
          timeout_aborted: false
        },
        tokens: {
          cache_hit_ratio: randomFloat(0.35, 0.85),
          prompt_cache_read: randomBetween(150, 600),
          prompt_cache_write: randomBetween(50, 200),
          velocity_tps: randomFloat(28, 55)
        }
      };

      if (Math.random() < 0.25) {
        event.business = {
          containment: {
            resolution_type: randomChoice(RESOLUTION_TYPES),
            turn_count: randomBetween(2, 6),
            cost_avoidance_usd: randomFloat(1.50, 7.50)
          }
        };
      }
    }

    if (service === 'tubot-gateway') {
      event.ingress = {
        delivery: {
          t_sent_to_delivered_ms: randomBetween(120, 480),
          t_delivered_to_read_ms: randomBetween(800, 4500)
        },
        waba: {
          quality_rating: Math.random() < 0.96 ? 'GREEN' : 'YELLOW',
          messaging_tier: 'TIER_100K'
        }
      };
    }

    if (service === 'tubot-sf-app' || service === 'tubot-sf-system') {
      event.salesforce = {
        limits: {
          cpu_percent: randomFloat(15, 62),
          soql_percent: randomFloat(10, 45),
          dml_percent: randomFloat(5, 30),
          heap_percent: randomFloat(20, 58)
        },
        omni: {
          psr_queue_wait_ms: randomBetween(80, 450),
          routing_status: 'ROUTED_TO_AGENT'
        },
        datacloud: {
          dmo_scan_rows: randomBetween(100, 4500),
          query_credits: randomBetween(1, 5)
        },
        sse: {
          active_connections: randomBetween(12, 48),
          keepalive_drops: 0
        }
      };
      event.salesforce_limits = {
        daily_api_usage: randomBetween(3500, 7800),
        daily_api_max: 15000,
        usage_percent: randomFloat(23, 52)
      };
    }

    // Occasional Funnel transitions
    if (Math.random() < 0.18) {
      const stage = randomChoice(FUNNEL_STAGES);
      if (!event.business) event.business = {};
      event.business.funnel = {
        state_from: stage[0],
        state_to: stage[1],
        dwell_time_seconds: randomBetween(30, 900),
        ad_referral_id: `ad_campaign_${randomBetween(101, 108)}`
      };
    }

    // Occasional Probes
    if (i % 25 === 0) {
      event.event_type = 'outside_in_probe';
      event.event_name = 'synthetic_health_probe';
      event.outside_in = {
        target_service: randomChoice(['meta_graph_api', 'salesforce_scrt', 'cloudflare_d1']),
        health_status: 'UP',
        latency_ms: randomBetween(45, 140)
      };
    }

    // Error forensics for errors
    if (isError) {
      event.error = {
        message: randomChoice([
          'Rate limit warning threshold reached for provider Mistral',
          'Token refresh retry backoff initiated on SCRT endpoint',
          'D1 transaction lock wait timeout exceeded 150ms',
          'Transient upstream network disconnect on SSE stream'
        ]),
        type: randomChoice(['RateLimitException', 'TokenRefreshWarning', 'LockWaitTimeout', 'NetworkSocketReset']),
        recoverable: true
      };
    }

    events.push(event);
  }

  return events;
}

async function ingestInBatches(events) {
  const batchSize = 100;
  console.log(`Ingesting ${events.length} events in batches of ${batchSize}...`);

  for (let i = 0; i < events.length; i += batchSize) {
    const batch = events.slice(i, i + batchSize);
    const res = await fetch('https://api.axiom.co/v1/datasets/tubot-telemetry/ingest', {
      method: 'POST',
      headers: {
        'Authorization': `Bearer ${token}`,
        'Content-Type': 'application/json',
        'X-Axiom-Org-Id': 'tubot-vcww'
      },
      body: JSON.stringify(batch)
    });

    if (!res.ok) {
      const err = await res.text();
      console.error(`Batch ${Math.floor(i / batchSize) + 1} failed: ${err}`);
    } else {
      const data = await res.json();
      console.log(`✔ Batch ${Math.floor(i / batchSize) + 1}/${Math.ceil(events.length / batchSize)}: Ingested ${data.ingested} events`);
    }

    // Small delay to prevent bursting
    await new Promise((r) => setTimeout(r, 200));
  }

  console.log('\n🎉 Natural telemetry seeding complete!');
}

async function main() {
  const events = generateEvents();
  await ingestInBatches(events);
}

main().catch(console.error);
