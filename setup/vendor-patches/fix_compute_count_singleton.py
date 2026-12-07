#!/usr/bin/env python3
"""Make tk.construction.project._compute_count read the record, not self.

Idempotent: says so and changes nothing when the fix is already there.
"""
import sys
from pathlib import Path

BUGGY = """            job_order_ids = self.env['job.order'].search(
                [('project_id', '=', self.id)]).mapped('id')"""
FIXED = """            # LOCAL PATCH (Alessa): self.id inside "for rec in self" raises
            # "Expected singleton" the moment two sub projects are read
            # together, so any list carrying these counts failed to render.
            # It was also wrong before it crashed: with one record it read
            # that record's purchase orders by accident, not by intent.
            job_order_ids = self.env['job.order'].search(
                [('project_id', '=', rec.id)]).mapped('id')"""


def main(root):
    path = Path(root) / 'models' / 'construction_project.py'
    if not path.exists():
        print(f"not found: {path}")
        return 1
    source = path.read_text()
    if FIXED in source:
        print("already patched")
        return 0
    if BUGGY not in source:
        print("the line this patch expects is not there: check the module "
              "version by hand before trusting the counts")
        return 2
    path.write_text(source.replace(BUGGY, FIXED))
    print(f"patched {path}")
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1
                  else 'tk_construction_management'))
