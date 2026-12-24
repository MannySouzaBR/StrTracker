#!/usr/bin/env bash
# Roda todas as suítes. Requer: python3, playwright (pip install playwright) e Chrome/Chromium.
set -u; cd "$(dirname "$0")"; fail=0
for t in i18n_check t10 t7 t11 t12 t13 t14 t15 t16 t6 t9; do
  echo "=== $t"; out=$(timeout 300 python3 "$t.py" 2>&1); rc=$?
  echo "$out" | grep -viE "agent-proxy|connect_rejected|Allowed domains|README|android.clients|accounts.google" | tail -25
  if [ $rc -ne 0 ] || echo "$out" | grep -qE "^FAIL|Traceback"; then fail=1; echo "!!! $t falhou"; fi
done
exit $fail
