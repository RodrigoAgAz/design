#!/bin/bash
cd "$(dirname "$0")"
CF=/tmp/claude-0/-home-user-design/79aad00b-8b5b-5c51-ab52-6c8285535a8e/scratchpad/bin/cloudflared
while true; do $CF tunnel --no-autoupdate --url http://localhost:8787 >> data/tunnel.log 2>&1; echo "restart $(date -u)" >> data/tunnel.log; sleep 3; done
