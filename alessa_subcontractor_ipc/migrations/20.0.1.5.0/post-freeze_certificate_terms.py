"""Fill in the frozen rate and contract quantity on certificates already posted.

rate and contract_qty used to be read live off the bill of quantities. They
are now frozen on the line, like the amounts beside them, and the compute
that freezes them skips any line whose certificate is posted or cancelled -
which is the whole point, and which also means the upgrade leaves those rows
at zero unless they are filled in here.

The rate is recovered from the line's own frozen figures, not from the bill
of quantities as it stands today: cumulative_amount divided by
cumulative_qty is the rate that document was actually measured at, and it is
exact whatever has been edited since. Where there is no quantity to divide
by there is no money either, so the current rate is as good an answer as
exists.
"""
import logging

_logger = logging.getLogger(__name__)


def migrate(cr, version):
    if not version:
        return
    # the rate the document was paid at, from the document
    cr.execute("""
        UPDATE construction_subcontract_certificate_line AS l
           SET rate = l.cumulative_amount / l.cumulative_qty
         WHERE l.state IN ('posted', 'cancel')
           AND COALESCE(l.cumulative_qty, 0) <> 0
           AND COALESCE(l.rate, 0) = 0
    """)
    from_document = cr.rowcount
    # nothing measured, so nothing to recover: take the schedule as it stands
    cr.execute("""
        UPDATE construction_subcontract_certificate_line AS l
           SET rate = b.rate,
               contract_qty = b.quantity
          FROM construction_subcontract_boq AS b
         WHERE b.id = l.boq_line_id
           AND l.state IN ('posted', 'cancel')
           AND COALESCE(l.rate, 0) = 0
    """)
    from_schedule = cr.rowcount
    # the contract quantity has no frozen counterpart to recover it from
    cr.execute("""
        UPDATE construction_subcontract_certificate_line AS l
           SET contract_qty = b.quantity
          FROM construction_subcontract_boq AS b
         WHERE b.id = l.boq_line_id
           AND l.state IN ('posted', 'cancel')
           AND COALESCE(l.contract_qty, 0) = 0
    """)
    quantities = cr.rowcount
    _logger.info(
        "subcontract certificates: froze %s rate(s) from the document, %s "
        "from the schedule, and %s contract quantity(ies)",
        from_document, from_schedule, quantities)
