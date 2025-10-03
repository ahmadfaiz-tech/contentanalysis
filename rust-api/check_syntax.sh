#!/bin/bash

echo "Checking Rust syntax without building dependencies..."

# Check syntax only (without building)
cargo check --message-format=short 2>&1 | grep -E "^src/" | head -50

echo ""
echo "Checking for compilation errors in source files..."
cargo rustc --lib -- -Z parse-only 2>&1 || true