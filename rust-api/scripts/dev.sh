#!/bin/bash

# Development script with hot reload for Rust API
# This script uses cargo-watch for automatic recompilation on file changes

echo "✓ Starting Rust API with hot reload..."
echo "✓ Watching for changes in src/ directory"
echo ""

# Check if cargo-watch is installed
if ! command -v cargo-watch &> /dev/null; then
    echo "cargo-watch is not installed. Installing..."
    cargo install cargo-watch
fi

# Set environment variables for development
export RUST_LOG=info
export RUST_BACKTRACE=1
export ENABLE_NATIVE_FALLBACK=true
export WORKER_POOL_SIZE=4

# Function to handle cleanup on exit
cleanup() {
    echo ""
    echo "✓ Shutting down development server..."
    exit 0
}

# Set up trap for clean exit
trap cleanup INT TERM

# Run cargo-watch with the following options:
# -x run: Execute 'cargo run' on changes
# -w src: Watch the src directory
# -w Cargo.toml: Also watch Cargo.toml for dependency changes
# -c: Clear the screen before each run
# -q: Quiet mode (less verbose output from cargo-watch itself)
echo "Starting cargo-watch..."
echo "Press Ctrl+C to stop"
echo "----------------------------------------"

cargo watch -c -q -w src -w Cargo.toml -x run