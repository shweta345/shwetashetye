#!/usr/bin/env bash
# Build script used by Netlify (and locally): lint, record results, build.
# Writes data/health.json so the site can report on its own checks.
set -euo pipefail

VALE_VERSION="3.29.0"
HUGO="${HUGO:-hugo}"

# Full git history gives accurate "last updated" dates (Netlify clones shallow).
git fetch --unshallow --quiet 2>/dev/null || true

# 1. Get Vale if it isn't installed (the Netlify build image does not include it).
if ! command -v vale >/dev/null 2>&1; then
  mkdir -p .bin
  case "$(uname -s)" in
    Darwin) os="macOS" ;;
    *) os="Linux" ;;
  esac
  arch="64-bit"; [ "$(uname -m)" = "arm64" ] && arch="arm64"
  curl -sSL "https://github.com/vale-cli/vale/releases/download/v${VALE_VERSION}/vale_${VALE_VERSION}_${os}_${arch}.tar.gz" | tar -xz -C .bin vale
  export PATH="$PWD/.bin:$PATH"
fi

# 2. Run Vale on all content and count alerts by severity.
vale --output=JSON content > .vale-results.json || true
read -r errors warnings suggestions <<< "$(python3 scripts/vale_counts.py)"
vale_result="${errors} errors, ${warnings} warnings, ${suggestions} suggestions"

commit="${COMMIT_REF:-$(git rev-parse HEAD)}"
status="ok"; [ "$errors" -gt 0 ] && status="fail"

# 3. Record results for the status page and /health.json.
mkdir -p data
cat > data/health.json <<JSON
{
  "generatedAt": "$(date -u +%Y-%m-%dT%H:%M:%SZ)",
  "commit": "${commit:0:7}",
  "status": "${status}",
  "checks": [
    { "id": "vale", "result": "${vale_result}", "description": "Prose lint with the Google developer style guide. Errors block deploys." },
    { "id": "build", "result": "passed", "description": "Hugo builds with no errors." },
    { "id": "e2e", "result": "runs on every pull request", "description": "Playwright: every page loads, internal links resolve, llms.txt and health.json are valid." }
  ]
}
JSON

echo "vale: ${vale_result}"
if [ "$errors" -gt 0 ]; then
  echo "Vale errors found. Fix them before deploying:"
  vale content || true
  exit 1
fi

# 4. Build the site.
"$HUGO" --gc --minify
