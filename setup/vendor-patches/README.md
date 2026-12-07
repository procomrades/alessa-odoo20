# Patches to vendor code

`tk_construction_management` is vendor code and is **gitignored**, so a
fix made inside it is not under version control: reinstalling or updating
the module silently takes it away again. Each fix therefore lives here as
a script that can be run against whatever copy of the module is on disk,
and that does nothing when the fix is already in place.

Run one after installing or updating the vendor module:

    python3 setup/vendor-patches/<name>.py /path/to/tk_construction_management

## fix_compute_count_singleton

`_compute_count` on `tk.construction.project` loops `for rec in self` but
reads `self.id` on one line. Reading two sub projects together raises
`ValueError: Expected singleton`, so any list carrying those counts fails
to render. It was wrong before it crashed, too: with a single record it
read that record's work orders by accident rather than by intent.
