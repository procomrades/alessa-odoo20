"""The tender bond: what it gates, and where it goes when we win."""
from odoo import _, api, fields, models
from odoo.exceptions import ValidationError

# A guarantee that is actually standing behind the bid.
IN_FORCE = ('active', 'extended')


class ConstructionTender(models.Model):
    _inherit = 'construction.tender'

    tender_bond_id = fields.Many2one(
        'construction.bank.guarantee', tracking=True, copy=False,
        string="الكفالة الابتدائية",
        domain="[('guarantee_type', '=', 'tender'), "
               "('direction', '=', 'issued'), "
               "('company_id', '=', company_id)]",
        help="خطاب الضمان الابتدائي المرافق للمظروف. يُترك فارغاً إن لم "
             "تطلبه هذه المناقصة.")
    tender_bond_required = fields.Boolean(
        compute='_compute_tender_bond_required', store=True, readonly=False,
        string="الكفالة الابتدائية مطلوبة",
        help="تُقرأ من قائمة المستندات: الكفالة الابتدائية إلزامية فيها، "
             "فهي مطلوبة. وتُعدَّل باليد لمناقصة تخالف ذلك.")
    tender_bond_state = fields.Selection(
        related='tender_bond_id.state', string="حالة الكفالة")
    tender_bond_amount = fields.Monetary(
        related='tender_bond_id.amount', string="قيمة الكفالة")
    tender_bond_expiry = fields.Date(
        related='tender_bond_id.expiry_effective', string="انتهاء الكفالة")

    @api.constrains('tender_bond_id')
    def _check_only_a_tender_bond_is_attached(self):
        """A performance bond on a tender is a filing mistake with a cost.

        It would pass the submission gate, which only asks that a bond be
        in force, and then the envelope would come back unopened for a
        guarantee the employer will not accept.

        The check lives here, not on the guarantee: the write happens on
        this field, and a constraint on the guarantee's inverse one2many
        does not fire when the tender is the record being written.
        """
        for tender in self:
            bond = tender.tender_bond_id
            if bond and bond.guarantee_type != 'tender':
                raise ValidationError(_(
                    "%(name)s نوعها %(type)s. المظروف لا يُقبل إلا بكفالة "
                    "ابتدائية.",
                    name=bond.name,
                    type=dict(bond._fields['guarantee_type'].selection).get(
                        bond.guarantee_type, bond.guarantee_type)))

    @api.depends('checklist_ids.document_type', 'checklist_ids.is_mandatory')
    def _compute_tender_bond_required(self):
        """Read off the checklist rather than asked for twice.

        The checklist already says whether this tender wants a tender bond;
        a second switch saying the same thing is a second fact that
        disagrees with the first as soon as somebody unticks one of them.
        Stored with readonly=False so a tender that genuinely differs can
        be overridden, and the override sticks until the checklist changes.
        """
        for tender in self:
            bond_row = tender.checklist_ids.filtered(
                lambda d: d.document_type == 'tender_bond')
            tender.tender_bond_required = bool(
                bond_row and any(bond_row.mapped('is_mandatory')))

    def _submit_blockers(self):
        """The tender's own list, plus what the bank is or is not holding."""
        self.ensure_one()
        blockers = super()._submit_blockers()
        if not self.tender_bond_required:
            return blockers
        bond = self.tender_bond_id.sudo()
        if not bond:
            blockers.append(_(
                "المناقصة تطلب كفالة ابتدائية ولا كفالة مرفقة. المظروف "
                "بلا كفالة يُرَد مغلقاً."))
            return blockers
        if bond.state not in IN_FORCE:
            blockers.append(_(
                "%(name)s ليست سارية - حالتها %(state)s. الكفالة المسوّدة "
                "ليست كفالة عند البنك.",
                name=bond.name,
                state=dict(bond._fields['state'].selection).get(
                    bond.state, bond.state)))
            return blockers
        if bond.expiry_effective and self.validity_expiry_date \
                and bond.expiry_effective < self.validity_expiry_date:
            blockers.append(_(
                "%(name)s تنتهي في %(bond)s وسريان العطاء حتى %(bid)s. "
                "الكفالة التي تسبق العطاء انتهاءً تُعاد بعمولة ثانية "
                "لنبقى في المنافسة.",
                name=bond.name, bond=bond.expiry_effective,
                bid=self.validity_expiry_date))
        return blockers

    def _warnings(self):
        said = super()._warnings()
        bond = self.tender_bond_id.sudo()
        if bond and bond.cash_margin_amount:
            said.append(_(
                "%(amount)s محجوزة نقداً مقابل الكفالة الابتدائية، ولا "
                "تعود إلى السيولة إلا بالإفراج عنها.",
                amount=self._money(bond.cash_margin_amount)))
        return said

    def action_award(self):
        """Won: the bond stops hanging off the tender and follows the job.

        Pointing it at the contract is not bookkeeping tidiness. The
        contract's outstanding-guarantee total and the closure gate both
        read guarantees by contract, so a bond left on the tender is an
        obligation that disappears from every screen that is supposed to
        chase it.
        """
        result = super().action_award()
        for tender in self:
            tender._hand_bond_to_contract()
        return result

    def _contract_for_bond(self):
        """The contract this tender became, if one has been raised yet.

        Found by its project's or its own link rather than created: raising
        a contract is a decision with a value and a schedule of payments on
        it, and an award button is not where that gets made. When there is
        no contract yet the bond stays on the tender and the hand-over
        happens the next time the award is confirmed.
        """
        self.ensure_one()
        return self.env['construction.contract'].sudo().search(
            [('tender_id', '=', self.id)], limit=1)

    def _hand_bond_to_contract(self):
        self.ensure_one()
        bond = self.tender_bond_id.sudo()
        if not bond or bond.contract_id:
            return False
        contract = self._contract_for_bond()
        if not contract:
            self.message_post(body=_(
                "<p>الكفالة الابتدائية %(name)s ما زالت على المناقصة: "
                "لا عقد بعد. تُنقل إليه عند إنشائه.</p>", name=bond.name))
            return False
        bond.contract_id = contract
        self.message_post(body=_(
            "<p>نُقلت الكفالة الابتدائية %(name)s إلى %(contract)s، "
            "فتظهر في كفالاته القائمة.</p>",
            name=bond.name, contract=contract.display_name))
        return True

    def action_hand_bond_to_contract(self):
        for tender in self:
            tender._hand_bond_to_contract()
        return True


class ConstructionContract(models.Model):
    """The contract that came out of a tender.

    The link lives here rather than on either side alone because it is what
    carries the bond across: without it the award would have to guess which
    contract it produced, and guessing is how a guarantee ends up on the
    wrong job.
    """
    _inherit = 'construction.contract'

    tender_id = fields.Many2one(
        'construction.tender', string="المناقصة", index='btree_not_null',
        copy=False, tracking=True,
        help="المناقصة التي جاء منها هذا العقد. تحديدها ينقل الكفالة "
             "الابتدائية إلى العقد.")

    def write(self, vals):
        """Linking a tender hands its bond over, without a second press."""
        result = super().write(vals)
        if vals.get('tender_id'):
            for contract in self:
                tender = contract.tender_id
                if tender and tender.state == 'awarded':
                    tender._hand_bond_to_contract()
        return result

    @api.model_create_multi
    def create(self, vals_list):
        contracts = super().create(vals_list)
        for contract in contracts.filtered('tender_id'):
            if contract.tender_id.state == 'awarded':
                contract.tender_id._hand_bond_to_contract()
        return contracts
