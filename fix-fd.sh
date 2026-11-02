#!/usr/bin/env bash
# One-liner FD fix: kill the project's wrangler/workerd stack and start a fresh searcher dev server. Run from YOUR terminal when the agent reports "No file descriptors available (os error 24)".
pkill -f 'wrangler dev' 2>/dev/null; pkill -f 'workerd serve' 2>/dev/null; sleep 3; cd "$(dirname "$0")/.." && ./scripts/restart-searcher-dev.sh start