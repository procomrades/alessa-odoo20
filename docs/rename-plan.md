# Renaming 34 modules off the client's name

**Decision (2026-12-12):** the client's name belongs in the three database
names and nowhere else. Modules move from `alessa_*` to **`pc_construction_*`**
for the construction domain and **`pc_kw_*`** for the Kuwait localisation.
Executed **before UAT**, while the three databases hold only demo and
staging data and no live accounting entry.

**Read this whole file before running anything.** It is written to be
executed from a cold start, by a session that has not seen the build.

---

## Why a migration and not a find-and-replace

Three things hold a module's name, and only the first is in the repository:

| Where | Count | Fixed by |
|---|---|---|
| Directory names, XML ids, imports, manifest titles | 34 dirs, ~194 id refs, ~94 `ref`/`has_group`, ~34 titles | text replacement in the tree |
| `ir_module_module.name` | 34 per database | SQL |
| `ir_module_module_dependency.name` | 39 per database | SQL |
| `ir_model_data.module` | ~3,700 per database | SQL |
| `ir_model_data.name` for `base.module_<name>` | 34 per database | SQL |

Rename the directories without the SQL and Odoo sees 34 modules it has
never heard of plus 34 installed modules whose code has vanished. It will
offer to uninstall the old ones — which would drop every table they own.
**The SQL is not optional and the order matters.**

`ir_asset` holds no `alessa` paths (checked: 0 rows in all three), so there
is nothing to do there.

---

## The name map

Grouped by what each module is for. The Kuwait modules take `pc_kw_` rather
than `pc_construction_kw_` because a chart of accounts and a payroll are
not construction concerns — a country is a market, and these are sellable
to any Kuwaiti company.

### Kuwait localisation — `pc_kw_*`

| From | To |
|---|---|
| `alessa_kw_base` | `pc_kw_base` |
| `alessa_kw_payroll` | `pc_kw_payroll` |
| `alessa_kw_cost_elements` | `pc_kw_cost_elements` |
| `alessa_kw_villa_templates` | `pc_kw_villa_templates` |
| `alessa_moci_audit_pack` | `pc_kw_moci_audit_pack` |

### Construction — `pc_construction_*`

| From | To |
|---|---|
| `alessa_cost_hierarchy` | `pc_construction_cost_hierarchy` |
| `alessa_delivery_cycle` | `pc_construction_delivery_cycle` |
| `alessa_estimating` | `pc_construction_estimating` |
| `alessa_tender_management` | `pc_construction_tender` |
| `alessa_contracting_billing` | `pc_construction_billing` |
| `alessa_subcontractor_ipc` | `pc_construction_subcontract` |
| `alessa_project_lifecycle` | `pc_construction_lifecycle` |
| `alessa_project_bonds` | `pc_construction_bonds` |
| `alessa_labour_costing` | `pc_construction_labour` |
| `alessa_equipment_costing` | `pc_construction_equipment` |
| `alessa_material_requisition` | `pc_construction_requisition` |
| `alessa_owner_materials` | `pc_construction_owner_materials` |
| `alessa_site_petty_cash` | `pc_construction_petty_cash` |
| `alessa_overhead_allocation` | `pc_construction_overhead` |
| `alessa_work_inspection` | `pc_construction_inspection` |
| `alessa_drawing_register` | `pc_construction_drawings` |
| `alessa_field_service` | `pc_construction_field_service` |
| `alessa_purchase_selection` | `pc_construction_purchase_selection` |

### Joins — named for the join, as now

| From | To |
|---|---|
| `alessa_boq_cost_link` | `pc_construction_boq_cost_link` |
| `alessa_estimate_boq_link` | `pc_construction_estimate_boq_link` |
| `alessa_estimate_subcontract_link` | `pc_construction_estimate_subcontract_link` |
| `alessa_delivery_cycle_billing` | `pc_construction_delivery_cycle_billing` |
| `alessa_drawing_cycle` | `pc_construction_drawing_cycle` |
| `alessa_labour_overtime_link` | `pc_construction_labour_overtime_link` |
| `alessa_project_bonds_closure` | `pc_construction_bonds_closure` |
| `alessa_tender_bonds_link` | `pc_construction_tender_bonds_link` |

### Vendor-app presentation — `pc_construction_*`

| From | To |
|---|---|
| `alessa_construction_menus` | `pc_construction_menus` |
| `alessa_construction_desk` | `pc_construction_desk` |
| `alessa_construction_bridge` | `pc_construction_bridge` |

> `alessa_construction_*` → `pc_construction_*` loses no information: the
> middle word was never the client, it was the vendor app these three dress.

**Not renamed:** `tk_construction_management` is the Techkhedut vendor
module, gitignored and never edited. `setup/` and `docs/` are directories,
not modules. The three **databases** keep their names — that is the one
place the client belongs.

---

## Order of execution

### 0. Before anything

```
cd /Users/loaielbon/Odoo/V20/V20-addons/pc-construction
git status --porcelain          # must be empty
scripts/backup.sh               # a fresh pair per database, ~65 minutes
```

The backup is the rollback. Note the timestamp; if step 3 goes wrong the
recovery is `pg_restore` of these three dumps, not an attempt to repair
half-renamed `ir_model_data`.

Stop the demo servers — `scripts/run_tests.sh` will refuse while they run
and will stop them with `STOP_SERVERS=1`.

### 1. A branch

```
git switch -c rename/drop-client-prefix
```

`master` stays at `d12a63f` so the published baseline is reachable while
this is in flight.

### 2. The tree

Longest names first, always. `alessa_kw_base` is a prefix of nothing, but
`alessa_project_bonds` **is** a prefix of `alessa_project_bonds_closure`:
replace the short one first and `alessa_project_bonds_closure` becomes
`pc_construction_bonds_closure` by accident — right answer by luck here,
wrong the moment a pair does not line up. Sort the map by descending length
of the old name and the class of bug cannot occur.

Replace in **file contents** across `alessa_*/`, `setup/`, `docs/`,
`deploy/`, `scripts/` and `CLAUDE.md` — every `.py`, `.xml`, `.csv`, `.po`,
`.pot`, `.md`, `.sh` — then `git mv` the directories.

Three things the replacement must also catch, which a careless pass misses:

- **`.pot` and `.po` headers and `#. module:` comments** carry the module
  name. Easiest handled by deleting every `i18n/*.po*` and regenerating
  after install (step 5), which also proves the builder still works.
- **Python import paths**: `from odoo.addons.alessa_x.models.y import z`,
  13 of them.
- **Manifest titles**: `'Alessa - Equipment Costing'` → drop the client
  word entirely, e.g. `'Construction - Equipment Costing'`. These are
  user-visible and translated, so `setup/i18n/ar_terms.py` has matching
  keys that must move with them.

### 3. The databases — one at a time, in a transaction

For each of `alessa_contracting`, `alessa_aluminium`, `alessa_kitchens`,
with the servers **stopped**:

```sql
BEGIN;
-- one pair per module, longest old name first
UPDATE ir_module_module            SET name   = 'pc_kw_base' WHERE name   = 'alessa_kw_base';
UPDATE ir_module_module_dependency SET name   = 'pc_kw_base' WHERE name   = 'alessa_kw_base';
UPDATE ir_model_data               SET module = 'pc_kw_base' WHERE module = 'alessa_kw_base';
UPDATE ir_model_data               SET name   = 'module_pc_kw_base'
                                   WHERE module = 'base' AND name = 'module_alessa_kw_base';
-- …34 times…

-- nothing may be left behind
SELECT 'module',  count(*) FROM ir_module_module            WHERE name   LIKE 'alessa%'
UNION ALL SELECT 'depend', count(*) FROM ir_module_module_dependency WHERE name   LIKE 'alessa%'
UNION ALL SELECT 'data',   count(*) FROM ir_model_data      WHERE module LIKE 'alessa%'
UNION ALL SELECT 'xmlid',  count(*) FROM ir_model_data      WHERE name   LIKE '%alessa%';
-- all four must read 0 before COMMIT
COMMIT;
```

Generate this from the map rather than typing it: 34 modules × 4 statements
is where a hand-written script transposes two names and nobody notices for
a week.

### 4. The registry comes back up

```
./odoo-20-env/bin/python odoo/odoo-bin -c conf/odoo-dev.conf \
    -d alessa_contracting -u all --stop-after-init --no-http --http-port=8299
```

`-u all`, not a module list: every module's dependencies have new names and
the graph has to be rebuilt whole.

**Expect this to fail the first time.** Read the error, fix the tree, and
re-run — the SQL is already committed, so a failure here is a code problem,
not a database one.

Then confirm nothing is orphaned:

```sql
SELECT name, state FROM ir_module_module
 WHERE state NOT IN ('installed','uninstalled','uninstallable')
    OR (name LIKE 'pc_%' AND state = 'to install');
```

### 5. Arabic

```
./odoo-20-env/bin/python odoo/odoo-bin i18n export -c conf/odoo-dev.conf \
    -d alessa_contracting <every renamed module>
python3 setup/i18n/build_ar.py
python3 setup/i18n/build_ar.py --missing      # expect the usual 2
```

Then reload with `-u all --load-language=ar_001 --i18n-overwrite`.

### 6. The gate

```
scripts/run_tests.sh                       # 644 expected
DB=alessa_aluminium scripts/run_tests.sh   # 655
DB=alessa_kitchens  scripts/run_tests.sh   # 655
```

**1,954 tests, zero failures, or the rename is not done.** A lower count
means a module did not load and reported `0 of 0`; the runner prints the
count for exactly this.

### 7. The paper

- `CLAUDE.md` — the module tables, the naming rule (drop "do not add a new
  module under the old prefix"; it is no longer the old prefix), coverage.
- `docs/uat-sign-off.md` — module names in the section headers.
- `docs/rename-plan.md` — this file, marked done with the date.
- `deploy/README.md`, `deploy/nginx-odoo.conf` — check for module names.
- `setup/serve_demo.sh`, `scripts/*.sh` — the `alessa_*` glob in
  `run_tests.sh` and `backup.sh` becomes `pc_*`. **`run_tests.sh` silently
  tests nothing if this is missed**, and prints PASSED for 0 modules — the
  count guard catches it, but fix the glob.

### 8. Merge, tag, push

```
git switch master && git merge --no-ff rename/drop-client-prefix
git tag -f -a v20.0.1.0-kw-baseline -m "…"      # re-verified at the new commit
git push origin master && git push --force origin v20.0.1.0-kw-baseline
```

---

## What stays behind on purpose

- **The three database names.** `alessa_contracting`, `alessa_aluminium`,
  `alessa_kitchens` — the one correct home for the client's name. Every
  conf's `dbfilter`, `scripts/backup.sh` and the UAT sheet's three URLs
  refer to them and do not change.
- **`conf/*.conf` filenames.** Outside the repository, and they are this
  deployment's files, not the product's. Rename them if you like; nothing
  depends on the name but `serve_demo.sh` and `scripts/*`.
- **Demo data under `setup/demo/`.** Company names, project names and
  partner names in seed data are *data about this client*, which is what
  demo data is for. The modules must not carry the name; the demo may.

## The risk, stated plainly

The dangerous step is 3, and the dangerous failure is a **partial** one: a
module renamed in `ir_module_module` but not in `ir_model_data` loses every
XML id it owns, and the next upgrade deletes the records behind them. The
transaction per database and the four zero-checks before `COMMIT` are what
prevent it. Do not run step 3 outside a transaction, and do not commit on a
non-zero count.

Second risk: doing this with a server running. Odoo caches the registry in
memory; a running process will write stale module names back. Servers
stopped for the whole of steps 3 and 4.
