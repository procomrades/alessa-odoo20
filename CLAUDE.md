# Alessa — Kuwaiti contracting on Odoo 20 Enterprise

A contracting ERP for a Kuwaiti group of three companies: contracting
(`alessa_contracting`), aluminium (`alessa_aluminium`) and kitchens
(`alessa_kitchens`). Odoo **20.0+e**, Python 3.12, PostgreSQL 16.

Read `docs/kuwait-contracting-design.md` for the business analysis and
`docs/full-cycle-design.md` for the end-to-end flow. Both are in Arabic and
both state which phase is approved; work beyond the approved phase waits for
a decision, it is not assumed.

## Layout

| Path | What it is |
|---|---|
| `alessa_*/` | 25 own modules. All code here is ours to change. |
| `tk_construction_management/` | Vendor module (Techkhedut, OPL-1), gitignored. **Never edited.** |
| `setup/` | Demo seeders (`setup/demo/`), the translation builder (`setup/i18n/`), `serve_demo.sh` |
| `docs/` | Design and runbook documents |

`odoo/addons` (core) is **never edited**. Custom code only. Never run
`odoo upgrade_code` unscoped on this tree — it rewrites core too.

## Module naming and layering

One concern per module, named `alessa_<concern>`. A module that joins two
others is named for the join and depends on both: `alessa_estimate_boq_link`,
`alessa_boq_cost_link`, `alessa_drawing_cycle`.

Keep the dependency direction honest. A module must not learn about a concern
that lives above it: `alessa_drawing_register` knows a revision and the
consultant's answer, and publishes `_reset_blockers()`;
`alessa_drawing_cycle`, which alone knows that site work was closed on that
approval, adds its rule through the hook. Same shape for
`_lost_blockers()` between `alessa_estimating` and `alessa_estimate_boq_link`.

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

`alessa_kw_base` carries the chart of accounts: 98 accounts, five levels,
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
cd /Users/loaielbon/Odoo/V20
./odoo-20-env/bin/python odoo/odoo-bin \
    -c conf/odoo-alessa.conf \
    -d alessa_contracting \
    -u <module>[,<module>...] \
    --test-enable --stop-after-init --no-http \
    > /tmp/test.log 2>&1
grep -E "odoo.tests.result|FAIL:|^ERROR: Test" /tmp/test.log | tail
```

Only tests of the modules named with `-u` run. One module at a time while
working; add the modules that touch the same records before committing.

**Stop the demo servers first.** A running server holds locks on the
database and the upgrade dies with `canceling statement due to lock timeout`.
Check with:

```
psql -d postgres -c "select pid, state from pg_stat_activity
                      where datname='alessa_contracting'"
```

A session `idle in transaction` is a crashed or hung Odoo; kill that process
before retrying.

`alessa_field_service` is **not installed** on `alessa_contracting` — run its
tests against `alessa_aluminium`. Nine further modules are absent from both
siblings, so a module's tests may report `0 of 0 tests` on the wrong database:
always read the test count, not just the exit code.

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
    -c conf/odoo-alessa.conf -d alessa_contracting <module>
```

Current coverage: 2,605 of 2,616 strings, all 25 modules.

**No ruling-family names in demo data.** Al-Sabah is restricted; use
given-name surnames.
