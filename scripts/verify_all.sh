#!/usr/bin/env bash
set -euo pipefail

echo "=== Running Backend Pytest Suite ==="
(cd backend && pytest -v)

echo "=== Running Frontend Typecheck & Production Build ==="
(cd frontend && npm run build)

echo "=== Running Frontend Vitest Suite ==="
(cd frontend && npm test)
