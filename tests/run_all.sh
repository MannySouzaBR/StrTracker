#!/usr/bin/env bash
# Roda todas as suítes. Requer: python3, playwright (pip install playwright) e Chrome/Chromium.
set -u; cd "$(dirname "$0")"; fail=0
for t in i18n_check t10 t7 t11 t12 t13 t6 t9; do
  echo "=== $t"; timeout 300 python3 "$t.py" 2>&1 | grep -viE "agent-proxy|connect_rejected|Allowed domains|README|android.clients|accounts.google" | tail -25 || fail=1
done
exit $fail
