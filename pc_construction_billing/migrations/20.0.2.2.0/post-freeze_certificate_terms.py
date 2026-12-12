"""Fill in the frozen rate and contract quantity on certificates already posted.

The customer certificate line read its rate and contract quantity live off
the schedule of values. They are frozen on the line now, beside the amounts
and the invoice, and the compute that freezes them skips a posted or
cancelled certificate - which is the point, and which also means the upgrade
leaves those rows at zero unless they are filled in here.

The rate is recovered from the line's own frozen figures rather than from
the schedule as it stands: cumulative_amount over cumulative_qty is the rate
the customer was billed at, and it is exact whatever has been edited since.
This is the same recovery the subcontractor side uses, for the same reason.
"""
import logging

_logger = logging.getLogger(__name__)


def migrate(cr, version):
    if not version:
        return
    cr.execute("""
        UPDATE construction_payment_certificate_line AS l
           SET rate = l.cumulative_amount / l.cumulative_qty
          FROM construction_payment_certificate AS c
         WHERE c.id = l.certificate_id
           AND c.state IN ('posted', 'cancel')
           AND COALESCE(l.cumulative_qty, 0) <> 0
           AND COALESCE(l.rate, 0) = 0
    """)
    from_document = cr.rowcount
    # nothing measured means nothing billed: the schedule is as good as it gets
    cr.execute("""
        UPDATE construction_payment_certificate_line AS l
           SET rate = b.rate
          FROM construction_payment_certificate AS c,
               construction_contract_boq AS b
         WHERE c.id = l.certificate_id
           AND b.id = l.boq_line_id
           AND c.state IN ('posted', 'cancel')
           AND COALESCE(l.rate, 0) = 0
    """)
    from_schedule = cr.rowcount
    # the contract quantity has no frozen counterpart to recover it from
    cr.execute("""
        UPDATE construction_payment_certificate_line AS l
           SET contract_qty = b.quantity
          FROM construction_payment_certificate AS c,
               construction_contract_boq AS b
         WHERE c.id = l.certificate_id
           AND b.id = l.boq_line_id
           AND c.state IN ('posted', 'cancel')
           AND COALESCE(l.contract_qty, 0) = 0
    """)
    quantities = cr.rowcount
    _logger.info(
        "customer certificates: froze %s rate(s) from the document, %s from "
        "the schedule, and %s contract quantity(ies)",
        from_document, from_schedule, quantities)
