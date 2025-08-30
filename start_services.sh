#!/bin/bash

# Start Services Script for Hybrid Architecture
# No Docker - Run directly on host

echo "🚀 Starting Content Analysis Services (Hybrid Architecture)"
echo "============================================"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Check if Redis is installed
if ! command -v redis-server &> /dev/null; then
    echo -e "${RED}❌ Redis is not installed!${NC}"
    echo "Please install Redis first:"
    echo "  Ubuntu/Debian: sudo apt-get install redis-server"
    echo "  Windows WSL: sudo apt-get install redis-server"
    exit 1
fi

# Check if Rust is installed
if ! command -v cargo &> /dev/null; then
    echo -e "${RED}❌ Rust/Cargo is not installed!${NC}"
    echo "Please install Rust from: https://rustup.rs/"
    exit 1
fi

# Kill any existing processes
echo -e "${YELLOW}🔄 Cleaning up existing processes...${NC}"
pkill -f "redis-server" 2>/dev/null
pkill -f "ml_worker.py" 2>/dev/null
pkill -f "content-analysis-api" 2>/dev/null
sleep 2

# Start Redis
echo -e "${GREEN}1. Starting Redis server...${NC}"
redis-server --daemonize yes --port 6379 --bind 127.0.0.1
sleep 2

# Check Redis is running
if redis-cli ping > /dev/null 2>&1; then
    echo -e "${GREEN}✓ Redis is running${NC}"
else
    echo -e "${RED}❌ Redis failed to start${NC}"
    exit 1
fi

# Start Python ML Workers (background)
echo -e "${GREEN}2. Starting ML Workers...${NC}"

# Create logs directory
mkdir -p logs

# Start multiple workers for parallel processing
for i in {0..2}; do
    echo "   Starting ML Worker $i..."
    WORKER_ID=$i REDIS_URL=redis://localhost:6379 python ml_worker.py > logs/worker_$i.log 2>&1 &
    echo "   Worker $i PID: $!"
done

# Give workers time to load models
echo -e "${YELLOW}   Waiting for ML models to load (this may take 20-30 seconds)...${NC}"
sleep 5

# Check if at least one worker is ready
WORKER_READY=false
for i in {1..30}; do
    if redis-cli exists "worker:0:status" > /dev/null 2>&1; then
        WORKER_READY=true
        break
    fi
    echo -n "."
    sleep 1
done

if [ "$WORKER_READY" = true ]; then
    echo -e "\n${GREEN}✓ ML Workers are ready${NC}"
else
    echo -e "\n${YELLOW}⚠ ML Workers may still be loading...${NC}"
fi

# Build and start Rust API server
echo -e "${GREEN}3. Building Rust API server...${NC}"
cd rust-api
cargo build --release
if [ $? -ne 0 ]; then
    echo -e "${RED}❌ Failed to build Rust API${NC}"
    exit 1
fi

echo -e "${GREEN}4. Starting Rust API server...${NC}"
REDIS_URL=redis://127.0.0.1:6379 \
DATABASE_URL=postgresql://user:pass@localhost:5432/content_db \
./target/release/content-analysis-api > ../logs/rust_api.log 2>&1 &
RUST_PID=$!
echo "   Rust API PID: $RUST_PID"
cd ..

# Wait for Rust API to start
sleep 2

# Check if Rust API is running
if curl -s http://localhost:8080/health > /dev/null 2>&1; then
    echo -e "${GREEN}✓ Rust API is running${NC}"
else
    echo -e "${YELLOW}⚠ Rust API may still be starting...${NC}"
fi

echo ""
echo "============================================"
echo -e "${GREEN}✅ All services started!${NC}"
echo ""
echo "Services:"
echo "  • Redis:       redis://localhost:6379"
echo "  • Rust API:    http://localhost:8080"
echo "  • ML Workers:  3 workers running"
echo ""
echo "Endpoints:"
echo "  • Health:      http://localhost:8080/health"
echo "  • Upload:      POST http://localhost:8080/upload"
echo "  • Status:      GET http://localhost:8080/analysis/{job_id}"
echo "  • Progress:    GET http://localhost:8080/analysis/{job_id}/progress"
echo ""
echo "Logs:"
echo "  • ML Workers:  logs/worker_*.log"
echo "  • Rust API:    logs/rust_api.log"
echo ""
echo "To stop all services, run: ./stop_services.sh"
echo "============================================"