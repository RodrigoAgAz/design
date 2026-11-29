#!/bin/bash
# keeps server alive
cd "$(dirname "$0")"
export NODE_USE_ENV_PROXY=1 NODE_NO_WARNINGS=1 PUBLISH=0
while true; do node server.js >> data/server.log 2>&1; echo "restart $(date -u)" >> data/server.log; sleep 2; done
