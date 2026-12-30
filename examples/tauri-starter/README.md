# Zgy UI Kit — Minimal Tauri v2 + Vue 3 Starter

Reference template for hosting `@zgy-ui/vue` inside a frameless Tauri v2 desktop window using Liquid Glass / Flat themes and `ZTitleBar`.

> **Note**: This directory is an independent reference template and is not included in the root `web/` pnpm workspace. Local native Rust / Tauri compilation requires Rust (`cargo` / `rustc`) and platform build tools; CI runs `cargo check` on Ubuntu and Windows via `.github/workflows/ci.yml`.

## Quick Start

Install `@zgy-ui/tokens` and `@zgy-ui/vue` from the GitHub Release `.tgz` packages (or build them locally with `pnpm --dir web pack:release -- --ref HEAD --output ./release-dist`):

```bash
npm install ./release-dist/zgy-ui-tokens-1.19.1.tgz ./release-dist/zgy-ui-vue-1.19.1.tgz
npm run build        # Vite frontend bundle -> dist/
cargo check --manifest-path src-tauri/Cargo.toml
# With Tauri CLI installed:
npx @tauri-apps/cli dev
# or: cargo tauri dev
```
