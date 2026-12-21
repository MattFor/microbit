# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Fixed

- The board shows the question that the agent really asks. Before, a command that held the words "Do you want to …?" could show another action.
- A control character in a command no longer stops the program on the board.

## [1.0.1] - 20:30 CET 13-12-2026

### Fixed

- The daemon finds boards whose newer DAPLink firmware gives the USB serial port another name.

## [1.0.0] - 20:17 CET 13-12-2026

### Added

- Firmware for two micro:bit V1 boards: one on USB, one on batteries, linked by radio. `A+B` switches each between the agent panel and the effects.
- `bitdeck` daemon. `B` accepts the oldest waiting Claude Code, Codex or Vibe prompt, whichever window has focus. The panel shows the agents, their tool calls, a usage gauge and system bars.
- 73 effects drawn on the PC. Most of them react to the load, the agents and their tool calls.
- `bitdeck flash`, `bitdeck put` and `bitdeck ping`.
- Settings in a JSON file named by `BITDECK_CONFIG`. Without one, the daemon uses neutral defaults.

[1.0.1]: https://github.com/MattFor/microbit/releases/tag/v1.0.1
[1.0.0]: https://github.com/MattFor/microbit/releases/tag/v1.0.0
