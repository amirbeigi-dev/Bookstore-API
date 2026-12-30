#!/usr/bin/env bash
# Checks a running copy: ./tests/smoke.sh http://localhost:8080
set -euo pipefail
base=${1:-http://localhost:8080}
book='{"isbn": "978-0261103573", "title": "The Fellowship of the Ring"}'

expect() {  # expect <status> <curl arguments...>
  local want=$1 got
  shift
  got=$(curl -s -o /dev/null -w '%{http_code}' "$@")
  if [ "$got" != "$want" ]; then
    echo "FAIL $*: expected $want, got $got"
    exit 1
  fi
  echo "ok   $want $*"
}

expect 200 "$base/health"
expect 200 "$base/books/978-0441172719"   # from the sample books
expect 201 -X POST "$base/books" -H 'Content-Type: application/json' -d "$book"
expect 409 -X POST "$base/books" -H 'Content-Type: application/json' -d "$book"
expect 200 "$base/books/978-0261103573"
expect 204 -X DELETE "$base/books/978-0261103573"
expect 404 "$base/books/978-0261103573"
