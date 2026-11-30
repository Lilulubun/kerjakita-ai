#!/usr/bin/env bash
# Smoke check: /healthz, login (cookie sesi), lalu 6 route utama + /assistant.
# Exit non-zero bila ada yang gagal. Butuh DB ter-migrate + seed (id 1 ada).
# Pakai: BASE_URL=http://127.0.0.1:8000 ./scripts/smoke.sh
set -euo pipefail

BASE_URL="${BASE_URL:-http://127.0.0.1:8000}"
HR_EMAIL="${HR_EMAIL:-hr@kerjakita.local}"
HR_PASSWORD="${HR_PASSWORD:-kerjakita-demo}"
SMOKE_PERSON_ID="${SMOKE_PERSON_ID:-1}"
SMOKE_THEME_ID="${SMOKE_THEME_ID:-1}"

command -v curl >/dev/null || { echo "curl tidak ada; pasang curl dulu" >&2; exit 2; }

jar="$(mktemp)"
trap 'rm -f "$jar"' EXIT
failed=0

report() { # status name detail
  if [ "$1" = ok ]; then
    printf 'ok   %-16s %s\n' "$2" "$3"
  else
    printf 'FAIL %-16s %s\n' "$2" "$3"
    failed=1
  fi
}

get_code() { # url -> http code
  curl -sS -o /dev/null -w '%{http_code}' -b "$jar" -c "$jar" "$1"
}

# 1. healthz
body="$(curl -sS -b "$jar" -c "$jar" "$BASE_URL/healthz" || true)"
code="$(get_code "$BASE_URL/healthz")"
if [ "$code" = 200 ] && printf '%s' "$body" | grep -q '"ok"'; then
  report ok healthz "$code"
else
  report fail healthz "$code $body"
fi

# 2. login: form 200 (ambil csrf), submit 303 (cookie tersimpan di $jar)
login_page="$(curl -sS -b "$jar" -c "$jar" -w '\n%{http_code}' "$BASE_URL/login")"
code="$(printf '%s' "$login_page" | tail -n1)"
csrf="$(printf '%s' "$login_page" | tr '\n' ' ' | sed -n 's/.*name="csrf_token"[[:space:]]*value="\([^"]*\)".*/\1/p' | head -n1)"
[ "$code" = 200 ] && report ok login-form "$code" || report fail login-form "$code"
[ -n "$csrf" ] || { report fail login-csrf "csrf token tidak ditemukan"; csrf=""; }

code="$(curl -sS -o /dev/null -w '%{http_code}' -b "$jar" -c "$jar" \
  -d "email=$HR_EMAIL" -d "password=$HR_PASSWORD" -d "csrf_token=$csrf" "$BASE_URL/login")"
[ "$code" = 303 ] && report ok login-post "$code" || report fail login-post "$code"

# 3. route utama dengan sesi HR
for path in / /employees "/employees/$SMOKE_PERSON_ID" "/themes/$SMOKE_THEME_ID" \
  /evidence /imports /assistant; do
  code="$(get_code "$BASE_URL$path")"
  [ "$code" = 200 ] && report ok "$path" "$code" || report fail "$path" "$code"
done

if [ "$failed" -ne 0 ]; then
  echo "smoke gagal" >&2
  exit 1
fi
echo "smoke ok"
