# deploy/ — templates. Nothing here is running.

Three files, none of them live:

| File | What it is |
|---|---|
| `nginx-alessa.conf` | reverse proxy template, `CHANGE_ME` for the hostname and certificate paths |
| `com.alessa.odoo-prod.plist` | launchd job for the production Odoo process, **not** copied into `~/Library/LaunchAgents/` |
| `../scripts/serve_prod.sh` | what the plist runs: pre-flight checks, then `exec odoo-bin` |

The production conf itself is `conf/odoo-alessa-prod.conf`, outside this
repository with the rest of the confs, because they carry credentials.

## Ports

**8310** HTTP and **8312** bus, not 8210 and 8282. 8210–8212 are the three
development servers `setup/serve_demo.sh` runs; proxying production at 8210
would put a browser in front of the demo database, and `serve_prod.sh`
refuses to start while anything holds those three.

## The order it has to happen in

1. **UAT signs off.** `docs/uat-sign-off.md`. Nothing below matters if the
   software is wrong.
2. **The bank signs off the WPS format.** `docs/wps-specimens/`. This one
   gates live payroll specifically, not the rollout.
3. **Copy the master password hash** out of `conf/odoo-alessa.conf` into
   `conf/odoo-alessa-prod.conf`, replacing `COPY_THE_HASH_FROM_…`. It is
   the same credential; `serve_prod.sh` refuses to start on the placeholder.
4. **Decide the hostname and get a certificate.** Fill every `CHANGE_ME` in
   `nginx-alessa.conf`.
5. **`scripts/serve_prod.sh --check`** — runs every pre-flight check and
   starts nothing. Expect it to refuse until 3 is done and the demo servers
   are stopped.
6. **Start Odoo in the foreground once** and watch it come up:
   `scripts/serve_prod.sh`. Then `curl -I http://127.0.0.1:8310/web/login`.
7. **Install nginx, `nginx -t`, reload.** The config has never been tested
   with `nginx -t` — nginx is not installed on this machine — so expect to
   fix something the first time.
8. **Set `report.url`** to `http://127.0.0.1:8310` in Settings ▸ Technical ▸
   System Parameters, per database. Not `localhost`: it resolves to `::1`
   here, Odoo binds IPv4, and PDF rendering then hangs until it times out
   with nothing in the log to say why.
9. **Only then** the plist, and only with `RunAtLoad` still false:
   `launchctl load`, then `launchctl start com.alessa.odoo-prod`.
10. **Turn HSTS on** in the nginx config after a clean week, not before.
    Once a browser has seen it, a wrong certificate locks everybody out
    with no way to click past it.

## Three companies, three processes

`conf/odoo-alessa-prod.conf` carries `dbfilter = ^alessa_contracting$` and
serves one database. With `list_db` off and no filter a process answers
with whichever database it finds first, which is not something to leave to
chance across three companies' accounts. Aluminium and kitchens each get a
copy of the conf with four lines changed and a server block of their own —
the numbers are at the foot of `nginx-alessa.conf`.

## What has and has not been checked

Checked here: `bash -n` on the script, `plutil -lint` on the plist, braces
and directive terminators in the nginx config, and `serve_prod.sh --check`
refusing correctly on the placeholder password and on the running demo
servers.

Not checked, because it cannot be on this machine: `nginx -t`, TLS
handshake, websocket upgrade through the proxy, and Odoo under `workers = 6`.
The first production start is the first time any of that runs.
