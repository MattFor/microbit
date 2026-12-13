# Microbit

[![CI](https://github.com/MattFor/microbit/actions/workflows/ci.yml/badge.svg)](https://github.com/MattFor/microbit/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

Firmware for bitdeck, two BBC micro:bit V1 boards that work as a desk panel for coding agents.

![Two micro:bit V1 boards on a desk: the left showing the agent panel and usage gauge, the right playing an effect](docs/images/bitdeck.gif)

## Features

- Accept the oldest waiting agent prompt with one button, whichever window has focus.
- Switch the audio output with the other button.
- Show every agent and subagent on the 5x5 display, with more rows when there are more of them. In the rows left over, each tool call falls as a drop and piles up under the agent that made it.
- On the desk board, show CPU, RAM, GPU and heat as bars in the free rows when no agent works. After 10 minutes away from a terminal or editor, the idle agents give way to the bars too.
- Show one usage gauge: Claude's, or that of the busiest agent (Codex, Copilot or Antigravity) when Claude is idle or used up. Its last LED blinks faster over the last 5%.
- Run the second board on batteries, linked to the first by radio. Unplugged, it switches to the panel by itself and always shows the agents.
- While you are away from the PC, beep the board on batteries for agents, desktop and browser notifications, and long builds that end.
- Show 73 effects drawn on the PC, so the boards hold no effect code. Each board shuffles them and plays every one before any comes back. They include self-playing games and puzzles (snake, falling blocks, bricks, a maze, a knight's tour, towers of disks), fireworks, floating hearts, clocks, gauges, and a spectrum that follows whatever the PC plays.
- Let the effects follow the PC. Each one runs alone, and most also react to CPU, GPU, RAM, heat, network and disk traffic, typing or the mouse. Ants, fireflies and planets stand for the agents, and tool calls drop rain or start new streams. An agent that finishes or asks, a notification, a long build or a usage limit flashes over any effect on both boards.

## Requirements

- Two micro:bit V1 boards with MicroPython 1.0.1 (no f-strings).
- The `bitdeck` host daemon. It lives outside this repo.
- Python 3 for the tests.

## Install

```sh
git clone git@github.com:MattFor/microbit.git
bitdeck flash   # writes deck.py as main.py, plus dio.py and dloop.py, to every board on USB
```

Stop the daemon before you flash. `bitdeck put` writes only `dio.py` and `dloop.py` over serial and keeps each board's saved `A+B` choices.

## Usage

- `A+B` switches between effects and the panel. Each board keeps one choice for USB power and one for batteries, also after a reset. Hold `A+B` to turn the display off or on.
- Panel: `A` switches the audio output, `B` accepts the waiting prompt, hold `B` scrolls what is waiting (or every usage limit). Only a board on USB accepts. On batteries, `B` comes by radio, which any micro:bit in range could fake, so it shows a cross.
- Effects: `A` and `B` pick the next and previous effect.

### Files

- `deck.py`: `main.py`, a stub that loads the other two. A V1 compiles each module on the device.
- `dio.py`: serial and radio link to the PC, pictures and button presses. The wired board shows `F` lines and relays `G` lines to the board on batteries.
- `dloop.py`: buttons, drawing and the main loop.
- `fx.py`: the older effects firmware that ran on the board alone.

## Building

```sh
python3 test_deck.py   # runs the firmware against a fake micro:bit
```

Keep the firmware free of f-strings and `:=`. The board has about 9 KB of free RAM.

## Contributing

Run `ruff format .`, `ruff check .` and the tests before you push.

## License

MIT, see [LICENSE](LICENSE). By [MattFor](https://github.com/MattFor).
