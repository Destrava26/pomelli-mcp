# pomelli-mcp

**Unofficial MCP server for [Google Pomelli](https://labs.google.com/pomelli)** — automate brand identity generation directly from Claude Code or any MCP-compatible AI client.

> Google Pomelli is a brand identity tool in Google Labs. Since no official API exists yet, this MCP server drives the web interface via Playwright.

---

## Features

- `login` — Google OAuth via visible browser (saves session)
- `status` — Check if session is active
- `list_brands` — List your Pomelli brand projects
- `create_brand` — Create a new brand project
- `get_brand_kit` — Extract colors, fonts and assets from a brand
- `generate_content` — Generate on-brand content via prompt
- `snapshot` — Debug: map interactive elements on current page
- `screenshot` — Debug: capture current Pomelli state

---

## Install

```bash
# 1. Clone
git clone https://github.com/Destrava26/pomelli-mcp
cd pomelli-mcp

# 2. Install dependencies
pip install -r requirements.txt
playwright install chromium

# 3. Configure Claude Code
# Add to ~/.claude/settings.json:
```

```json
{
  "mcpServers": {
    "pomelli": {
      "command": "python3",
      "args": ["/absolute/path/to/pomelli-mcp/server.py"]
    }
  }
}
```

---

## First use

1. In Claude Code, run: `login` tool → browser opens
2. Log in with your Google account
3. Session is saved to `~/.pomelli-mcp/cookies.json`
4. All subsequent calls reuse the session automatically

---

## Example prompts (Claude Code)

```
Create a brand for "Triagem" — a medical triage SaaS
Get the brand kit for the current project
Generate a LinkedIn post for product launch
Take a screenshot of the current Pomelli state
```

---

## Architecture

```
Claude Code ──(stdio)──► server.py (FastMCP)
                              │
                         pomelli_client.py (Playwright)
                              │
                    labs.google.com/pomelli (Chromium headless)
```

**Why Playwright?** Google Pomelli has no public API as of April 2026. This MCP automates the web interface. When Google releases an official API, this project will migrate to it.

---

## API monitoring

The `scripts/check_api_news.py` script runs weekly to detect if Google releases an official Pomelli API. Reports are saved to `reports/`.

```bash
python3 scripts/check_api_news.py
```

---

## Limitations

- Requires Google account with Pomelli access
- Selector-based automation: may break if Pomelli UI changes
- One session at a time (single browser instance)
- Google Labs tools may change frequently

---

## Contributing

Issues and PRs welcome — especially:
- Updated selectors when Pomelli UI changes
- Migration to official API when available
- New tools (export to Figma, download assets, etc.)

---

## License

MIT

---

*Not affiliated with Google. Google Pomelli is a product of Google Labs.*
