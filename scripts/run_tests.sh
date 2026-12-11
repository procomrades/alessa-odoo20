#!/usr/bin/env bash
#
# Run the suite of every alessa_* module on alessa_contracting.
#
# Written because three upgrades in a row died on "canceling statement due
# to lock timeout" and the first guess was wrong each time. A running demo
# server holds locks on the database; so does a crashed one, and so does an
# earlier test run of your own that is still sitting there idle in a
# transaction. The second and third are invisible unless you look, and the
# symptom is identical to the first. So this looks before it runs, names
# what it found, and refuses rather than failing eight minutes later with a
# message that does not say why.
#
#   scripts/run_tests.sh                  # every installed alessa_* module
#   scripts/run_tests.sh alessa_tender_management alessa_project_bonds
#   STOP_SERVERS=1 scripts/run_tests.sh   # stop the demo servers first
#   DB=alessa_aluminium scripts/run_tests.sh
#
# Exit codes: 0 all passed, 1 a test failed, 2 refused to start.

set -uo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"   # /Users/.../V20
ADDONS="$ROOT/V20-addons/Alessa"
PYTHON="$ROOT/odoo-20-env/bin/python"
ODOO_BIN="$ROOT/odoo/odoo-bin"
CONF="$ROOT/conf/odoo-alessa.conf"
DB="${DB:-alessa_contracting}"
PORTS=(8210 8211 8212)
# Not the conf's port: --no-http still binds the gevent/http thread on some
# runs, and binding a port a demo server holds kills the run before a single
# test executes.
TEST_PORT="${TEST_PORT:-8299}"
LOG="${LOG:-/tmp/alessa-tests.log}"
STOP_SERVERS="${STOP_SERVERS:-0}"

red()  { printf '\033[31m%s\033[0m\n' "$*"; }
green(){ printf '\033[32m%s\033[0m\n' "$*"; }
warn() { printf '\033[33m%s\033[0m\n' "$*"; }

for path in "$PYTHON" "$ODOO_BIN" "$CONF"; do
    [ -e "$path" ] || { red "missing: $path"; exit 2; }
done

# ── 1. who is holding the database ──────────────────────────────────────
echo "== sessions on $DB"
sessions=$(psql -d postgres -tAc "
    select pid || ' ' || coalesce(state, '?') || ' ' || coalesce(application_name, '-')
      from pg_stat_activity
     where datname = '$DB' and pid <> pg_backend_pid()" 2>/dev/null)

if [ -n "$sessions" ]; then
    echo "$sessions" | sed 's/^/   /'
else
    echo "   none"
fi

idle=$(psql -d postgres -tAc "
    select count(*) from pg_stat_activity
     where datname = '$DB' and state = 'idle in transaction'" 2>/dev/null || echo 0)
if [ "${idle:-0}" -gt 0 ]; then
    red "$idle session(s) idle in transaction on $DB."
    red "That is a crashed or hung Odoo - often an earlier test run of your"
    red "own. It holds locks and the upgrade will die on a lock timeout."
    psql -d postgres -tAc "
        select '   kill ' || pid || '  (' || coalesce(application_name,'-') || ')'
          from pg_stat_activity
         where datname = '$DB' and state = 'idle in transaction'"
    exit 2
fi

# ── 2. the demo servers ─────────────────────────────────────────────────
echo "== demo servers"
holders=()
for port in "${PORTS[@]}"; do
    pid=$(lsof -ti "tcp:$port" 2>/dev/null | head -1)
    if [ -n "$pid" ]; then
        echo "   $port held by pid $pid"
        holders+=("$pid")
    else
        echo "   $port free"
    fi
done

if [ "${#holders[@]}" -gt 0 ]; then
    if [ "$STOP_SERVERS" = "1" ]; then
        warn "stopping ${#holders[@]} demo server(s)"
        # By pid from lsof, not by command line: pkill misses a server that
        # took its port from the conf rather than from an argument.
        kill "${holders[@]}" 2>/dev/null
        for _ in 1 2 3 4 5 6 7 8 9 10; do
            sleep 1
            still=$(for port in "${PORTS[@]}"; do
                        lsof -ti "tcp:$port" 2>/dev/null
                    done | sort -u)
            [ -z "$still" ] && break
        done
        still=$(for port in "${PORTS[@]}"; do
                    lsof -ti "tcp:$port" 2>/dev/null
                done | sort -u)
        if [ -n "$still" ]; then
            warn "forcing: $still"
            echo "$still" | xargs kill -9 2>/dev/null
            sleep 1
        fi
        green "   servers stopped - restart with setup/serve_demo.sh"
    else
        warn "The demo servers are running. They hold locks on $DB and the"
        warn "upgrade will probably die on a lock timeout."
        warn "Re-run with STOP_SERVERS=1 to stop them first, or stop them"
        warn "yourself and run again."
        exit 2
    fi
fi

# ── 3. what to test ─────────────────────────────────────────────────────
if [ "$#" -gt 0 ]; then
    MODULES="$(IFS=,; echo "$*")"
else
    # Installed ones only. A module absent from this database reports
    # "0 of 0 tests" and an exit code of zero, which reads as a pass.
    MODULES=$(psql -d "$DB" -tAc "
        select string_agg(name, ',' order by name)
          from ir_module_module
         where name like 'alessa\_%' and state = 'installed'" 2>/dev/null)
fi

if [ -z "${MODULES:-}" ]; then
    red "no alessa_* modules installed on $DB"
    exit 2
fi
count=$(echo "$MODULES" | tr ',' '\n' | grep -c .)
echo "== testing $count module(s) on $DB"

# ── 4. run ──────────────────────────────────────────────────────────────
"$PYTHON" "$ODOO_BIN" \
    -c "$CONF" -d "$DB" -u "$MODULES" \
    --test-enable --stop-after-init --no-http --http-port="$TEST_PORT" \
    > "$LOG" 2>&1
status=$?

ran=$(grep -cE "Starting Test" "$LOG")
result=$(grep -E "odoo.tests.result" "$LOG" | tail -1)

echo
echo "== result ($ran test(s) started, log: $LOG)"
if [ -n "$result" ]; then
    echo "   ${result#*odoo.tests.result: }"
fi
# Only the test reporter's own lines. A plain grep for ERROR also catches
# the IntegrityError that every test asserting a constraint logs on its way
# past, which reads exactly like a failure and is the opposite of one.
grep -E "FAIL: |Error: odoo\.addons|^ERROR: Test" "$LOG" | tail -20

# Read the count, not only the exit code: a run that starts no tests at all
# exits zero, and so does one whose module list was wrong.
if [ "$status" -ne 0 ]; then
    red "FAILED"
    exit 1
fi
if [ "$ran" -eq 0 ]; then
    red "no tests ran - check the module list"
    exit 1
fi
green "PASSED - $ran test(s)"
