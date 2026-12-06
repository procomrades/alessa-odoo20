#!/bin/bash
# Start one Odoo server per Alessa demo database, each on its own port.
#   alessa_contracting  8210
#   alessa_aluminium    8211
#   alessa_kitchens     8212
# Each is pinned to its own database with --db-filter, so the login page goes
# straight in instead of asking which database.
set -u
ROOT=/Users/loaielbon/Odoo/V20
source "$ROOT/odoo-20-env/bin/activate"
export PYTHONPATH="$ROOT/odoo:${PYTHONPATH:-}"
cd "$ROOT/odoo"

pkill -f "odoo-alessa.conf" 2>/dev/null
sleep 3

start() {
    local db=$1 http=$2 gevent=$3
    nohup python3 -m odoo -c ../conf/odoo-alessa.conf \
        -d "$db" --db-filter="^${db}$" \
        --http-port="$http" --gevent-port="$gevent" \
        --log-level=warn > "/tmp/odoo-${db}.log" 2>&1 &
    echo "  $db -> http://127.0.0.1:${http}  (log /tmp/odoo-${db}.log)"
}

echo "starting:"
start alessa_contracting 8210 8280
start alessa_aluminium   8211 8281
start alessa_kitchens    8212 8282

sleep 22
echo
echo "checking:"
for pair in "alessa_contracting 8210" "alessa_aluminium 8211" "alessa_kitchens 8212"; do
    set -- $pair
    code=$(curl -s -o /dev/null -w "%{http_code}" --max-time 10 "http://127.0.0.1:$2/web/login")
    errors=$(grep -ciE "critical|traceback" "/tmp/odoo-$1.log" 2>/dev/null || echo 0)
    printf "  %-20s port %s  http %s  log errors: %s\n" "$1" "$2" "$code" "$errors"
done
