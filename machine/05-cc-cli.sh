#!/bin/bash
# Step 4d, as bench: Claude Code by the native installer at one pinned version
# (https://code.claude.com/docs/en/setup, "Install a specific version"), with
# the background auto-updater off. No session is started and nothing signs in.
#   cat machine/05-cc-cli.sh | wsl.exe -d atrio-bench -u bench -- bash -s
set -euo pipefail
CC_VERSION=2.1.345   # the stable channel's version on 2026-12-17
echo "stable channel now: $(curl -fsSL https://downloads.claude.ai/claude-code-releases/stable)"
echo "latest channel now: $(curl -fsSL https://downloads.claude.ai/claude-code-releases/latest)"
curl -fsSL https://claude.ai/install.sh | bash -s "$CC_VERSION"
mkdir -p ~/.claude
cat > ~/.claude/settings.json <<JSON
{
  "env": {
    "DISABLE_AUTOUPDATER": "1"
  }
}
JSON
echo "~/.claude/settings.json:"; cat ~/.claude/settings.json
grep -q '.local/bin' ~/.bashrc || echo 'export PATH="$HOME/.local/bin:$PATH"' >> ~/.bashrc
CC_BIN="$HOME/.local/bin/claude"
"$CC_BIN" --version
ls -la "$CC_BIN" ~/.local/share/claude/versions/
