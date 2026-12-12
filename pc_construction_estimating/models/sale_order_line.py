from odoo import fields, models


class SaleOrderLine(models.Model):
    """Which estimate item this offered line was priced from.

    The estimate already puts its item code on the line, and the code
    travels on into the contract's schedule of values. A code is what the
    customer reads, though, not a link: two estimates for the same villa
    use the same codes, a code is typed over during a negotiation, and a
    section heading carries none at all. So the code cannot answer the
    question the company actually asks six months into the works - what did
    we expect this item to cost when we priced it - and that question is
    the only reason the estimate was built up element by element.

    The link is recorded here, where the offer is made, because this is the
    last point at which the two sides are certainly the same thing. What is
    done with it afterwards is not this module's business.
    """
    _inherit = 'sale.order.line'

    estimate_item_id = fields.Many2one(
        'construction.estimate.item', string="بند التقدير",
        readonly=True, copy=False, index='btree_not_null', ondelete='set null',
        help="البند الذي بُني منه سعر هذا السطر في مرحلة التقدير.")
