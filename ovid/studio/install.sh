#!/usr/bin/env bash
# Builds ovid and puts it with its skill where Claude Code looks for skills.
# usage: studio/install.sh [FOLDER]     from the workspace's root
set -euo pipefail
to="${1:-$HOME/.claude/skills/ovid}"
mkdir -p "$to"
python -X utf8 studio/pack.py
python -X utf8 chip/ptx.py
blood build ovid_studio.main --release --lto full -o "$to/ovid.exe"
cp studio/skill/SKILL.md "$to/SKILL.md"
cp tour/fonts/Inter-OFL.txt tour/fonts/JetBrainsMono-OFL.txt "$to/"
# Programs outside this shell want a Windows path.
if command -v cygpath > /dev/null; then to="$(cygpath -m "$to")"; fi
echo "the skill is in $to"
echo "to serve every agent over MCP as well: claude mcp add --scope user ovid -- \"$to/ovid.exe\" mcp"
