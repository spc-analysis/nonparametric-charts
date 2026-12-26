#!/usr/bin/env bash
# Пример 4.15 (книга chakraborti-2019): прогон проверки и артефакты.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO="$(cd "$ROOT/../../.." && pwd)"

# Интерпретатор: PYTHON из окружения, затем .venv репозитория, затем python3.
if [ -z "${PYTHON:-}" ]; then
    if [ -x "$REPO/.venv/bin/python" ]; then
        PYTHON="$REPO/.venv/bin/python"
    else
        PYTHON="python3"
    fi
fi

if ! "$PYTHON" -c "import numpy" >/dev/null 2>&1; then
    echo "[4.15] у $PYTHON нет numpy: установите окружение" >&2
    echo "  poetry install --with dev   # затем: poetry run bash run.sh" >&2
    exit 78
fi

cd "$ROOT"
mkdir -p results/figures

echo "[4.15] verify"

set +e
"$PYTHON" "$ROOT/src/verify.py"
STATUS=$?
set -e

if [ -f "$ROOT/results/values.csv" ]; then
    TOTAL=$(($(wc -l < "$ROOT/results/values.csv") - 1))
    FAILED=$(grep -c ',FAIL$' "$ROOT/results/values.csv" || true)
    echo "[4.15] checks: $TOTAL, failed: $FAILED"
fi

if [ "$STATUS" -ne 0 ]; then
    echo "[4.15] расхождение с книгой, см. results/console.log" >&2
    echo "[4.15] откройте findings.md и зафиксируйте вывод" >&2
    exit "$STATUS"
fi

echo "[4.15] OK"
echo "  console:  results/console.log"
echo "  values:   results/values.csv"
echo "  figures:  results/figures/"
echo "  findings: findings.md (обновите после прогона)"