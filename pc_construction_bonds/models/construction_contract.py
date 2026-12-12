"""What the contract is exposed to, and what is blocked against it."""
from odoo import _, api, fields, models

from .bank_guarantee import WARNING_DAYS

# A guarantee in force. Expired is deliberately not in here: it is not in
# force, and counting it as outstanding would hide the fact that it lapsed.
IN_FORCE = ('active', 'extended')


class ConstructionContract(models.Model):
    _inherit = 'construction.contract'

    guarantee_ids = fields.One2many(
        'construction.bank.guarantee', 'contract_id', string="الكفالات")
    insurance_ids = fields.One2many(
        'construction.project.insurance', 'contract_id', string="التأمين")

    total_issued_lg = fields.Monetary(
        compute='_compute_bond_position', string="الكفالات الصادرة السارية",
        help="قيمة ما أصدرناه من كفالات وما زال سارياً على هذا العقد. "
             "التزام على الشركة.")
    total_received_lg = fields.Monetary(
        compute='_compute_bond_position', string="الكفالات الواردة السارية",
        help="ما نحمله من كفالات المقاولين الفرعيين. ضمان للشركة، لا "
             "يُقاصّ بالصادر.")
    total_cash_margin = fields.Monetary(
        compute='_compute_bond_position', string="الهامش النقدي المحجوز",
        help="النقد المحجوز في البنوك مقابل الكفالات الصادرة السارية. هذا "
             "ما ينقص السيولة فعلاً، لا قيمة الكفالة.")
    guarantee_count = fields.Integer(compute='_compute_bond_position',
                                     string="عدد الكفالات")
    expiring_guarantee_count = fields.Integer(
        compute='_compute_bond_position', string="كفالات تقارب الانتهاء")
    active_insurance_count = fields.Integer(
        compute='_compute_bond_position', string="وثائق التأمين السارية")
    insurance_count = fields.Integer(compute='_compute_bond_position',
                                     string="عدد وثائق التأمين")

    @api.depends('guarantee_ids.state', 'guarantee_ids.amount',
                 'guarantee_ids.cash_margin_amount',
                 'guarantee_ids.direction', 'guarantee_ids.expiry_effective',
                 'insurance_ids.state')
    def _compute_bond_position(self):
        """Read without sudo: these are the contract's own documents.

        A guard reads through with sudo because whether a period was
        charged is a fact about the company. A total shown on a screen is
        not a guard - it is what this reader may see - so it stays in his
        own rights, and a figure he cannot account for is worse than a
        figure he cannot see.
        """
        for contract in self:
            bonds = contract.guarantee_ids
            live = bonds.filtered(lambda b: b.state in IN_FORCE)
            issued = live.filtered(lambda b: b.direction == 'issued')
            contract.total_issued_lg = sum(issued.mapped('amount'))
            contract.total_received_lg = sum(
                live.filtered(lambda b: b.direction == 'received')
                .mapped('amount'))
            contract.total_cash_margin = sum(
                issued.mapped('cash_margin_amount'))
            contract.guarantee_count = len(bonds)
            contract.expiring_guarantee_count = len(live.filtered(
                lambda b: 0 <= b.days_to_expiry <= WARNING_DAYS))
            policies = contract.insurance_ids
            contract.insurance_count = len(policies)
            contract.active_insurance_count = len(
                policies.filtered(lambda p: p.state == 'active'))

    def action_view_guarantees(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _("كفالات %s", self.display_name),
            'res_model': 'construction.bank.guarantee',
            'view_mode': 'list,form',
            'domain': [('contract_id', '=', self.id)],
            'context': {'default_contract_id': self.id,
                        'default_partner_id': self.partner_id.id},
        }

    def action_view_insurance(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _("تأمين %s", self.display_name),
            'res_model': 'construction.project.insurance',
            'view_mode': 'list,form',
            'domain': [('contract_id', '=', self.id)],
            'context': {'default_contract_id': self.id},
        }

    def _bond_closure_blockers(self):
        """Guarantees that must be settled before the books close.

        Published here rather than asserted at closure, because this
        module does not know that a closure exists - pc_construction_bonds
        depends on the billing module, not on the lifecycle one. The
        closure bridge reads this list.

        Read with sudo deliberately, unlike the totals above: this one IS
        a guard, and whether the company is still committed to a bank is
        not a fact about who is looking. A guard that answers "nothing
        outstanding" because the reader cannot see the register is worse
        than no guard.
        """
        self.ensure_one()
        blockers = []
        live = self.sudo().guarantee_ids.filtered(
            lambda b: b.direction == 'issued' and b.state in IN_FORCE)
        if live:
            blockers.append(_(
                "%(count)s كفالة صادرة ما زالت سارية بقيمة %(amount)s، "
                "ولم يُفرَج عنها: %(names)s",
                count=len(live),
                amount=self.currency_id.format(sum(live.mapped('amount'))),
                names=", ".join(live.mapped('name'))))
        lapsed = self.sudo().guarantee_ids.filtered(
            lambda b: b.direction == 'issued' and b.state == 'expired')
        if lapsed:
            blockers.append(_(
                "%(count)s كفالة صادرة انتهت ولم تُقفل بإفراج ولا مصادرة: "
                "%(names)s",
                count=len(lapsed), names=", ".join(lapsed.mapped('name'))))
        return blockers
