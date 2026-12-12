#!/usr/bin/env bash
#
# Daily backup of the three Alessa databases and their filestores.
#
# A database dump on its own is not a backup of this system. The signed
# contracts, the tender documents, the drawing revisions and every
# generated PDF live in the filestore as files on disk; the database holds
# only their checksums. Restore one without the other and every attachment
# in the system is a broken link - and the restore looks like it worked.
# So each run writes a pair, and the pair is what gets kept or dropped.
#
#   scripts/backup.sh                     # all three
#   scripts/backup.sh alessa_contracting  # one
#   DEST=/Volumes/Backups/odoo-kw scripts/backup.sh
#   KEEP=30 scripts/backup.sh
#
# Custom format (-Fc), not plain SQL: it restores with pg_restore, it is
# compressed, and a single table can be pulled out of it without replaying
# the whole file.
#
# DEST defaults to a folder outside this repository and outside the Odoo
# tree, because a backup that lives in the directory it backs up is not one.

set -uo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"   # /Users/.../V20
PG_BIN="${PG_BIN:-/Applications/Postgres.app/Contents/Versions/16/bin}"
# Asked of Odoo rather than guessed. The Linux default is
# ~/.local/share/Odoo, which is what a guess produces and what this script
# first used - and on macOS it is ~/Library/Application Support/Odoo, so
# every run reported "filestore absent" and backed up the databases alone.
# Three such nights would have left three dumps whose every attachment was
# a broken link, and the restore would have looked like it worked.
if [ -z "${FILESTORE:-}" ]; then
    FILESTORE="$(
        "$ROOT/odoo-20-env/bin/python" -c "
import sys, warnings
warnings.filterwarnings('ignore')
sys.path.insert(0, '$ROOT/odoo')
from odoo.tools import config
config.parse_config(['-c', '$ROOT/conf/odoo-dev.conf'])
print(config['data_dir'] + '/filestore')" 2>/dev/null | tail -1
    )"
fi
[ -n "$FILESTORE" ] || FILESTORE="$HOME/Library/Application Support/Odoo/filestore"
DEST="${DEST:-$HOME/Backups/odoo-kw}"
KEEP="${KEEP:-14}"
STAMP="$(date +%Y%m%d-%H%M)"
DATABASES=("$@")
[ "${#DATABASES[@]}" -eq 0 ] && \
    DATABASES=(alessa_contracting alessa_aluminium alessa_kitchens)

red()   { printf '\033[31m%s\033[0m\n' "$*"; }
green() { printf '\033[32m%s\033[0m\n' "$*"; }

[ -x "$PG_BIN/pg_dump" ] || { red "pg_dump not at $PG_BIN"; exit 2; }
mkdir -p "$DEST" || exit 2

failed=0
for db in "${DATABASES[@]}"; do
    echo "== $db"

    if ! psql -d postgres -tAc \
            "select 1 from pg_database where datname='$db'" | grep -q 1; then
        red "   no such database"
        failed=1
        continue
    fi

    dump="$DEST/$db-$STAMP.dump"
    store="$DEST/$db-$STAMP-filestore.tar.gz"

    # Written to a .partial and moved only on success. A truncated dump that
    # carries the final name is worse than no dump: it is the one somebody
    # reaches for at the moment they most need it to be whole.
    if "$PG_BIN/pg_dump" -Fc -d "$db" -f "$dump.partial" 2>"$dump.err"; then
        mv "$dump.partial" "$dump"
        echo "   database  $(du -h "$dump" | cut -f1)"
        rm -f "$dump.err"
    else
        red "   pg_dump failed:"
        sed 's/^/      /' "$dump.err" | tail -3
        rm -f "$dump.partial"
        failed=1
        continue
    fi

    if [ -d "$FILESTORE/$db" ]; then
        if tar -czf "$store.partial" -C "$FILESTORE" "$db" 2>/dev/null; then
            mv "$store.partial" "$store"
            echo "   filestore $(du -h "$store" | cut -f1)"
        else
            red "   filestore tar failed"
            rm -f "$store.partial"
            failed=1
        fi
    else
        # Said out loud rather than passed over. A database whose filestore
        # is missing either has no attachments yet or is storing them in the
        # database, and the two are worth telling apart before a restore.
        echo "   filestore absent at $FILESTORE/$db - nothing to archive"
    fi

    # Retention is counted in pairs and applied per database, so a quiet
    # company's history is not aged out by a busy one's.
    for kind in "-*.dump" "-*-filestore.tar.gz"; do
        # shellcheck disable=SC2086
        ls -t $DEST/$db$kind 2>/dev/null | tail -n +$((KEEP + 1)) \
            | while read -r old; do
                  echo "   pruning $(basename "$old")"
                  rm -f "$old"
              done
    done
done

echo
echo "== $DEST"
du -sh "$DEST" 2>/dev/null | sed 's/^/   /'

if [ "$failed" -ne 0 ]; then
    red "BACKUP INCOMPLETE"
    exit 1
fi
green "backed up ${#DATABASES[@]} database(s), keeping $KEEP of each"

# ── Restoring, which is the only part that matters ─────────────────────
#
#   createdb -T template0 alessa_contracting_restored
#   pg_restore -d alessa_contracting_restored --no-owner \
#       ~/Backups/odoo-kw/alessa_contracting-YYYYMMDD-HHMM.dump
#   tar -xzf ~/Backups/odoo-kw/alessa_contracting-YYYYMMDD-HHMM-filestore.tar.gz \
#       -C ~/.local/share/Odoo/filestore
#   mv ~/.local/share/Odoo/filestore/alessa_contracting \
#      ~/.local/share/Odoo/filestore/alessa_contracting_restored
#
# Then neutralise the restored copy before anyone opens it: a database
# restored from production still holds its mail servers, its crons and its
# payment credentials, and it will happily send email as the company.
#
#   UPDATE ir_mail_server SET active = false;
#   UPDATE ir_cron SET active = false;
#
# A backup nobody has restored is a hypothesis. Restore one before UAT.
