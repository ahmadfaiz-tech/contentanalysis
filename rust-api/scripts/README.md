# Development Scripts

## Hot Reload Development Server

These scripts provide automatic hot reload functionality for the Rust API, automatically recompiling and restarting the server when source files change.

### Prerequisites

The scripts will automatically install `cargo-watch` if it's not already installed.

### Usage

#### Linux/macOS/WSL:
```bash
cd rust-api
chmod +x scripts/dev.sh
./scripts/dev.sh
```

#### Windows:
```cmd
cd rust-api
scripts\dev.bat
```

### Features

- ✓ Automatically detects file changes in `src/` directory
- ✓ Monitors `Cargo.toml` for dependency changes
- ✓ Clears screen before each rebuild for better readability
- ✓ Sets up development environment variables
- ✓ Configures worker pool with 4 workers by default

### Environment Variables

The scripts automatically set the following environment variables:

- `RUST_LOG=info` - Enable info-level logging
- `RUST_BACKTRACE=1` - Enable backtrace on panic
- `ENABLE_NATIVE_FALLBACK=true` - Enable native ML analyzers
- `WORKER_POOL_SIZE=4` - Configure 4 concurrent workers

### Manual Installation

If you prefer to install cargo-watch manually:

```bash
cargo install cargo-watch
```

### Direct Usage

You can also run cargo-watch directly:

```bash
cargo watch -c -q -w src -w Cargo.toml -x run
```

### Tips

1. The server will restart automatically when you save changes
2. Compilation errors will be displayed in the terminal
3. Press `Ctrl+C` to stop the development server
4. The worker pool enables concurrent processing of multiple video analyses

### Troubleshooting

If hot reload isn't working:
1. Ensure cargo-watch is installed: `cargo install cargo-watch`
2. Check that you're in the `rust-api` directory
3. Verify file permissions for the script
4. Try running cargo-watch directly with the command above