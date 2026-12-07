# Demo cycle, local only: opportunity to closed books

Run in order through `odoo-bin shell`:

```
demo_reset.py        removes only what these scripts made - quotations,
                     opportunities, contracts, projects, demo bills - and
                     asserts the two pre-existing certificates are untouched
seed_users.py        six demo roles (no passwords are set)
seed_stage0_crm.py   opportunity -> quotation FROM THE VILLA TEMPLATE ->
                     3 revisions -> internal price approval -> the
                     customer's recorded acceptance -> confirmation, which
                     writes the project, the task board and the contract
                     with the quotation's own BoQ. Also leaves a third
                     quotation accepted and unconfirmed, to confirm by hand
seed_stage1.py       reference data and the second project's contract, its
                     schedule read from the without-basement template
seed_stage2.py       a variation, inspections, and six certificates - one
                     per template phase, each billing the difference
seed_stage3.py       vendor comparison, receipt and partial billing, client
                     material, collection, handover and snags, retention,
                     final handover, closure
seed_stage4.py       the cost side: material and labour bills, a subcontract
                     certified by four different people, then closing again
seed_stage5_board.py works both boards: everything built and ticked on the
                     finished villa, part built with open checks on the
                     running one
seed_stage6_drawings.py  twelve drawings per villa against the stages they
                     release
seed_stage7_fill.py  brings the running villa up to a job somebody is
                     actually on: client material, a subcontractor whose
                     certificate is with finance, four more inspections
                     including a rejection, more measurement, and a
                     purchase received and billed
walkthrough.py       drives one new villa end to end as the six roles and
                     reports PASS / FRICTION / FAIL per step. Rolled back:
                     it is a survey, not a seed. Run it after any change.
build_templates.py   regenerates alessa_kw_villa_templates from the
                     workbook in source/. Run offline, not in Odoo.
```

## Where the numbers come from

`source/Odoo20_Kuwait_Villa_Quotation_Templates.xlsx` is the client's own
workbook: two templates, 6 phases each, items coded SRV-101 to SRV-608 with
their quantities and units. The module is **generated from it**, because a
retyped bill of quantities is a bill of quantities with typos in it.

The workbook carries **no prices**. Every rate is a demo figure, chosen to
put the with-basement template near 320 KWD per built square metre. Records
depending on a company decision not yet taken carry a **DEMO ASSUMPTION**
note in their own chatter: retention 10%, advance 10% recovered at 10%, a
12-month defects liability period.

Two of the workbook's instructions no longer apply to Odoo 20:

* Step 1, enabling Quotation Templates in Sales settings, is unnecessary:
  there is no group gating the field in this version.
* The template needs a **cubic metre**, which Odoo 20 does not ship. The
  module adds it; `uom.category` is gone, so a unit stands on its own
  relative factor.

## Two demo role decisions, marked in the scripts

The estimator also holds project manager, because confirmation writes the
project. The four subcontractor approvals go to four different people,
because the system refuses one person walking all of them.

Idempotent: reset then the six seeds rebuild the same demonstration.
