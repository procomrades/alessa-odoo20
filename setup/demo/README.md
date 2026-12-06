# Demo cycle, local only: opportunity to closed books

Run in order through `odoo-bin shell`:

```
demo_reset.py        removes only what these scripts made, and asserts the
                     two pre-existing certificates are untouched
seed_users.py        six demo roles (no passwords are set)
seed_stage0_crm.py   opportunity -> quotation -> 3 revisions -> internal
                     price approval -> the customer's recorded acceptance ->
                     confirmation, which writes the project, the task board
                     and the contract with the quotation's own BoQ
seed_full_cycle.py   reference data and the second (parked) project
seed_stage2.py       a variation, inspections, four posted certificates
seed_stage3.py       vendor comparison, receipt and partial billing, client
                     material, collection, handover and snags, retention,
                     final handover, closure
seed_stage4.py       the cost side: material and labour bills, a subcontract
                     certified by four different people, then closing again
```

Every figure is invented. Records depending on a company decision not yet
taken carry a **DEMO ASSUMPTION** note in their own chatter: retention 10%,
advance 10% recovered at 10%, a 12-month defects liability period.

Two role decisions are demo decisions, marked in `seed_users.py`:
the estimator also holds project manager (confirmation writes the project),
and the four subcontractor approvals go to four different people because
the system refuses one person walking all of them.

Idempotent: reset then the six seeds rebuild the same demonstration.
