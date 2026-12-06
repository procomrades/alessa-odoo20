from odoo import _, api, fields, models
from odoo.exceptions import UserError


class ProjectProject(models.Model):
    """A project that free-issues client material gets its own store.

    Ownership alone does not separate two jobs: the same client can free
    issue steel to two villas, and owner_id is one partner on both. So the
    separation is by location, under the client's ownership - the location
    says which job the material belongs to, the owner says it is not ours.
    """
    _inherit = 'project.project'

    owner_material_location_id = fields.Many2one(
        'stock.location', string="Client Material Store", copy=False,
        help="Where this project's free-issued client material is held. One "
             "per project, because ownership alone cannot tell two of the "
             "same client's jobs apart.")
    owner_partner_id = fields.Many2one(
        'res.partner', string="Material Owner", copy=False,
        help="The client who owns the free-issued material. Stock carrying "
             "an owner is excluded from the company's valuation.")

    def action_prepare_owner_store(self):
        """Make the project's client-material location. Moves nothing.

        Existing stock is not relocated and nobody's ownership is changed:
        this only creates the place for it, so the decision about what to
        move into it stays a person's to make.
        """
        self.ensure_one()
        if not self.owner_partner_id:
            raise UserError(_(
                "Say which client owns the material before making the store: "
                "stock with no owner is the company's own."))
        if self.owner_material_location_id:
            return self.owner_material_location_id
        warehouse = self.env['stock.warehouse'].search(
            [('company_id', '=', self.company_id.id or self.env.company.id)],
            limit=1)
        if not warehouse:
            raise UserError(_("This company has no warehouse to put it in."))
        location = self.env['stock.location'].create({
            'name': _("Client material - %s", self.name),
            'location_id': warehouse.lot_stock_id.id,
            'usage': 'internal',
            'company_id': warehouse.company_id.id,
        })
        self.owner_material_location_id = location.id
        # the ownership field has to be visible for anybody to set it
        group = self.env.ref('stock.group_tracking_owner',
                             raise_if_not_found=False)
        if group and self.env.user not in group.user_ids:
            self.message_post(body=_(
                "<p>%(loc)s created for %(owner)s.</p>"
                "<p><b>The Consignment setting is not switched on.</b> Until "
                "it is, the Owner field does not appear and the material "
                "cannot be marked as the client's - it would be valued as "
                "ours. Enable it in Inventory settings.</p>",
                loc=location.complete_name,
                owner=self.owner_partner_id.display_name))
        else:
            self.message_post(body=_(
                "<p>%(loc)s created for %(owner)s. Receive the free-issued "
                "material into it with the Owner set, and it stays out of "
                "the company's valuation.</p>",
                loc=location.complete_name,
                owner=self.owner_partner_id.display_name))
        return location


class StockMoveLine(models.Model):
    """Client material does not drift between jobs without a decision."""
    _inherit = 'stock.move.line'

    def _owner_material_projects(self):
        """The projects whose client store this line touches, if any."""
        self.ensure_one()
        Project = self.env['project.project']
        locations = (self.location_id | self.location_dest_id)
        return Project.search([
            ('owner_material_location_id', 'in', locations.ids)])

    def _check_owner_material_stays_on_its_project(self):
        """Refuse to move one project's client material onto another.

        Not a warning: the client gave the material for their own villa, and
        spending it on somebody else's is both a stock error and a dispute.
        Overriding it is allowed, with the right and a reason on the record,
        through action_authorise_cross_project_use.
        """
        for line in self:
            if self.env.context.get('owner_material_authorised'):
                continue
            source = self.env['project.project'].search(
                [('owner_material_location_id', '=', line.location_id.id)],
                limit=1)
            if not source:
                continue
            dest = self.env['project.project'].search(
                [('owner_material_location_id', '=', line.location_dest_id.id)],
                limit=1)
            # going out of a client store is only free when it goes to that
            # project's own consumption, which is the customer-side location
            if dest and dest != source:
                raise UserError(_(
                    "%(qty)s of %(product)s belongs to %(owner)s and was "
                    "free-issued to %(source)s. Moving it to %(dest)s needs "
                    "an authorised transfer: the client gave it for their own "
                    "job.",
                    qty=line.quantity, product=line.product_id.display_name,
                    owner=source.owner_partner_id.display_name or _("the client"),
                    source=source.name, dest=dest.name))

    def _action_done(self):
        self._check_owner_material_stays_on_its_project()
        return super()._action_done()

    @api.model
    def authorise_cross_project_use(self, reason):
        """Return a context that allows one authorised cross-project move."""
        if not self.env.user.has_group(
                'alessa_owner_materials.group_owner_material_authoriser'):
            raise UserError(_(
                "Moving a client's material between jobs needs the client "
                "material authoriser right."))
        if not (reason or '').strip():
            raise UserError(_(
                "An authorised transfer of client material says why."))
        return {'owner_material_authorised': True,
                'owner_material_reason': reason}


class StockPicking(models.Model):
    _inherit = 'stock.picking'

    is_owner_material = fields.Boolean(
        compute='_compute_is_owner_material', store=True,
        string="Client material",
        help="This transfer touches a project's free-issued client material, "
             "so it carries no cost into the company's books.")

    @api.depends('location_id', 'location_dest_id')
    def _compute_is_owner_material(self):
        stores = self.env['project.project'].search(
            [('owner_material_location_id', '!=', False)]
        ).mapped('owner_material_location_id')
        for picking in self:
            picking.is_owner_material = bool(
                (picking.location_id | picking.location_dest_id) & stores)
