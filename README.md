# DaVinci Resolve + Kimi Integration

Edit videos in DaVinci Resolve using natural language commands through Kimi CLI.

Now powered by **GPT Astra 6.3** (`gpt-astra-6.3`): when the built-in regex
parser doesn't understand an instruction, the request falls back to Astra 6.3,
which returns a validated structured command. Regex parsing remains the
default — fast, offline, deterministic — Astra only steps in on a miss.

## Overview

This project provides a bridge between Kimi (Moonshot AI) and DaVinci Resolve, allowing you to control video editing operations using natural language commands.

## Features

- 🎬 Natural language video editing
- 🎞️ Timeline manipulation (cut, trim, split, move clips)
- 🎨 Color grading via text commands
- 🎵 Audio adjustments
- 📤 Export with custom settings
- 🔍 Media pool management

## Architecture

```
┌─────────────┐     ┌──────────────┐     ┌─────────────────┐
│   Kimi CLI  │────▶│   MCP Server │────▶│ DaVinci Resolve │
│  (Natural   │     │  (This Tool) │     │   (Python API)  │
│   Language) │     │              │     │                 │
└─────────────┘     └──────────────┘     └─────────────────┘
```

## Installation

### Prerequisites

1. DaVinci Resolve Studio (Free version has limited Python API access)
2. Python 3.10+
3. Kimi CLI installed

### Setup

1. Clone this repository:
```bash
git clone https://github.com/neel-jay/davinciintegration.git
cd davinciintegration
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Configure Kimi CLI to use the MCP server (see below)

## Configuration

### Add MCP Server to Kimi CLI

Edit your Kimi CLI configuration file (usually `~/.config/kimi-cli/config.toml`):

```toml
[mcp.servers.davinci-resolve]
command = "python"
args = ["/path/to/davinciintegration/mcp_server.py"]
```

Or run the setup script:
```bash
python setup_mcp.py
```

## GPT Astra 6.3 Integration

`astra_client.py` is a dependency-free GPT Astra 6.3 client (any
OpenAI-compatible chat-completions endpoint). Configure it via environment:

| Variable | Required | Default | Purpose |
|---|---|---|---|
| `ASTRA_API_KEY` | Yes, to enable | — | API key for the Astra endpoint |
| `ASTRA_BASE_URL` | No | `https://api.openai.com/v1` | OpenAI-compatible base URL |
| `ASTRA_MODEL` | No | `gpt-astra-6.3` | Model id |
| `ASTRA_TIMEOUT` | No | `30` | Request timeout (seconds) |

Wire it in two places:

```bash
# CLI: Astra fallback for commands the regex parser misses
python davinci_cli.py --astra "make the sunset shot feel warmer and nostalgic"

# MCP: parse_natural_language tool with {"text": "...", "use_astra": true}
```

If `ASTRA_API_KEY` is unset, Astra stays disabled and everything degrades
gracefully to regex-only parsing. See `.env.example`. Tests run fully
offline with a mock transport: `python -m unittest`.

## Usage

Once configured, you can use natural language commands in Kimi CLI:

```bash
kimi "Create a new timeline called 'My Project' and import the video at /path/to/video.mp4"
```

```bash
kimi "Cut the clip at 5 seconds and add a fade-in effect"
```

```bash
kimi "Export the timeline as 1080p MP4 to ~/Desktop/output.mp4"
```

## Available Commands

### Timeline Operations
- Create/delete timelines
- Add/remove clips
- Split/trim/cut clips
- Move clips on timeline
- Add transitions

### Color & Effects
- Apply color grades
- Add Fusion effects
- Adjust brightness/contrast/saturation

### Audio
- Adjust volume
- Add audio effects
- Sync audio with video

### Export
- Export in various formats
- Custom resolution and codec settings
- Batch export

## Examples

See the `examples/` directory for sample workflows.

## Troubleshooting

### DaVinci Resolve Not Found
Make sure DaVinci Resolve is running and the scripting API is enabled:
- Preferences → General → External Scripting Using → Local

### Permission Issues
On macOS/Linux, you may need to grant automation permissions to the script.

## License

MIT License
