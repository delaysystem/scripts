// Temporal-only proxy-route seeder. Deployed ONLY by tubot_temporal.py up
// (never to staging/production): it bridges the e2e harness to the temporal
// proxy's ProxyAdmin.register RPC, which is reachable only via service
// binding. Proxy registrations live in the REGISTRATIONS Durable Object
// namespace, which is per-worker-script, so staging-panel registrations are
// invisible to the temporal proxy — this worker creates mesh-local ones.
//
// Security posture: single POST /seed endpoint, fail-closed. The caller key
// is a per-up singleton (SEEDER_KEY) compared in constant time; a missing or
// short key disables seeding (503), never opens it. Shape validation here
// mirrors tubot-sf-proxy/src/contracts.ts (source of truth); the proxy's
// register() re-validates everything semantically. Nothing secret is logged.
export interface SeedScope {
  teamId: string;
  orgId: string;
  channelId: string;
}

export interface SeedAction {
  name: string;
  definitionName: string;
  inputMapping: { definition: string; recipients: string; parameters: string };
  outputMapping: { requestId: string };
}

export interface SeedRequest extends SeedScope {
  deploymentName: string;
  browserDeploymentName?: string;
  action: SeedAction;
  agentName?: string;
  agentMode?: "echo" | "agent";
  expectedQueueName?: string;
  secureKeys: string[];
}

export interface SeederEnv {
  SF_PROXY: {
    register(
      input: SeedRequest,
    ): Promise<{ id: string; baseUrl: string }>;
    inspect(scope: SeedScope, id: string): Promise<unknown>;
  };
  SEEDER_KEY?: string;
}

const MIN_KEY_LENGTH = 32;
const MAX_BODY_BYTES = 16 * 1024;
const SEED_PATH = "/seed";
const INSPECT_PATH = "/inspect";
const KEY_HEADER = "X-Temporal-Seeder-Key";
const UUID_RE =
  /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

const ORG_RE = /^00D[A-Za-z0-9]{12}(?:[A-Za-z0-9]{3})?$/;
const CHANNEL_RE = /^0Mj[A-Za-z0-9]{12}(?:[A-Za-z0-9]{3})?$/;
const NAME_RE = /^[A-Za-z][A-Za-z0-9_]{0,159}$/;

function validScope(v: unknown): v is SeedScope {
  const s = v as SeedScope | undefined;
  return (
    !!s &&
    typeof s.teamId === "string" &&
    /^[A-Za-z0-9_-]{1,128}$/.test(s.teamId) &&
    typeof s.orgId === "string" &&
    ORG_RE.test(s.orgId) &&
    typeof s.channelId === "string" &&
    CHANNEL_RE.test(s.channelId)
  );
}

function validSeedBody(v: unknown): v is SeedRequest {
  if (!v || typeof v !== "object" || Array.isArray(v)) return false;
  const b = v as Record<string, unknown>;
  if (!validScope(b)) return false;
  if (typeof b.deploymentName !== "string" || !NAME_RE.test(b.deploymentName))
    return false;
  if (
    b.browserDeploymentName !== undefined &&
    (typeof b.browserDeploymentName !== "string" ||
      !NAME_RE.test(b.browserDeploymentName))
  )
    return false;
  const a = b.action as SeedAction | undefined;
  if (!a || typeof a !== "object") return false;
  if (typeof a.name !== "string" || !NAME_RE.test(a.name)) return false;
  if (
    typeof a.definitionName !== "string" ||
    !NAME_RE.test(a.definitionName)
  )
    return false;
  const im = a.inputMapping as Record<string, unknown> | undefined;
  if (!im) return false;
  const imVals = [im.definition, im.recipients, im.parameters];
  if (
    !imVals.every((x) => typeof x === "string" && NAME_RE.test(x as string)) ||
    new Set(imVals).size !== 3
  )
    return false;
  const om = a.outputMapping as Record<string, unknown> | undefined;
  if (
    !om ||
    typeof om.requestId !== "string" ||
    !NAME_RE.test(om.requestId)
  )
    return false;
  if (
    b.agentName !== undefined &&
    (typeof b.agentName !== "string" ||
      b.agentName.length === 0 ||
      b.agentName.length > 255 ||
      !/^[A-Za-z0-9_.-]+$/.test(b.agentName))
  )
    return false;
  if (
    b.agentMode !== undefined &&
    b.agentMode !== "echo" &&
    b.agentMode !== "agent"
  )
    return false;
  if (
    b.expectedQueueName !== undefined &&
    (typeof b.expectedQueueName !== "string" ||
      !/^[A-Za-z][A-Za-z0-9_]{0,79}$/.test(b.expectedQueueName))
  )
    return false;
  if (
    !Array.isArray(b.secureKeys) ||
    b.secureKeys.length < 1 ||
    b.secureKeys.length > 3 ||
    b.secureKeys.some(
      (k: unknown) =>
        typeof k !== "string" ||
        k.length < MIN_KEY_LENGTH ||
        k.length > 256 ||
        /\s/.test(k),
    )
  )
    return false;
  return true;
}

function keysEqual(a: string, b: string): boolean {
  const ab = new TextEncoder().encode(a);
  const bb = new TextEncoder().encode(b);
  if (ab.length !== bb.length) return false;
  let diff = 0;
  for (let i = 0; i < ab.length; i++) diff |= ab[i] ^ bb[i];
  return diff === 0;
}

function json(obj: unknown, status: number): Response {
  return Response.json(obj, {
    status,
    headers: { "Cache-Control": "no-store" },
  });
}

async function readBounded(request: Request): Promise<string | null> {
  const len = Number(request.headers.get("Content-Length") ?? "0");
  if (Number.isSafeInteger(len) && len > MAX_BODY_BYTES) return null;
  const text = await request.text();
  if (text.length > MAX_BODY_BYTES) return null;
  return text;
}

export default {
  async fetch(request: Request, env: SeederEnv): Promise<Response> {
    const url = new URL(request.url);
    if (request.method === "GET" && url.pathname === "/") {
      return json({ ok: true, service: "tubot-temporal-seeder" }, 200);
    }
    const isSeed = request.method === "POST" && url.pathname === SEED_PATH;
    const isInspect = request.method === "GET" && url.pathname === INSPECT_PATH;
    if (!isSeed && !isInspect) {
      return json({ error: "not_found" }, 404);
    }
    const key = env.SEEDER_KEY;
    if (typeof key !== "string" || key.length < MIN_KEY_LENGTH) {
      return json({ error: "seeder_unconfigured" }, 503);
    }
    const presented = request.headers.get(KEY_HEADER) ?? "";
    if (!presented || !keysEqual(presented, key)) {
      return json({ error: "unauthorized" }, 401);
    }
    if (isInspect) {
      const id = url.searchParams.get("id") ?? "";
      const scope = {
        teamId: url.searchParams.get("teamId") ?? "",
        orgId: url.searchParams.get("orgId") ?? "",
        channelId: url.searchParams.get("channelId") ?? "",
      };
      if (!UUID_RE.test(id) || !validScope(scope)) {
        return json({ error: "invalid_inspect_request" }, 400);
      }
      try {
        return json(await env.SF_PROXY.inspect(scope, id), 200);
      } catch (e) {
        const msg = e instanceof Error ? e.message : String(e);
        if (msg.includes("proxy_not_found")) {
          return json({ error: "proxy_not_found" }, 404);
        }
        return json({ error: "proxy_inspect_failed" }, 502);
      }
    }
    const raw = await readBounded(request);
    if (raw === null) {
      return json({ error: "seed_body_too_large" }, 413);
    }
    let body: unknown;
    try {
      body = JSON.parse(raw);
    } catch {
      return json({ error: "invalid_seed_request" }, 400);
    }
    if (!validSeedBody(body)) {
      return json({ error: "invalid_seed_request" }, 400);
    }
    try {
      const reg = await env.SF_PROXY.register(body);
      if (
        !reg ||
        typeof reg.id !== "string" ||
        typeof reg.baseUrl !== "string"
      ) {
        return json({ error: "proxy_registration_failed" }, 502);
      }
      return json(
        { id: reg.id, baseUrl: reg.baseUrl, headerName: "X-Tubot-Proxy-Key" },
        201,
      );
    } catch (e) {
      const msg = e instanceof Error ? e.message : String(e);
      const diagnostic =
        msg.match(/proxy_broker_[a-z_]+/)?.[0] ||
        (msg.includes("invalid_proxy_registration")
          ? "invalid_proxy_registration"
          : msg.includes("proxy_origin_not_configured")
            ? "proxy_origin_not_configured"
            : "proxy_service_error");
      return json({ error: "proxy_registration_failed", diagnostic }, 502);
    }
  },
};
