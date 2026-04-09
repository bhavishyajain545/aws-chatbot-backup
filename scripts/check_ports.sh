#!/bin/bash
# Port availability checker with DevOps styling

echo "╔══════════════════════════════════════════╗"
echo "║     🚀 AWS ChatBot Port Scanner         ║"
echo "╠══════════════════════════════════════════╣"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

# Function to check port
check_port() {
    local port=$1
    local service=$2

    if nc -z localhost $port 2>/dev/null; then
        echo -e "║ Port $port ($service): ${RED}IN USE${NC}    ║"
        return 1
    else
        echo -e "║ Port $port ($service): ${GREEN}AVAILABLE${NC} ║"
        return 0
    fi
}

# Check required ports
echo "║                                          ║"
echo "║ Checking required ports...               ║"
echo "║                                          ║"

PORTS_OK=true

# ChatBot API (using 8002 now since 8000 is busy)
if ! check_port 8002 "API"; then
    PORTS_OK=false
    echo "║   → Kill process: lsof -ti:8002 | xargs kill -9"
fi

# Ollama
if ! check_port 11434 "Ollama"; then
    echo "║   → Ollama detected (OK)                ║"
fi

# Prometheus metrics (optional)
if ! check_port 9090 "Metrics"; then
    echo "║   → Metrics port in use (optional)      ║"
fi

# Nginx proxy (if using)
if ! check_port 80 "HTTP"; then
    echo "║   → HTTP port in use (expected)         ║"
fi

if ! check_port 443 "HTTPS"; then
    echo "║   → HTTPS port in use (expected)        ║"
fi

echo "║                                          ║"
echo "╠══════════════════════════════════════════╣"

if $PORTS_OK; then
    echo -e "║ ${GREEN}✅ All required ports available!${NC}        ║"
    echo "╚══════════════════════════════════════════╝"
    exit 0
else
    echo -e "║ ${RED}⚠️  Some ports are in use!${NC}              ║"
    echo "║                                          ║"
    echo "║ Fix with: docker-compose down           ║"
    echo "╚══════════════════════════════════════════╝"
    exit 1
fi