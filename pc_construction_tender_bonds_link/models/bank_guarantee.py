"""A guarantee may belong to a tender as well as to a contract."""
from odoo import fields, models


class ConstructionBankGuarantee(models.Model):
    _inherit = 'construction.bank.guarantee'

    tender_ids = fields.One2many(
        'construction.tender', 'tender_bond_id', readonly=True,
        string="المناقصات",
        help="المناقصة التي قُدِّمت بهذه الكفالة. واحدة في العادة.")

    def _guarantee_owners(self):
        """A tender counts as an owner, so a tender bond needs no contract.

        This is what lets pc_construction_bonds leave contract_id optional
        without leaving a guarantee attached to nothing: the base answers
        with the contract, this adds the tender, and putting one into force
        is refused there while the answer is empty.

        A list, appended to rather than unioned: a contract and a tender are
        different models, and Odoo refuses to union records across models.
        """
        self.ensure_one()
        return super()._guarantee_owners() + [self.tender_ids]
