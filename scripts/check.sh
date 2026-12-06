#!/bin/sh
set -eu

ROOT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
cd "$ROOT_DIR"
PYTHON=${PYTHON:-python3}

run_tests() {
  directory=$1
  pattern=$2
  printf '\n== unittest: %s (%s) ==\n' "$directory" "$pattern"
  "$PYTHON" -m unittest discover -s "$directory" -p "$pattern"
}

printf 'Python: '
"$PYTHON" --version
run_tests 02_MQTT_Security 'test_*.py'
run_tests 03_Application_Security 'test_*.py'
run_tests 03_Application_Security 'security_test.py'
run_tests 04_Availability 'test_*.py'
run_tests 07_Data_Protection 'test_*.py'

printf '\n== py_compile ==\n'
"$PYTHON" -m compileall -q -x '/\.venv/' .
printf 'PASS: Python sources compile\n'

printf '\n== local secret-pattern scan ==\n'
secret_pattern="-----BEGIN (RSA |EC |OPENSSH )?PRIVATE KEY-----|gh[pousr]_[A-Za-z0-9]{30,}|AKIA[0-9A-Z]{16}|(password|token)[[:space:]]*[:=][[:space:]]*[\"'][A-Za-z0-9/+_=.-]{20,}[\"']"
if matches=$(find . \
  -type d \( -name .git -o -name .venv -o -name __pycache__ -o -name certs -o -name data \) -prune \
  -o -type f ! -name '*.pyc' \
  -exec sh -c '
    pattern=$1
    shift
    grep -nE -e "$pattern" "$@"
    grep_status=$?
    if [ "$grep_status" -eq 1 ]; then
      exit 0
    fi
    exit "$grep_status"
  ' sh "$secret_pattern" {} + 2>&1); then
  if [ -n "$matches" ]; then
    printf 'FAIL: possible secret pattern found\n%s\n' "$matches" >&2
    exit 1
  fi
elif [ -n "$matches" ]; then
  printf 'FAIL: secret scan could not complete\n%s\n' "$matches" >&2
  exit 1
else
  printf 'FAIL: secret scan could not complete\n' >&2
  exit 1
fi
printf 'PASS: no configured secret patterns found\n'
printf '\nSUMMARY: all local tests, compilation and secret-pattern scan passed\n'
