#!/bin/bash
# Installs the daily collection as a macOS launchd job for the current user.
#   ./scripts/install_schedule.sh            install (or reinstall)
#   ./scripts/install_schedule.sh --remove   remove the job
set -eu
PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
LABEL="com.krakow-air-quality.collect"
TARGET="$HOME/Library/LaunchAgents/$LABEL.plist"
DOMAIN="gui/$(id -u)"

launchctl bootout "$DOMAIN/$LABEL" 2>/dev/null || true

if [ "${1:-}" = "--remove" ]; then
    rm -f "$TARGET"
    echo "Removed $LABEL"
    exit 0
fi

mkdir -p "$HOME/Library/LaunchAgents" "$PROJECT_DIR/logs"
chmod +x "$PROJECT_DIR/scripts/run_collect.sh"
sed "s|__PROJECT_DIR__|$PROJECT_DIR|g" "$PROJECT_DIR/scheduling/$LABEL.plist" > "$TARGET"
launchctl bootstrap "$DOMAIN" "$TARGET"
echo "Installed $LABEL: runs every day at 08:10. Check: launchctl print $DOMAIN/$LABEL | head"
echo "Test now:      launchctl kickstart -k $DOMAIN/$LABEL   (then look at logs/collect.log)"
