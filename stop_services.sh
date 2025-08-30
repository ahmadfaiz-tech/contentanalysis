#!/bin/bash

# Stop all services

echo "🛑 Stopping Content Analysis Services"
echo "======================================"

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

# Stop ML Workers
echo -e "${YELLOW}Stopping ML Workers...${NC}"
pkill -f "ml_worker.py"

# Stop Rust API
echo -e "${YELLOW}Stopping Rust API...${NC}"
pkill -f "content-analysis-api"

# Stop Redis
echo -e "${YELLOW}Stopping Redis...${NC}"
redis-cli shutdown 2>/dev/null

# Clean up any remaining processes
sleep 2
pkill -9 -f "ml_worker.py" 2>/dev/null
pkill -9 -f "content-analysis-api" 2>/dev/null

echo -e "${GREEN}✓ All services stopped${NC}"