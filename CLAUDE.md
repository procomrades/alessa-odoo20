# Pro Comrades Construction — Kuwaiti contracting on Odoo 20 Enterprise

A contracting ERP for Kuwait. The current deployment is a group of three companies: contracting
(`alessa_contracting`), aluminium (`alessa_aluminium`) and kitchens
(`alessa_kitchens`). Odoo **20.0+e**, Python 3.12, PostgreSQL 16.

Read `docs/kuwait-contracting-design.md` for the business analysis and
`docs/full-cycle-design.md` for the end-to-end flow. Both are in Arabic and
both state which phase is approved; work beyond the approved phase waits for
a decision, it is not assumed.

## Layout

| Path | What it is |
|---|---|
| `pc_*/` | 34 own modules. All code here is ours to change. |
| `tk_construction_management/` | Vendor module (Techkhedut, OPL-1), gitignored. **Never edited.** |
| `setup/` | Demo seeders (`setup/demo/`), the translation builder (`setup/i18n/`), `serve_demo.sh` |
| `scripts/` | `run_tests.sh`, `backup.sh`, the launchd plist, and `pre-commit` (symlink it into `.git/hooks/`) |
| `docs/` | Design and runbook documents |

`odoo/addons` (core) is **never edited**. Custom code only. Never run
`odoo upgrade_code` unscoped on this tree — it rewrites core too.

## The 34 modules, by layer

Read downward: nothing on a line may depend on anything below it. A module
whose name joins two others is the join and depends on both.

**Foundation** — Kuwait, and the cost spine everything books against.

| Module | What it carries |
|---|---|
| `pc_kw_base` | 98-account KWD chart, `KUWAIT_BANKS`, report fixes |
| `pc_construction_cost_hierarchy` | `construction.cost.node`, budgets and versions, `cost_node_id` on `account.analytic.line`, the `construction.cost.node.mixin` for document lines, and `_cost_element()` — the one classification the whole breakdown reads |
| `pc_construction_delivery_cycle` | `construction.cycle` and its stages — the spine a job advances along |

**Commercial** — what was sold, what is owed.

| Module | What it carries |
|---|---|
| `pc_construction_tender` | tenders, bid opening ladder, submission checklist |
| `pc_construction_estimating` | `construction.estimate`, drivers, items, nine cost elements |
| `pc_kw_villa_templates` | two villa quotation templates |
| `pc_construction_billing` | `construction.contract`, BoQ, payment certificates, retention, advances, revenue recognition |
| `pc_construction_subcontract` | subcontracts, their BoQ and certificates, advances, retention |
| `pc_construction_purchase_selection` | quotation comparison and the choice between them |

**Site and cost** — what it actually took.

| Module | What it carries |
|---|---|
| `pc_construction_labour` | crew sheets → timesheets → cost node; site rate and trade |
| `pc_construction_equipment` | fleet register, daily plant sheets, owned vs hired actuals |
| `pc_construction_requisition` | requisitions and their approval |
| `pc_construction_owner_materials` | free-issued client material, off our books |
| `pc_construction_petty_cash` | per-site custody: float, top-up, vouchers, settlement |
| `pc_construction_overhead` | periodic overhead onto jobs |
| `pc_construction_inspection` | inspection holding the quantity it covers |
| `pc_construction_drawings` | drawings, revisions, transmittals, the consultant's answer |
| `pc_construction_field_service` | site visits as FSM tasks |

**Governance and money held**

| Module | What it carries |
|---|---|
| `pc_construction_lifecycle` | variations, handover, snags, financial closure |
| `pc_construction_bonds` | letters of guarantee, cash margins, CAR insurance |
| `pc_kw_payroll` | Labour Law 6/2010: indemnity, WPS files, Article 64 overtime |
| `pc_kw_moci_audit_pack` | the ministry audit bundle |

**Joins** — each knows two concerns and is named for the join. Three are
`auto_install`: wherever both halves are present, the rule applies, because
a rule that has to be remembered gets forgotten.

| Module | Joins | Auto |
|---|---|---|
| `pc_construction_estimate_boq_link` | estimate → contract BoQ | |
| `pc_construction_estimate_subcontract_link` | estimate → subcontract | |
| `pc_construction_boq_cost_link` | BoQ → cost node | |
| `pc_construction_delivery_cycle_billing` | cycle stage → certificate | |
| `pc_construction_drawing_cycle` | released drawings gate a stage | |
| `pc_construction_labour_overtime_link` | crew sheet overtime → Article 64 rates | ✓ |
| `pc_construction_bonds_closure` | outstanding guarantee blocks closure | ✓ |
| `pc_construction_tender_bonds_link` | tender bond gates submission, follows award | ✓ |
| `pc_kw_cost_elements` | the Kuwaiti chart's nine direct-cost accounts → cost elements | ✓ |

**Presentation** — the vendor app's screens, governed. All three depend on
`tk_construction_management`, so they install only where it does.

`pc_construction_menus`, `pc_construction_desk`,
`pc_construction_bridge`

### Which database has what

`alessa_contracting` carries 33 of the 34 (`pc_construction_field_service` is not
installed there — run its tests against a sibling). `alessa_aluminium` and
`alessa_kitchens` carry 29 each: the shared Kuwait, payroll, bonds and
costing spine, the universal site modules, plus `pc_construction_field_service`,
which they have and contracting does not. That is why the siblings run
**more** tests than contracting, not fewer.

Deliberately **not** on the siblings, and why:

| Absent | Because |
|---|---|
| `pc_construction_menus`, `_desk`, `_bridge` | all three depend on `tk_construction_management`, which is uninstalled there; installing them pulls the whole vendor app in |
| `pc_kw_villa_templates` | villa quotation templates — a contracting product, not a fabrication one |
| `pc_construction_owner_materials` | free-issued client material is a main-contract arrangement |

## Module naming and layering

**No client name anywhere but the database name.** This suite is a product
to be sold to the next contractor, not a one-off. The client's name belongs
in `alessa_contracting`, `alessa_aluminium` and `alessa_kitchens` — the
three databases — and nowhere else: not in module directories, XML ids,
model or field names, groups, menus or display strings. A module named for
the customer cannot be installed for a second customer without a rename
that touches every XML id pointing at it and the installed state of every
database holding it.

The models already obey this. Every one is `construction.*` or `hr.kw.*`,
and no field carries the name — a country is a market and is fine and
useful (`hr.kw.wps.export`, the Kuwaiti chart); a customer is not.

**Done, 2026-12-12.** All 34 modules were renamed off the client prefix:
`pc_construction_*` for the construction domain and `pc_kw_*` for the
Kuwait localisation. The migration — directories, ~19,000 identifier
references, and `ir_module_module.name`, `ir_module_module_dependency.name`
and `ir_model_data.module` in each of the three databases — is recorded in
`docs/rename-plan.md`, which keeps the old names in its map on purpose.

One concern per module, named `pc_<domain>_<concern>`: `pc_` is the vendor
namespace, so a module of ours cannot collide with another author's of the
same name. A module that joins two others is named for the join and depends
on both — `pc_construction_estimate_boq_link`,
`pc_construction_boq_cost_link`, `pc_construction_drawing_cycle`.

Keep the dependency direction honest. A module must not learn about a concern
that lives above it: `pc_construction_drawings` knows a revision and the
consultant's answer, and publishes `_reset_blockers()`;
`pc_construction_drawing_cycle`, which alone knows that site work was closed on that
approval, adds its rule through the hook. Same shape for
`_lost_blockers()` between `pc_construction_estimating` and `pc_construction_estimate_boq_link`.

Bump the manifest version on **every** module edit, i18n included.

## Odoo 20 conventions

These are version facts, verified here, not style preferences:

- **Security**: `security/ir.access.csv`. `ir.rule` no longer exists — ACL and
  record rules are one model, `ir.access`, with a `domain` column. Header:
  `id,name,model_id,group_id/id,operation,domain`; operations `r` / `cru` / `crud`.
- **Constraints**: `_name = models.Constraint(sql, message)` as a class
  attribute. `_sql_constraints` is **ignored** — it logs a warning and the
  constraint is never created, so the rule silently is not there.
- **Views**: zero `attrs=`, zero `states=`, zero `<tree>`. Modifiers are plain
  Python expressions: `invisible="not can_choose"`, `readonly="certified_qty > 0"`.
  `attrs`/`states` are hard errors in v20.
- **View inheritance may not use `string` as a selector.** `<xpath
  expr="//group[@string='…']">` is refused at load with "View inheritance may
  not use attribute 'string' as a selector". Put a `name=` on every group a
  bridge module will reach into, and target that.
- **A filter's domain may only name a searchable field.** A non-stored
  compute with no `search=` fails view validation at install, so a filter on
  one goes through the records behind it instead — `checklist_ids.is_ready`
  rather than `documents_ready`.
- **A non-stored compute must not share its method with stored ones.** Odoo
  warns "inconsistent 'store' for computed fields, accessing X may recompute
  and update Y", and it is right: reading the non-stored field rewrites the
  stored ones. Split them into two methods.
- **A `<group>` inside a `<search>` view takes neither `expand` nor
  `string`.** Both are RelaxNG errors in v20 — `Invalid attribute expand for
  element group` — and the module will not install. Write a bare `<group>`
  around the `group_by` filters, as core does.
- `name_get` is gone (use `_compute_display_name`); `_check_recursion` is now
  `_has_cycle` with inverted meaning; `datas` → `raw`.
- **The working timezone moved from the calendar to the resource.**
  `resource.calendar.tz` no longer exists and reading it raises rather than
  returning UTC, so code ported from an older version silently loses the
  zone. It reaches an employee through `resource.mixin`, so `employee.tz`
  is the field. A date read in the wrong zone lands on the wrong day, which
  for overtime means the wrong Labour Law rate.
- `resource.calendar.attendance` has no `name`, and `day_period` is a stored
  compute — writing either raises `Invalid field`. `dayofweek` is still
  writable. An employee's `resource_calendar_id` is **required**, so the
  unconfigured case is not a missing calendar but one with no attendances.
- A Selection field's `.selection` is a **tuple**, not a list; use
  `field.get_values(env)`.
- `widget="percentage"` multiplies its value by 100 — do not use it on a field
  already stored as a percentage.
- An embedded x2many list silently caps at 40 rows: set `limit="200"`.
- A newly added `optional="show"` column starts **hidden** for anyone who has
  used that list before. If a column must be seen, do not make it optional.
- XML writes to `noupdate` records are skipped **silently**. Group grants to
  `base.user_admin` or to a group declared in a `noupdate` block must be done
  in `post_init_hook` plus a `migrations/<version>/post-*.py`.
- Tests run as superuser, so a gate guarded by `if self.env.su: return` is
  skipped unless the test uses `with_user()`.
- **Never set `project_id` on an `account.analytic.line` that is not a
  timesheet.** `hr_timesheet` treats any analytic line carrying a project as
  a timesheet and its `create` refuses one without an employee — "Timesheets
  must be created with an active employee". Carry the project analytically
  instead: write its own analytic account into its plan's column, beside the
  node's in the Buildings column, which is what the project's cost reports
  read anyway. `account.analytic.line._node_column()` gives the Buildings
  column; a plan's own is `account.plan_id.root_id._column_name()`. Never
  write one plan's account over another's column.
- **Never set `employee_id` on an equipment analytic line.** The cost node
  reads its labour actual by whether an employee is on the line, so an
  operator written there makes one hour of plant count as labour *and* as
  equipment and the node's breakdown sums above its own total. The operator
  belongs on the deployment line, where he is information rather than cost;
  his hours are charged by the crew sheet.
- **A stored compute must assign every record it is given.** A method that
  `continue`s past a record — the obvious way to freeze a figure — leaves the
  field unassigned, and Odoo writes `0.0`. It looks right until something
  retriggers the recompute, and then the frozen figure is zero rather than
  what it was. Freeze by reading the value off the document that holds it
  (the posted line, the generated timesheet), not by skipping the write.
- **An inherited view cannot carry `group_ids` on the record.** Put
  `groups="..."` on the fields inside the inheritance instead; the record-level
  field raises `ValidationError` at load and the module will not install.
- **Rules in `ir.access.csv` combine permissively.** Two rows for the same
  model, group and operation are OR'd, so an unrestricted row beside a
  domain-restricted one leaves no restriction at all. A row that reads like a
  guard but sits next to an open one is worse than no row: delete it, or make
  the open row carry the domain.

## Money: KWD, three decimals

The currency is the Kuwaiti dinar, rounding `0.001`, **three decimal places**.
Never compare money with `==`; use `float_compare`/`float_is_zero` with
`precision_rounding=currency.rounding` or `precision_digits=3`.

Quantities use `digits='Product Unit'`, not the currency precision.

`pc_kw_base` carries the chart of accounts: 98 accounts, five levels,
six-digit hierarchical numbering, KWD, tax-free with tax accounts ready, and
the nine cost elements that estimating prices against.

**A posted document is never re-valued.** Every amount on a posted or
cancelled document is frozen by its compute (`if state in ('posted',
'cancel'): continue`), and the terms it was measured on — rate, contract
quantity — are frozen beside the amounts rather than read live off the
schedule. A schedule item with certified work against it locks its own
quantity and rate, at the model and not only in the view.

## Hooking a new cost module into `construction.cost.node`

Do not invent a second way to carry building cost. Inherit the mixin on the
line that carries the cost:

```python
class MyCostLine(models.Model):
    _inherit = ['my.cost.line', 'construction.cost.node.mixin']
```

That adds `cost_node_id` and merges the node's analytic account into the
line's existing `analytic_distribution` — the project stays where it is and
the building is added alongside it, which is what Odoo's multi-plan analytic
is for. Switching node replaces the previous node from the same plan rather
than accumulating. `purchase.order.line` and `account.move.line` already use
it; follow those.

Budgets hang off `construction.cost.node.budget` per account, versioned by
`construction.budget.version` (one effective version per project, enforced by
an exclusion constraint).

## Rules live on the model

The recurring defect in this codebase has been a rule that exists only on the
screen. A hidden button, a `readonly` column and a crude `invisible` are
courtesies an import, a server action or another module writes straight past.

So: the screen and the refusal read **one** helper. Write
`_<thing>_blockers()` returning plain sentences, raise from it in the action,
and render the same list in a banner above the sheet so the person reads the
reason before pressing, not after. `_selection_blockers`,
`_close_blockers`, `_draft_blockers`, `_reset_blockers`,
`_fsm_cancel_blockers`, `_lost_blockers` are the existing examples.

A guard that reads through to another model (a journal entry, a contract)
searches with `sudo()`: whether a period was already charged is a fact about
the company, not about who is looking, and a guard that answers "no clash"
because the reader lacks access is worse than no guard.

## Running tests

```
scripts/run_tests.sh                      # every installed pc_* module
scripts/run_tests.sh pc_construction_tender pc_construction_bonds
STOP_SERVERS=1 scripts/run_tests.sh       # stop the demo servers first
DB=alessa_aluminium scripts/run_tests.sh  # a sibling
```

It looks before it runs and refuses rather than failing eight minutes later:
it lists the sessions on the database, names any that are
`idle in transaction`, and names the pid holding each of 8210–8212. It binds
8299 rather than the conf's port, reads the test **count** as well as the
exit code — a run that starts no tests exits zero — and defaults to the
modules actually installed on that database. The full run is **644 on
`alessa_contracting` and 655 on each sibling — 1,954 in all**.

The long form, when you want one module and nothing cascading:

```
cd /Users/loaielbon/Odoo/V20
./odoo-20-env/bin/python odoo/odoo-bin \
    -c conf/odoo-dev.conf -d alessa_contracting \
    -u <module>[,<module>...] \
    --test-enable --stop-after-init --no-http --http-port=8299 \
    > /tmp/test.log 2>&1
grep -E "odoo.tests.result|FAIL: |Error: odoo\.addons" /tmp/test.log | tail
```

Do not grep the log for a bare `ERROR`: every test that asserts a constraint
logs the `IntegrityError` on its way past, and that reads exactly like a
failure.

**Stop the demo servers first.** A running server holds locks and the
upgrade dies with `canceling statement due to lock timeout`. A session
`idle in transaction` is a crashed or hung Odoo — often an earlier test run
of your own — and it does the same thing; `run_tests.sh` names both. Kill by
pid from `lsof`, not by command line: `pkill` misses a server that took its
port from the conf rather than from an argument.

`pc_construction_field_service` is **not installed** on `alessa_contracting` — run its
tests against a sibling. Eight further modules are absent from both siblings
(see the table above), so a module's tests may report `0 of 0 tests` on the
wrong database: always read the test count, not just the exit code.

## Backups, and the restore nobody does

```
scripts/backup.sh                       # all three, to ~/Backups/odoo-kw
DEST=/Volumes/Backups/odoo-kw scripts/backup.sh
```

Daily at 02:15 through launchd — `scripts/com.procomrades.odoo-backup.plist`, copied
into `~/Library/LaunchAgents/`. launchd rather than cron because a laptop is
asleep at 02:15 most nights and cron simply misses the run.

Each run writes a **pair**: a `pg_dump -Fc` and a tar of that database's
filestore. The pair is the backup. The signed contracts, tender documents,
drawing revisions and every generated PDF are files on disk — the database
holds only their checksums — so a dump restored without its filestore gives
a system where every attachment is a broken link, and the restore looks
like it worked.

The filestore path is **asked of Odoo**, not guessed: `config['data_dir']`
is `~/Library/Application Support/Odoo` on macOS and `~/.local/share/Odoo`
on Linux. The first version of the script guessed the Linux path and
reported "filestore absent" on every run while backing up the databases
alone.

Verified once, properly: a `alessa_kitchens` dump restored into a scratch
database with `pg_restore` (0 errors), its filestore unpacked beside it, and
all **264** attachment rows checked against the files on disk — none
missing. The restore procedure and the two `UPDATE` statements that
neutralise a restored copy's mail servers and crons are at the foot of
`scripts/backup.sh`.

## Running it for real

`conf/odoo-dev.conf` is the **development** conf: `workers = 0`, because
`scripts/run_tests.sh` needs a single process and `setup/serve_demo.sh`
runs three servers at once. Production tuning lives in
`conf/odoo-prod.conf` — `workers = 6` for this machine's 12 cores
and 18 GB (the usual `(cores * 2) + 1` is a CPU rule applied to a
memory-bound process; 25 workers at 2 GB hard is 50 GB), `proxy_mode`,
`list_db = False`, and `limit_time_cpu = 1800` so a 400-line BoQ
certificate or the MoCI workbook is not killed mid-render.

Both confs bind **127.0.0.1**. They bound `0.0.0.0`, which offered the
database manager and the master-password prompt to anything that could
route to this machine; loopback answers 200 and the LAN address is now
refused. The master password in `odoo-dev.conf` is a **pbkdf2-sha512
hash**, not the password — Odoo verifies either with the same crypt
context, so what you type is unchanged. `conf/` is outside the git
repository and must stay that way.

`conf/odoo.conf` (core addons, port 8200) still binds `0.0.0.0` with a
plaintext master password. It is not this project's and was left alone.

## The pre-commit hook

```
ln -sf ../../scripts/pre-commit .git/hooks/pre-commit
```

A symlink, so the hook is the file under version control. It reads the
**staged** content only and refuses a commit carrying `_sql_constraints`,
`attrs=`, `states=`, `<tree`, an xpath selecting on `@string`, or a
`<group expand=|string=>` inside a `<search>` — the six that either fail at
install or, worse, are silently ignored. It warns, and does not refuse, when
the Arabic coverage has slipped: untranslated strings are visible work, and
the catalogues can only be rebuilt after re-exporting the `.pot` from a
running database, which a hook cannot do. `git commit --no-verify` skips it.

## Arabic

The system runs in `ar_001` (RTL). Source strings are written in whichever
language reads better in context; the catalogues are generated, never
hand-edited:

```
python3 setup/i18n/build_ar.py            # write every ar_001.po
python3 setup/i18n/build_ar.py --missing  # list what has no Arabic yet
```

Edit `setup/i18n/ar_terms.py` (term → Arabic) and
`setup/i18n/ar_descriptions.py` (module long descriptions, keyed by module
name so they survive an English rewrite). A term used in six modules is
translated once and reads the same in all six.

The builder only walks modules that already have a `.pot`. For a new module,
export the template first:

```
./odoo-20-env/bin/python odoo/odoo-bin i18n export \
    -c conf/odoo-dev.conf -d alessa_contracting <module>
```

Current coverage: 3,776 of 3,791 strings across all 34 modules.

The denominator grew when the rename re-exported every `.pot` at once: the
old templates were stale, module by module, and the fresh export surfaced
**49 English source strings that had never been exported at all** — almost
all of them the `_close_blockers` / `_withdraw_blockers` / `_reset_blockers`
refusal messages. Those are the sentences the whole blocker pattern exists
to put in front of a person before they press, and on an `ar_001` system
they were being read in English. All 49 translated.

Four remain, all deliberate: `New` and the `KW...` IBAN placeholder hint,
plus `manager_uid` and `procurement_uid` — export artifacts, where Odoo's
Python scanner picks up a tuple key sitting beside a `_()` call. No code
path shows either to anyone, so translating them would be writing Arabic
nobody reads.

The lesson is in the method, not the strings: **export every module's
`.pot` together, not just the one you touched.** A per-module export leaves
every other template frozen at whatever date it was last written, and the
coverage line then reports on a snapshot rather than on the code. A msgid
containing a real newline is printed escaped by `--missing`, so keying a
term off that output gives a literal backslash-n that never matches.


### The two things the catalogues cannot reach

`setup/i18n/build_ar.py` covers our 34 modules. Two layers sit outside it,
and both are written onto the **records** rather than shipped in a module,
because a translation for somebody else's records is not ours to package:

```
odoo shell -c conf/odoo-dev.conf -d <db> < setup/i18n/translate_core_menus.py
odoo shell -c conf/odoo-dev.conf -d <db> < setup/i18n/translate_vendor_module.py
```

- **Core Odoo menus** whose own `ar_001` lacks the label. Re-run after
  installing an app: `pc_kw_payroll` brought in 17 English `hr_payroll` and
  `hr_holidays` menus that way.
- **`tk_construction_management`**, which ships no Arabic at all. Two
  passes, because the module has two kinds of string:

  ```
  odoo shell ... < setup/i18n/translate_vendor_module.py   # records
  python3 setup/i18n/vendor_code_ar.py                     # the .po on disk
  ```

  The first writes **2,140** field labels, selection values, view terms,
  action titles and model descriptions onto the records. The second
  generates the module's `i18n/ar_001.po` — the only way to reach Python
  `_()` and the OWL dashboard, which Odoo reads **from disk**, not from
  the database. Re-run both after a vendor upgrade: it reloads the
  module's data and replaces its directory.

  **Write a translation with `update_field_translations`, never by
  assigning the field in a language context.** `record.with_context(
  lang='ar_001').arch_db = x` looks like it sets one language; for a field
  whose `translate` is a *callable* (`arch_db` uses `xml_translate`) it
  resyncs the source too, and the English is destroyed in the same
  statement that writes the Arabic. The API takes
  `{lang: {source_term: translation}}` for a callable and `{lang: value}`
  for a plain one. **Read the other language back after writing**: this
  bug passed every check that only looked at the Arabic.

  **A code catalogue needs its marker comment.** `CodeTranslations`
  filters on `odoo-python` / `odoo-javascript` appearing in an entry's
  comments, so a hand-written `.po` carrying only `#. module:` is found,
  parsed, and silently yields nothing. `vendor_code_ar.py` builds every
  entry from the module's own `.pot` so the markers carry through.

Both prefer Odoo's own `ar_001` and then `ar_terms.py` over anything they
carry themselves, so a term reads the same word everywhere it appears.

**Measure Arabic by script, not by field presence.** Ours are named in
Arabic in source, so `en_US` holds Arabic and `ar_001` is legitimately
null; counting nulls reported 76 English menus and blamed 15 on us when
none were. The question is whether the *displayed* text contains Latin
letters:

```sql
select count(*) from ir_ui_menu
 where coalesce(name->>'ar_001', name->>'en_US') ~ '[A-Za-z]';
```

Seven menus stay Latin for good: `عملاء OAuth`, `جلسات RTC`, `خوادم ICE`,
`GIF المفضلة`, `قائمة مبيعات EC`, `الوكيل المدرك للهوية (IAP)`, `الفاعلية
الشاملة للمُعدات (OEE)`. An Arabic sentence keeping an English acronym is
how an acronym is written.

**Scope a vendor translation by field ownership, never by model.** The
vendor inherits `res.users`, `hr.employee`, `project.project` and
`res.config.settings`, so scoping by model drags in every field any other
module put there — 400-odd IANA timezone names among them, and translating
`Africa/Abidjan` would break timezone selection. `ir_model_data` says which
module owns a field.

**No ruling-family names in demo data.** Al-Sabah is restricted; use
given-name surnames.
