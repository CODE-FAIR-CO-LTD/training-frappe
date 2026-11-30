#!/usr/bin/env bash
# Verify one practice exercise end to end:
#   1. on the BASELINE the exercise test must FAIL (the feature does not exist yet),
#   2. with the reference solution (instructor/solutions/<ex>/files) it must PASS,
#   3. the baseline is restored afterwards.
#
# Usage:
#   instructor/tools/verify_exercise.sh ex09 test_ex09_reassign_technician
#
# Environment variables:
#   APP_DIR  the factory_training app directory INSIDE the bench, as seen from this machine.
#            It must be a COPY of this repository (it is overwritten with rsync --delete).
#   BENCH    command that runs `bench` in the bench directory. Default: "bench".
#            Frappe Manager example:
#            BENCH="docker exec -i -u frappe -w /workspace/frappe-bench fm__factory-training_localhost__frappe bench"
#   SITE     test site with allow_tests enabled. Default: ft-test.localhost
#
# Never point APP_DIR at your working copy or SITE at a site with real data.
set -euo pipefail

EX="${1:?exercise id, e.g. ex09}"
MODULE="${2:?test module name, e.g. test_ex09_reassign_technician}"
REPO="$(cd "$(dirname "$0")/../.." && pwd)"
APP_DIR="${APP_DIR:?set APP_DIR to the bench copy of the app}"
BENCH="${BENCH:-bench}"
SITE="${SITE:-ft-test.localhost}"
SOLUTION="$REPO/instructor/solutions/$EX/files"
TEST_PATH="factory_training.exercises.tests.$MODULE"

[ -d "$SOLUTION" ] || { echo "No solution files in $SOLUTION"; exit 2; }
if [ "$(cd "$APP_DIR" && pwd -P)" = "$(cd "$REPO" && pwd -P)" ]; then
	echo "APP_DIR is this repository itself - refusing to overwrite it."; exit 2
fi

mirror_repo() {
	rsync -a --delete --delete-excluded --exclude .git --exclude .claude --exclude node_modules \
		--exclude __pycache__ --exclude '*.egg-info' "$REPO/" "$APP_DIR/"
}

needs_migrate() { find "$SOLUTION" -name '*.json' -o -name hooks.py | grep -q .; }

run_test() { $BENCH --site "$SITE" run-tests --module "$TEST_PATH" > /tmp/ft_verify_$$.log 2>&1; }

summary() { grep -E '^Ran |^OK|^FAILED' /tmp/ft_verify_$$.log | tr '\n' ' '; }

echo "== $EX ($MODULE)"
mirror_repo
needs_migrate && $BENCH --site "$SITE" migrate > /dev/null 2>&1
$BENCH --site "$SITE" set-config enable_exercise_tests 1 > /dev/null

if run_test; then baseline="PASSED (unexpected)"; else baseline="FAILED (expected)"; fi
echo "   baseline : $baseline  $(summary)"

cp -R "$SOLUTION/." "$APP_DIR/"
needs_migrate && $BENCH --site "$SITE" migrate > /dev/null 2>&1
if run_test; then solution="PASSED (expected)"; else solution="FAILED (unexpected)"; fi
echo "   solution : $solution  $(summary)"
[ "$solution" = "FAILED (unexpected)" ] && grep -E '^ (ERROR|FAIL) |Error:|Exception:' /tmp/ft_verify_$$.log | head -20

mirror_repo
needs_migrate && $BENCH --site "$SITE" migrate > /dev/null 2>&1
$BENCH --site "$SITE" set-config enable_exercise_tests 0 > /dev/null
rm -f /tmp/ft_verify_$$.log

[ "$baseline" = "FAILED (expected)" ] && [ "$solution" = "PASSED (expected)" ]
