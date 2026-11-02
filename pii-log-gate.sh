#!/usr/bin/env bash
# S2 PII log gate: fails CI when a console.* call logs value-carrying shapes.
#
# Blocking (exit 1) — shapes confirmed as live leaks in docs/pii-leak-audit.md
# (L1/L2/L3) plus the hardening-plan named patterns, which are absent today and
# must never be introduced:
#   body: message.body            L2 agentcode/src/index.ts:229 (DLQ full body;
#                                 bounded message.body?.field access is approved)
#   JSON.stringify(result         L1 tubot-sf-auth/src/index.ts:2696 (SF response body)
#   unsliced errText              L3 tubot-new-panel/worker/kinde.ts:827 (unbounded
#                                 upstream text; errText.slice(0, N) is approved)
#   body.text                     conversation message text in log args (absent today)
#   accessToken|access_token|refresh_token|client_secret|password
#                                 credential values in log args (absent today)
#   staticContent|linked[         linked/static VALUES in log args (absent today)
#
# Advisory (printed, exit 0): full `Error` objects (`, err)`) and unbounded
# `.message` in log args — 18 known sites listed in the audit; harden
# opportunistically, never block on them.
#
# Deliberately NOT gated: conversationId/sessionId/requestKey correlation IDs
# (opaque IDs, required for tracing; see audit).
#
# Exit codes: 0 = no blocking hits; 1 = blocking hit(s); 2 = usage/scope error.
# Usage: scripts/pii-log-gate.sh [--self-test] [--paths 'dir ...']
#   PII_GATE_PATHS overrides the scan roots (used by --self-test).
set -u
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PATHS="${PII_GATE_PATHS:-tubot-sf-proxy/src tubot-sf-auth/src tubot-new-panel/worker agentcode/src}"

SELF_TEST=0
while [ $# -gt 0 ]; do
  case "$1" in
    --self-test) SELF_TEST=1; shift ;;
    --paths) PATHS="$2"; shift 2 ;;
    -h|--help) sed -n '1,30p' "$0"; exit 0 ;;
    *) echo "unknown arg: $1" >&2; exit 2 ;;
  esac
done

SELF_TEST_TMP=""
if [ "$SELF_TEST" = 1 ]; then
  SELF_TEST_TMP="$(mktemp -d)"
  mkdir -p "$SELF_TEST_TMP/scope"
  printf '%s\n' 'export function bad(message: any) {' \
    '  console.error(JSON.stringify({ event: "x", body: message.body }));' '}' > "$SELF_TEST_TMP/scope/planted.ts"
  printf '%s\n' 'export function good(id: string) {' \
    '  console.log(JSON.stringify({ event: "y", requestKey: id }));' '}' > "$SELF_TEST_TMP/scope/clean.ts"
  PATHS="$SELF_TEST_TMP/scope"
fi

cd "$ROOT" || exit 2
for p in $PATHS; do
  [ -e "$p" ] || { echo "gate scope missing: $p" >&2; exit 2; }
done

# A console window = `console.<level>` through the first `);` (covers the
# confirmed multi-line shapes; single-line calls end at their own `);`).
scan() { # $1 = mode: block|advisory
  find $PATHS -name '*.ts' -not -path '*/node_modules/*' | sort | while read -r f; do
    perl -0777 -ne '
      BEGIN { $mode = shift; }
      my $file = $ARGV;
      while (/console\.(log|warn|error|info|debug|trace)\b([\s\S]{0,1500}?)\);/g) {
        my ($lvl, $win) = ($1, $2);
        my $line = (substr($_, 0, $-[0]) =~ tr/\n//) + 1;
        if ($mode eq "block") {
          # Whole-value shapes only: bounded field access (message.body?.kind)
          # and sliced text (errText.slice(0, N)) are the APPROVED fixes, not
          # leaks — block only bare whole-body values and unsliced errText.
          if ($win =~ /body:\s*message\.body\s*[,}]|JSON\.stringify\(result|errText(?!\s*\.\s*slice\s*\()|body\.text|accessToken|access_token|refresh_token|client_secret|\bpassword\b|staticContent|linked\[/) {
            print "BLOCK $file:$line console.$lvl matches [$&]\n";
          }
        } else {
          if ($win =~ /,\s*err\s*$/) { print "ADVISORY $file:$line console.$lvl logs a full Error object (, err)\n"; }
          elsif ($win =~ /\.message\b/ && $win !~ /\.slice\(/) { print "ADVISORY $file:$line console.$lvl logs an unbounded .message\n"; }
        }
      }' "$1" "$f"
  done
}

BLOCKS="$(scan block)"
ADVISORY="$(scan advisory)"
[ -n "$ADVISORY" ] && { echo "$ADVISORY"; echo; }
if [ "$SELF_TEST" = 1 ]; then
  rm -rf "$SELF_TEST_TMP"
  if echo "$BLOCKS" | grep -q 'planted\.ts' && ! echo "$BLOCKS" | grep -q 'clean\.ts'; then
    echo "SELF-TEST PASS: planted leak blocked, clean file passed"
    exit 0
  fi
  echo "SELF-TEST FAIL" >&2; [ -n "$BLOCKS" ] && echo "$BLOCKS" >&2
  exit 1
fi
if [ -n "$BLOCKS" ]; then
  echo "$BLOCKS"
  echo "PII LOG GATE: FAIL ($(echo "$BLOCKS" | wc -l) blocking hit(s))" >&2
  exit 1
fi
echo "PII LOG GATE: PASS (no blocking patterns; advisories above are non-blocking)"
exit 0
