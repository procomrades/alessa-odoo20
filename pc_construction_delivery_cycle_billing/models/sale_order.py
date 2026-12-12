from odoo import SUPERUSER_ID, _, fields, models
from odoo.exceptions import UserError


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    construction_contract_id = fields.Many2one(
        'construction.contract', readonly=True, copy=False)

    def _write_delivery_contract(self, project):
        """Open the contract the plan will be certified against.

        The accepted quotation's own lines become the contract's bill of
        quantities, and its terms are copied as they stood. Nothing is typed
        again, and nothing afterwards changes the contract if the quotation
        is edited: the contract carries its own copy.
        """
        self.ensure_one()
        # a confirmed state is not the customer's acceptance: it was measured
        # that a colleague can confirm an order whose require_signature is set
        # and which carries no signature at all. A contract is what the
        # customer is billed against, so it waits for evidence they accepted.
        if 'is_customer_accepted' in self._fields and not self.is_customer_accepted:
            raise UserError(_(
                "%(order)s has no record of the customer accepting it. "
                "Confirming an order is something we do; accepting it is "
                "something they do. Record the signature, or the letter or "
                "email they accepted on, before opening a contract.",
                order=self.name))
        # take the order row before reading whether a contract exists, so two
        # requests cannot each decide there is none and make one
        self.env.cr.execute(
            "SELECT id FROM sale_order WHERE id = %s FOR UPDATE", [self.id])
        self.env.invalidate_all()
        existing = self.env['construction.contract'].search(
            [('sale_order_id', '=', self.id)], limit=1)
        if existing:
            raise UserError(_(
                "%(order)s already has the contract %(contract)s. A second "
                "contract from one accepted quotation would bill the customer "
                "twice for the same work.",
                order=self.name, contract=existing.name))

        # Written by the system, not by the person confirming. A salesperson
        # confirms an accepted quotation - that is whose job it is, and they
        # hold CRM rights the accountant does not - but creating a contract
        # needs accounting rights they do not have. Demanding both of one
        # person would mean nobody could close the step. The data all comes
        # from the quotation, and the acceptance was permission-checked
        # above, so there is nothing here the user is deciding unchecked.
        # with_user(SUPERUSER_ID), not sudo(): sudo leaves uid as the
        # salesperson, and the tracking note Odoo writes when the contract
        # opens is authored by that uid, which the mail layer then refuses
        # on a document they do not own. Authoring it as the system is what
        # makes the step completable at all.
        contract = self.env['construction.contract'].with_user(
            SUPERUSER_ID).create({
            'name': _("New"),
            'project_id': project.id,
            'partner_id': self.partner_id.id,
            'contract_value': self.amount_untaxed,
            'sale_order_id': self.id,
            'terms': self.note,
            'boq_line_ids': self._cycle_boq_values(),
        })
        contract.action_open()
        self.sudo().construction_contract_id = contract.id
        # stays in the system environment it was made in: handing it back
        # in the salesperson's put every later write and tracking message on
        # it under a user who holds no rights on contracts, and the
        # confirmation failed on a chatter note
        return contract

    def _cycle_boq_values(self):
        """The priced lines of the quotation, as the contract's schedule.

        Sections and notes carry no money and are not items: they are what
        the customer reads, not what is measured. The rate is the line's own
        unit price after its discount, so the schedule totals the untaxed
        amount the customer agreed to, on the same basis as the contract
        value it is checked against.
        """
        self.ensure_one()
        values = []
        for line in self.order_line.filtered(lambda l: not l.display_type):
            values.append(
                fields.Command.create(self._cycle_boq_line_values(line)))
        return values

    def _cycle_boq_line_values(self, line):
        """One schedule item, from one priced line of the quotation.

        A hook of its own, so that a module with something more to say
        about an item - what it was estimated to cost, which cost node
        collects it - adds it here, on the line it belongs to, rather than
        matching a list of commands back to a list of lines afterwards and
        hoping the two are still in the same order.
        """
        quantity = line.product_uom_qty or 1.0
        return {
            'sequence': line.sequence,
            'code': line.boq_code,
            'name': line.name,
            'uom_id': line.product_uom_id.id if 'product_uom_id' in line._fields
                      else False,
            'quantity': quantity,
            # price_subtotal is after discount and before tax, which is
            # the basis the lump sum check compares against
            'rate': line.price_subtotal / quantity if quantity else 0.0,
        }
