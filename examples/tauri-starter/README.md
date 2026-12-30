# Zgy UI Kit — Minimal Tauri + Vue 3 Starter

Reference template for hosting `@zgy-ui/vue` inside a frameless Tauri desktop window using Liquid Glass / Flat themes and `ZTitleBar`.

> **Note**: This directory is an independent reference template and is not included in the root `web/` pnpm workspace. Native Rust / Tauri compilation (`cargo tauri dev` / `build`) is not executed in CI or this repository's validation suite.

## Quick Start

```bash
npm install
npm run dev          # Vite frontend preview
# Requires Rust toolchain + Tauri CLI for native window:
npx tauri dev
```

Replace the workspace version specifiers (`@zgy-ui/vue`, `@zgy-ui/tokens`) with your published registry version or local tarball path.
