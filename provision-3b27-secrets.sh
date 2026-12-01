#!/bin/bash
# Fresh-account secret provisioning (3b27). Values never printed.
set -euo pipefail
export CLOUDFLARE_ACCOUNT_ID=3b27bbae23636a0e40eff144e12d7317
umask 077
ROOT=/home/saul/Music/tuff
dev() { grep "^$2=" "$ROOT/$1/.dev.vars" | cut -d= -f2- | tr -d '\n'; }
gen() { openssl rand -hex 32 | tr -d '\n'; }
genb64() { openssl rand -base64 32 | tr -d '\n'; }
genwsk() { printf 'wsk-%s' "$(openssl rand -hex 30 | tr -d '\n')"; }
put() { # dir configArgs name value
  local dir="$1" cfg="$2" name="$3" value="$4"
  printf '%s' "$value" | (cd "$ROOT/$dir" && ./node_modules/.bin/wrangler secret put "$name" $cfg 2>&1 | grep -E 'Success|error' | head -1 | sed "s/^/[$dir $cfg $name] /")
}

# ---- fresh pairs (per env) ----
A1p=$(gen); A2p=$(gen); P1p=$(gen); X1p=$(gen); D1p=$(gen); H1p=$(gen)
A1s=$(gen); A2s=$(gen); P1s=$(gen); X1s=$(gen); D1s=$(gen); H1s=$(gen)
S1=$(gen); S2=$(gen); SS=$(gen); C1=$(gen)
SPp=$(gen); SPs=$(gen); BLp=$(gen); BLs=$(gen); SWs=$(gen); SWp=$(gen)
STp=$(gen); STs=$(gen)
# ---- fresh singletons ----
AG_ST_P=$(gen); AG_SE_P=$(gen); AG_ST_S=$(gen); AG_SE_S=$(gen)
AU_CR_P=$(gen); AU_CR_S=$(gen); PX_E_P=$(genb64); PX_E_S=$(genb64)
PA_SE_P=$(gen); PA_SE_S=$(gen); PA_BA_P=$(gen); PA_BA_S=$(gen); PA_CH_P=$(genb64); PA_CH_S=$(genb64); PA_PC_P=$(gen); PA_PC_S=$(gen)
PA_TE_P=$(gen); PA_TE_S=$(gen); SW_SH=$(gen); TR_API=$(gen)
AG_LV_P=$(gen); AG_HA_P=$(gen); AG_LV_S=$(gen); AG_HA_S=$(gen)
WEB_UNLOCK=$(genwsk)
# ---- dev-sourced ----
GOG=$(dev agentcode GOOGLE_API_KEY); GRQ=$(dev agentcode GROQ_API_KEY); CER=$(dev agentcode CEREBRAS_API_KEY)
OPT=$(dev agentcode OPENTYPHOON); RTM=$(dev agentcode ROUTMY); EXL=$(dev agentcode EXPERIMENTALLABS)
ANY=$(dev agentcode ANYAPI); DRM=$(dev agentcode DREAMPROMPTING); RGL=$(dev agentcode REGOLO); FRM=$(dev agentcode FREEMODEL)
KID=$(dev tubot-new-panel KINDE_CLIENT_ID); KSC=$(dev tubot-new-panel KINDE_CLIENT_SECRET)
BB_AK=$(dev tubot-sf-data360 BACKBLAZE_APPLICATION_KEY); BB_KI=$(dev tubot-sf-data360 BACKBLAZE_KEY_ID)
BB_BI=$(dev tubot-sf-data360 BACKBLAZE_BUCKET_ID); BB_EP=$(dev tubot-sf-data360 BACKBLAZE_ENDPOINT)
LAYA=$(dev tubot-laya LAYA_API_TOKEN)

echo "== agentcode gateway (prod) =="
for kv in "GOOGLE_API_KEY:$GOG" "GROQ_API_KEY:$GRQ" "CEREBRAS_API_KEY:$CER" "OPENTYPHOON:$OPT" "ROUTMY:$RTM" "EXPERIMENTALLABS:$EXL" "ANYAPI:$ANY" "DREAMPROMPTING:$DRM" "REGOLO:$RGL" "FREEMODEL:$FRM" "SF_AUTH_CALLER_KEY:$A1p" "SF_AUTH_SNAPSHOT_CALLER_KEY:$A2p" "SEARCHER_CALLER_KEY:$S2" "PROXY_AGENT_CALLER_KEY:$P1p" "AGENTCODE_STATE_KEY:$STp" "STATE_ENCRYPTION_KEY:$STp" "BILLING_INTERNAL_KEY:$BLp" "SPOOF_MISMATCH_INTERNAL_KEY:$SPp" "LIVE_CONNECTION_SECRET:$AG_LV_P" "HARNESS_SECRET:$AG_HA_P"; do put agentcode "--config wrangler.jsonc" "${kv%%:*}" "${kv#*:}"; done
echo "== agentcode gateway-staging =="
for kv in "GOOGLE_API_KEY:$GOG" "GROQ_API_KEY:$GRQ" "CEREBRAS_API_KEY:$CER" "OPENTYPHOON:$OPT" "ROUTMY:$RTM" "EXPERIMENTALLABS:$EXL" "ANYAPI:$ANY" "DREAMPROMPTING:$DRM" "REGOLO:$RGL" "FREEMODEL:$FRM" "SF_AUTH_CALLER_KEY:$A1s" "SF_AUTH_SNAPSHOT_CALLER_KEY:$A2s" "SEARCHER_CALLER_KEY:$S1" "PROXY_AGENT_CALLER_KEY:$P1s" "AGENTCODE_STATE_KEY:$STs" "STATE_ENCRYPTION_KEY:$STs" "BILLING_INTERNAL_KEY:$BLs" "SPOOF_MISMATCH_INTERNAL_KEY:$SPs" "LIVE_CONNECTION_SECRET:$AG_LV_S" "HARNESS_SECRET:$AG_HA_S"; do put agentcode "--config wrangler.jsonc --env staging" "${kv%%:*}" "${kv#*:}"; done
echo "== agentcode web-staging =="
for kv in "GOOGLE_API_KEY:$GOG" "GROQ_API_KEY:$GRQ" "CEREBRAS_API_KEY:$CER" "OPENTYPHOON:$OPT" "ROUTMY:$RTM" "EXPERIMENTALLABS:$EXL" "ANYAPI:$ANY" "DREAMPROMPTING:$DRM" "REGOLO:$RGL" "FREEMODEL:$FRM" "SF_AUTH_CALLER_KEY:$A1s" "SF_AUTH_SNAPSHOT_CALLER_KEY:$A2s" "SEARCHER_CALLER_KEY:$S1" "AGENTCODE_STATE_KEY:$STs" "WEB_STAGING_UNLOCK_KEY:$WEB_UNLOCK"; do put agentcode "--config wrangler.web.jsonc --env staging" "${kv%%:*}" "${kv#*:}"; done
echo "== auth prod =="
for kv in "AUTH_CALLER_KEY_AGENTCODE:$A1p" "AUTH_CALLER_KEY_AGENTCODE_SNAPSHOTS:$A2p" "AUTH_CALLER_KEY_SEARCHER:$SS" "AUTH_CALLER_KEY_PROXY:$X1p" "AUTH_CALLER_KEY_DATA360:$D1p" "DATA360_INTERNAL_KEY:$D1p" "SF_CREDENTIAL_ENCRYPTION_KEY:$AU_CR_P" "SELF_OAUTH_NEW_PANEL_HMAC_KEY:$H1p"; do put tubot-sf-auth "" "${kv%%:*}" "${kv#*:}"; done
echo "== auth staging =="
for kv in "AUTH_CALLER_KEY_AGENTCODE:$A1s" "AUTH_CALLER_KEY_AGENTCODE_SNAPSHOTS:$A2s" "AUTH_CALLER_KEY_SEARCHER:$SS" "AUTH_CALLER_KEY_PROXY:$X1s" "AUTH_CALLER_KEY_CONVERSATION:$C1" "AUTH_CALLER_KEY_DATA360:$D1s" "DATA360_INTERNAL_KEY:$D1s" "SF_CREDENTIAL_ENCRYPTION_KEY:$AU_CR_S" "SELF_OAUTH_NEW_PANEL_HMAC_KEY:$H1s"; do put tubot-sf-auth "--env staging" "${kv%%:*}" "${kv#*:}"; done
echo "== proxy prod/staging =="
put tubot-sf-proxy "" "PROXY_ENCRYPTION_KEY" "$PX_E_P"
put tubot-sf-proxy "" "AGENT_RPC_KEY" "$P1p"
put tubot-sf-proxy "" "SF_AUTH_CALLER_KEY" "$X1p"
put tubot-sf-proxy "--env staging" "PROXY_ENCRYPTION_KEY" "$PX_E_S"
put tubot-sf-proxy "--env staging" "AGENT_RPC_KEY" "$P1s"
put tubot-sf-proxy "--env staging" "SF_AUTH_CALLER_KEY" "$X1s"
echo "== panel prod/staging =="
for kv in "SESSION_SECRET:$PA_SE_P" "BETTER_AUTH_SECRET:$PA_BA_P" "TEST_AUTH_SECRET:$PA_TE_P" "CHANNEL_ENCRYPTION_KEY:$PA_CH_P" "PROXY_CLEANUP_INTERNAL_KEY:$PA_PC_P" "BILLING_INTERNAL_KEY:$BLp" "SPOOF_MISMATCH_INTERNAL_KEY:$SPp" "SELF_OAUTH_NEW_PANEL_HMAC_KEY:$H1p" "DATA360_INTERNAL_KEY:$D1p" "SWEEP_INTERNAL_KEY:$SWp" "KINDE_CLIENT_ID:$KID" "KINDE_CLIENT_SECRET:$KSC"; do put tubot-new-panel "" "${kv%%:*}" "${kv#*:}"; done
for kv in "SESSION_SECRET:$PA_SE_S" "BETTER_AUTH_SECRET:$PA_BA_S" "TEST_AUTH_SECRET:$PA_TE_S" "CHANNEL_ENCRYPTION_KEY:$PA_CH_S" "PROXY_CLEANUP_INTERNAL_KEY:$PA_PC_S" "BILLING_INTERNAL_KEY:$BLs" "SPOOF_MISMATCH_INTERNAL_KEY:$SPs" "SELF_OAUTH_NEW_PANEL_HMAC_KEY:$H1s" "DATA360_INTERNAL_KEY:$D1s" "SWEEP_INTERNAL_KEY:$SWs" "KINDE_CLIENT_ID:$KID" "KINDE_CLIENT_SECRET:$KSC"; do put tubot-new-panel "--env staging" "${kv%%:*}" "${kv#*:}"; done
echo "== searcher =="
for kv in "SEARCHER_CALLER_KEY_AGENTCODE:$S1" "SEARCHER_CALLER_KEY_AGENTCODE_NEXT:$S2" "SF_AUTH_CALLER_KEY:$SS" "SWEEP_SHARED_SECRET:$SW_SH" "SWEEP_INTERNAL_KEY:$SWs" "SWEEP_INTERNAL_KEY_NEXT:$SWp" "NATIVE_AI_API_KEY:$ANY"; do put 1action-searcher "" "${kv%%:*}" "${kv#*:}"; done
echo "== trust/laya/data360/conversation =="
put tubot-trust-layer "" "GOOGLE_API_KEY" "$GOG"
put tubot-trust-layer "" "API_TOKEN" "$TR_API"
put tubot-laya "" "LAYA_API_TOKEN" "$LAYA"
put tubot-sf-data360 "" "DATA360_INTERNAL_KEY" "$D1s"
put tubot-sf-data360 "" "BACKBLAZE_APPLICATION_KEY" "$BB_AK"
put tubot-sf-data360 "" "BACKBLAZE_KEY_ID" "$BB_KI"
put tubot-sf-data360 "" "BACKBLAZE_BUCKET_ID" "$BB_BI"
put tubot-sf-data360 "" "BACKBLAZE_ENDPOINT" "$BB_EP"
put tubot-sf-data360 "--env production" "DATA360_INTERNAL_KEY" "$D1p"
put tubot-sf-data360 "--env production" "BACKBLAZE_APPLICATION_KEY" "$BB_AK"
put tubot-sf-data360 "--env production" "BACKBLAZE_KEY_ID" "$BB_KI"
put tubot-sf-data360 "--env production" "BACKBLAZE_BUCKET_ID" "$BB_BI"
put tubot-sf-data360 "--env production" "BACKBLAZE_ENDPOINT" "$BB_EP"
put 1conversation-api "" "SF_AUTH_CALLER_KEY" "$C1"
echo "== RSA JWT key (ONE pair shared by panel+auth; private persisted, public committed) =="
mkdir -p ~/.config/tubot
if [ -f ~/.config/tubot/jwt-private-3b27.pem ]; then
  RSAPEM=$(cat ~/.config/tubot/jwt-private-3b27.pem)
  echo "(reusing persisted keypair)"
else
  RSAPEM=$(openssl genpkey -algorithm RSA -pkeyopt rsa_keygen_bits:2048 2>/dev/null)
  printf '%s' "$RSAPEM" > ~/.config/tubot/jwt-private-3b27.pem
  chmod 600 ~/.config/tubot/jwt-private-3b27.pem
  printf '%s' "$RSAPEM" | openssl req -new -x509 -key /dev/stdin -out "$ROOT/scripts/migrate/.jwt-public-3b27.crt" -days 825 -subj "/CN=tubot-3b27-jwt" 2>/dev/null
  echo "(new keypair generated; public cert at scripts/migrate/.jwt-public-3b27.crt)"
fi
printf '%s' "$RSAPEM" | (cd "$ROOT/tubot-sf-auth" && ./node_modules/.bin/wrangler secret put TUBOT_JWT_PRIVATE_KEY 2>&1 | grep -E 'Success|error' | head -1 | sed 's/^/[auth-top TUBOT_JWT_PRIVATE_KEY] /')
printf '%s' "$RSAPEM" | (cd "$ROOT/tubot-sf-auth" && ./node_modules/.bin/wrangler secret put TUBOT_JWT_PRIVATE_KEY --env staging 2>&1 | grep -E 'Success|error' | head -1 | sed 's/^/[auth-staging TUBOT_JWT_PRIVATE_KEY] /')
printf '%s' "$RSAPEM" | (cd "$ROOT/tubot-new-panel" && ./node_modules/.bin/wrangler secret put TUBOT_JWT_PRIVATE_KEY 2>&1 | grep -E 'Success|error' | head -1 | sed 's/^/[panel-top TUBOT_JWT_PRIVATE_KEY] /')
printf '%s' "$RSAPEM" | (cd "$ROOT/tubot-new-panel" && ./node_modules/.bin/wrangler secret put TUBOT_JWT_PRIVATE_KEY --env staging 2>&1 | grep -E 'Success|error' | head -1 | sed 's/^/[panel-staging TUBOT_JWT_PRIVATE_KEY] /')
echo 'NEXT: upload scripts/migrate/.jwt-public-3b27.crt to the Channel_API ECA (partner Setup > External Client Apps > Manager > OAuth > JWT cert). Channel registration 500s until then.'
unset RSAPEM
echo "== key files (backups kept) =="
TS=$(date +%Y%m%d-%H%M%S)
[ -f "$ROOT/panel-test-secret-staging.txt" ] && cp "$ROOT/panel-test-secret-staging.txt" "$ROOT/panel-test-secret-staging.txt.bak-$TS"
mkdir -p ~/.config/tubot
[ -f ~/.config/tubot/panel-test-secret-staging.txt ] && cp ~/.config/tubot/panel-test-secret-staging.txt ~/.config/tubot/panel-test-secret-staging.txt.bak-$TS
[ -f ~/.config/tubot-web-staging-key ] && cp ~/.config/tubot-web-staging-key ~/.config/tubot-web-staging-key.bak-$TS
printf '%s' "$PA_TE_S" > "$ROOT/panel-test-secret-staging.txt"
printf '%s' "$PA_TE_S" > ~/.config/tubot/panel-test-secret-staging.txt
printf '%s' "$WEB_UNLOCK" > ~/.config/tubot-web-staging-key
chmod 600 "$ROOT/panel-test-secret-staging.txt" ~/.config/tubot/panel-test-secret-staging.txt ~/.config/tubot-web-staging-key
echo "key files written (old values in .bak-$TS)"
echo DONE-SECRETS
