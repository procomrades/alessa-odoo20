#!/usr/bin/env bash
#
# Start the production Odoo process.
#
# It refuses more than it starts, on purpose. The development servers and
# this one read the same database directory and the same addons, and the
# mistakes available here are the expensive kind: production started while
# a demo server holds the same database, production started with the
# development conf and its database manager open, or production started
# twice. So everything that can be checked is checked before exec.
#
#   scripts/serve_prod.sh                 # foreground, logs to the conf's logfile
#   scripts/serve_prod.sh --check         # run the checks and exit
#   DB=alessa_aluminium CONF=conf/odoo-alessa-prod-aluminium.conf \
#       scripts/serve_prod.sh
#
# Exit codes: 0 started (or --check passed), 2 refused.

set -uo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"   # /Users/.../V20
PYTHON="$ROOT/odoo-20-env/bin/python"
ODOO_BIN="$ROOT/odoo/odoo-bin"
CONF="${CONF:-$ROOT/conf/odoo-alessa-prod.conf}"
DEV_PORTS=(8210 8211 8212)
CHECK_ONLY=0
[ "${1:-}" = "--check" ] && CHECK_ONLY=1

red()   { printf '\033[31m%s\033[0m\n' "$*"; }
green() { printf '\033[32m%s\033[0m\n' "$*"; }
warn()  { printf '\033[33m%s\033[0m\n' "$*"; }

refuse() { red "REFUSED: $*"; exit 2; }

for path in "$PYTHON" "$ODOO_BIN" "$CONF"; do
    [ -e "$path" ] || refuse "missing $path"
done

setting() {   # setting <key> -- the conf's value, or empty
    grep -E "^[[:space:]]*$1[[:space:]]*=" "$CONF" 2>/dev/null \
        | head -1 | cut -d= -f2- | tr -d ' '
}

PROD_HTTP="$(setting http_port)"
PROD_BUS="$(setting gevent_port)"
PROD_DB="${DB:-$(setting dbfilter | sed 's/[\^$]//g')}"
LOGFILE="$(setting logfile)"

echo "== conf"
printf '   %s\n' "$CONF"
printf '   http %s   bus %s   database %s\n' \
    "${PROD_HTTP:-?}" "${PROD_BUS:-?}" "${PROD_DB:-?}"

# ── 1. this had better not be the development conf ──────────────────────
# The one mistake with no symptom until somebody finds the database
# manager: a production process started with the dev conf answers on 8210
# with list_db on. Checked by what the file says rather than by its name,
# because a copied file keeps its settings and loses its name.
[ "$(setting list_db)" = "False" ] \
    || refuse "$CONF does not set list_db = False. That is the development
         conf, or a production conf that forgot it, and either way the
         database manager would be reachable."

[ "$(setting http_interface)" = "127.0.0.1" ] \
    || refuse "$CONF does not bind 127.0.0.1. Production sits behind nginx
         and must not be reachable directly: proxy_mode trusts the
         X-Forwarded headers, so anything that can reach the port can
         claim any address it likes."

[ -n "$(setting dbfilter)" ] \
    || refuse "$CONF has no dbfilter. With list_db off and no filter the
         process answers with whichever database it finds first, which is
         not a thing to leave to chance across three companies' accounts."

case "$(setting admin_passwd)" in
    '$pbkdf2'*) : ;;
    '')         refuse "$CONF has no admin_passwd." ;;
    COPY_THE_HASH*)
        refuse "$CONF still has the placeholder master password. Copy the
         pbkdf2 hash out of conf/odoo-alessa.conf - it is the same
         credential, hashed." ;;
    *)          refuse "$CONF holds its master password in clear. Hash it:
         the same crypt context Odoo verifies with is in
         odoo.tools.config.crypt_context." ;;
esac
green "   conf checks passed"

# ── 2. the development servers must be stopped ──────────────────────────
echo "== development servers"
busy=()
for port in "${DEV_PORTS[@]}"; do
    pid=$(lsof -ti "tcp:$port" 2>/dev/null | head -1)
    if [ -n "$pid" ]; then
        echo "   $port held by pid $pid"
        busy+=("$port")
    else
        echo "   $port free"
    fi
done
if [ "${#busy[@]}" -gt 0 ]; then
    refuse "the demo servers are running on ${busy[*]}. They hold locks on
         the same databases, and a cron firing in both processes would run
         the same scheduled action twice. Stop them first:
             for p in ${DEV_PORTS[*]}; do lsof -ti tcp:\$p; done | xargs kill"
fi

# ── 3. production must not already be running ───────────────────────────
echo "== production ports"
for port in "$PROD_HTTP" "$PROD_BUS"; do
    [ -n "$port" ] || continue
    pid=$(lsof -ti "tcp:$port" 2>/dev/null | head -1)
    if [ -n "$pid" ]; then
        refuse "port $port is already held by pid $pid. Production is
         running, or something else took the port."
    fi
    echo "   $port free"
done

# ── 4. nobody is sitting in a transaction on the database ───────────────
echo "== sessions on $PROD_DB"
if [ -n "$PROD_DB" ]; then
    sessions=$(psql -d postgres -tAc "
        select pid || ' ' || coalesce(state, '?')
          from pg_stat_activity
         where datname = '$PROD_DB' and pid <> pg_backend_pid()" 2>/dev/null)
    if [ -n "$sessions" ]; then
        echo "$sessions" | sed 's/^/   /'
    else
        echo "   none"
    fi
    idle=$(psql -d postgres -tAc "
        select count(*) from pg_stat_activity
         where datname = '$PROD_DB' and state = 'idle in transaction'" \
        2>/dev/null || echo 0)
    if [ "${idle:-0}" -gt 0 ]; then
        refuse "$idle session(s) idle in transaction on $PROD_DB. That is a
         crashed or hung Odoo holding locks; starting another process on
         top of it produces a server that hangs on the first write.
         Kill it first:
             psql -d postgres -c \"select pid, application_name
                 from pg_stat_activity where datname='$PROD_DB'
                 and state='idle in transaction'\""
    fi
fi

# ── 5. the module tree is what was tested ───────────────────────────────
# A warning, not a refusal: a hotfix applied on the box is sometimes the
# right thing at 2am. But it is said, because the alternative is finding
# out next week that production has been running something nobody tested.
if command -v git >/dev/null 2>&1; then
    cd "$ROOT/V20-addons/Alessa" 2>/dev/null && {
        dirty=$(git status --porcelain 2>/dev/null | wc -l | tr -d ' ')
        head=$(git rev-parse --short HEAD 2>/dev/null)
        tag=$(git describe --tags --exact-match HEAD 2>/dev/null \
              || echo "no tag on this commit")
        echo "== module tree"
        printf '   %s  (%s)\n' "$head" "$tag"
        [ "${dirty:-0}" -gt 0 ] && \
            warn "   $dirty uncommitted change(s): production will run code
         that is not in any commit, so there is no way to say later what
         was running."
    }
    cd - >/dev/null 2>&1 || true
fi

if [ "$CHECK_ONLY" = "1" ]; then
    green "all checks passed - not starting (--check)"
    exit 0
fi

# ── start ────────────────────────────────────────────────────────────────
[ -n "$LOGFILE" ] && mkdir -p "$(dirname "$LOGFILE")"
green "starting production on $PROD_HTTP (bus $PROD_BUS)"
[ -n "$LOGFILE" ] && echo "   logging to $LOGFILE"
echo

# exec, not a background start: launchd must supervise the Odoo process
# itself. A wrapper that forks and exits leaves KeepAlive restarting a
# script that has already finished, over and over, while Odoo is dead.
exec "$PYTHON" "$ODOO_BIN" -c "$CONF"
