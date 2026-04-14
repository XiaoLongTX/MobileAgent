# Mobile-Agent-v3.5 Retained Runtime

This directory is no longer the product entry of the repository. It is now kept as a retained runtime/reference layer for the unified test platform in the repo root.

## Retained directories

- `mobile_use/`: Android device interaction helpers and GUI-Owl style mobile runtime utilities
- `browser_use/`: retained browser agent reference implementation
- `web_benchmark/`: Playwright/browser runtime components used as reference for web automation
- `android_world_v3.5/`: AndroidWorld evaluation/runtime support

## Removed directories

The following subdirectories were intentionally removed from the mainline because they are not part of the unified testing platform:

- `computer_use/`
- `grounding_and_kb/`
- `cookbook/`

## How this directory is used now

The main product code lives in `agent_test_platform/` at the repo root. Use retained files here only when:

- extending Android or Web adapters
- borrowing runtime helpers
- aligning behavior with the existing GUI agent runtime
