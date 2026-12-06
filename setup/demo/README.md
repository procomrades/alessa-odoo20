# Demo cycle, local only

Run in order, each through `odoo-bin shell`:

```
demo_reset.py       removes only what these scripts made, and asserts that
                    the two pre-existing certificates are untouched
seed_full_cycle.py  clients, vendors, products, two projects, two contracts
seed_stage2.py      six demo users, a variation, inspections, four posted
                    certificates with their invoices
seed_stage3.py      vendor comparison, receipt and partial billing, client
                    material, collection, handover and snags, retention,
                    final handover, closure
seed_stage4.py      the cost side: material and labour bills, a subcontract
                    certified by four different people, then closing again
```

Every figure is invented. Records that depend on a company decision not yet
taken carry a **DEMO ASSUMPTION** note in their own chatter: retention 10%,
advance 10% recovered at 10%, a 12-month defects liability period.

The scripts are idempotent: re-running `demo_reset.py` then the four seeds
rebuilds the same demonstration. Nothing outside the demo is touched - the
reset asserts it.
