#!/bin/zsh
# The three Alessa demo companies, on the ports they are always checked on.
#
#   setup/serve_demo.sh          start them, after stopping whatever holds the ports
#   setup/serve_demo.sh stop     stop them and leave the ports free
#
# It stops by port rather than by matching a command line. A server started
# from a different directory reads as `-m odoo -c ../conf/odoo-alessa.conf`
# instead of `odoo/odoo-bin -c conf/odoo-alessa.conf`, so a pattern kill
# misses it, the port stays held, the replacement dies unable to bind - and
# the port answers 200 the whole time, from the old code. An afternoon was
# spent believing restarts that never happened. Whatever holds the port is
# what has to go, whatever it calls itself.
#
# This replaced setup/start_servers.sh, which did the same job and which I
# did not notice before writing this: it killed by `pkill -f odoo-alessa.conf`,
# the pattern that misses a server started from another directory, and it
# trusted the HTTP 200 it read. Its one better idea, --db-filter, is kept.
#
# It runs in the foreground and keeps running: the three servers are its
# children, so closing it closes them. Background it if you want the shell
# back.

ROOT=/Users/loaielbon/Odoo/V20
CONF=$ROOT/conf/odoo-alessa.conf
PY=$ROOT/odoo-20-env/bin/python3
LOGS=$ROOT/conf/logs

# database  http  gevent
COMPANIES=(
    "alessa_contracting 8210 8280"
    "alessa_aluminium   8211 8281"
    "alessa_kitchens    8212 8282"
)

ports_list() {
    local ports=()
    for row in $COMPANIES; do
        set -- $=row
        ports+=($2 $3)
    done
    # one -i argument, comma separated and with no leading comma: lsof
    # takes "-ti,8210" as a malformed address and quietly matches nothing,
    # which is the same silence as a free port
    print ${(j:,:)ports}
}

free_the_ports() {
    local ports=$(ports_list)
    local held=$(lsof -ti:${ports} 2>/dev/null | sort -u)
    [[ -z "$held" ]] && return 0
    print "stopping $(print $held | wc -w | tr -d ' ') process(es) holding the ports"
    kill $=held 2>/dev/null
    for _ in {1..10}; do
        sleep 1
        [[ -z "$(lsof -ti:${ports} 2>/dev/null)" ]] && return 0
    done
    # a server that ignored the request is still a server on the port
    print "forcing: $(lsof -ti:${ports} 2>/dev/null | tr '\n' ' ')"
    kill -9 $(lsof -ti:${ports} 2>/dev/null) 2>/dev/null
    sleep 2
}

free_the_ports
if [[ "$1" == "stop" ]]; then
    print "ports free"
    exit 0
fi

mkdir -p $LOGS
cd $ROOT || exit 1
ours=()
for row in $COMPANIES; do
    set -- $=row
    print "$1 on $2"
    # --db-filter: the login page goes straight into this database instead
    # of asking which one, which matters when three are up at once
    $PY odoo/odoo-bin -c $CONF -d $1 --db-filter="^$1\$" \
        --http-port=$2 --gevent-port=$3 > $LOGS/$1.log 2>&1 &
    ours+=($!)
done

print "\nwaiting for them to answer"
failed=0
for row in $COMPANIES; do
    set -- $=row
    for _ in {1..40}; do
        code=$(curl -s -o /dev/null -w '%{http_code}' -m 5 \
               http://127.0.0.1:$2/web/login)
        [[ "$code" == "200" ]] && break
        sleep 3
    done
    # a 200 from somebody else's server is not this script succeeding: the
    # whole point is that a stale server answers exactly like a fresh one
    holder=$(lsof -ti:$2 2>/dev/null | head -1)
    if [[ -n "$holder" ]] && (( ! ${ours[(Ie)$holder]} )); then
        print "  $1  http://127.0.0.1:$2  ANSWERED BY PID $holder, NOT OURS"
        failed=1
    else
        local bad=$(grep -ciE "critical|traceback" $LOGS/$1.log 2>/dev/null)
        print "  $1  http://127.0.0.1:$2  $code  (أخطاء السجل: ${bad:-0})"
        [[ "$code" == "200" ]] || failed=1
    fi
done
(( failed )) && print "\nnot every port is ours: nothing above can be trusted"

print "\nlogs in $LOGS - ctrl-c stops all three"
wait
