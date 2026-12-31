# Microbit

[![CI](https://github.com/MattFor/microbit/actions/workflows/ci.yml/badge.svg)](https://github.com/MattFor/microbit/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/MattFor/microbit)](https://github.com/MattFor/microbit/releases/latest)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
![|](https://img.shields.io/badge/-6e7681?style=flat)
[![Discord](https://img.shields.io/badge/Discord-5865F2?logo=discord&logoColor=white)](https://discord.gg/T2yNra8A9x)
[![Ko-fi](https://img.shields.io/badge/Ko--fi-FF5E5B?logo=kofi&logoColor=white)](https://ko-fi.com/mattfor)

Firmware and PC daemon for bitdeck, two BBC micro:bit V1 boards that work as a desk panel for coding agents.

![Two micro:bit V1 boards on a desk: the left showing the agent panel and usage gauge, the right playing an effect](docs/images/bitdeck.gif)

## Features

- Accept the oldest waiting agent prompt (Claude Code, Codex, Vibe) with one button, whichever window has focus.
- Show every agent and subagent on the 5x5 display. Each tool call falls as a drop under the agent that made it.
- Show one usage gauge, and bars for CPU, RAM, GPU and heat when no agent works.
- Run the second board on batteries, linked by radio. While you are away from the PC, it beeps for agents, notifications and long builds.
- Play 73 effects drawn on the PC: self-playing games and puzzles, fireworks, clocks, and a spectrum of what the PC plays. Most of them react to the load, the agents and their tool calls.

## Requirements

This is a personal project, built for one PC. Only part of it works on other machines.

- Two micro:bit V1 boards with MicroPython 1.0.1, and `uflash`.
- Linux with X11, Python 3.11 or later, tmux (the agents must run in tmux panes), `pactl`, `parec` and `xdotool`.
- From other repos: [`agent-top`](https://github.com/MattFor/agent-top) (the agent list) and `claude-usage` from [agent-tools](https://github.com/MattFor/agent-tools) (Claude's limit). Not public: `audio-toggle` (the `A` button) and `claude-notify` (agent events). Without them, the agent rows and the gauge stay empty. The effects, the system bars and the prompt accept still work.

## Install

```sh
git clone https://github.com/MattFor/microbit.git
cd microbit
./bitdeck flash   # writes the firmware to every board on USB
./bitdeck         # the daemon: start it at login
```

Stop the daemon before you flash. `./bitdeck put` writes only `dio.py` and `dloop.py` and keeps each board's saved `A+B` choices.

## Usage

- `A+B` switches between effects and the panel. Each board keeps one choice for USB power and one for batteries, also after a reset. Hold `A+B` to turn the display off or on.
- Panel: `A` switches the audio output, `B` accepts the waiting prompt, hold `B` scrolls what is waiting. Only a board on USB accepts. A `B` by radio gets a cross, because any micro:bit in range could send it.
- Effects: `A` and `B` pick the next and previous effect.
- `./bitdeck ping` beeps the board on batteries, for example at the end of a script.

### Settings

`private/bitdeck.json` holds my own settings, encrypted with git-crypt. Without the key, the daemon uses its defaults. To set your own, point `BITDECK_CONFIG` at a JSON file:

```json
{"sink": "usb"}
```

`sink` is a part of the name of the audio output that lights the last pixel of the bottom row.

### Files

- `bitdeck`: the PC daemon. It draws the panel and the effects, streams them to the boards and flashes them.
- `deck.py`: `main.py` on the boards, a stub that loads the other two.
- `dio.py`: the serial and radio link to the PC.
- `dloop.py`: buttons, drawing and the main loop.
- `fx.py`: the older effects firmware that ran on a board alone.

## Building

```sh
python3 test_deck.py      # the firmware against a fake micro:bit
./bitdeck --selftest      # the daemon
```

Keep the firmware free of f-strings and `:=`. A board has about 9 KB of free RAM.

## Contributing

Run `ruff format .`, `ruff check .` and both tests before you push.

## License

MIT, see [LICENSE](LICENSE). By [MattFor](https://github.com/MattFor).
