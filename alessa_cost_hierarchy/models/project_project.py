from odoo import _, api, fields, models


class ProjectProject(models.Model):
    """Carry the cost structure and its planned figures onto a new project.

    Odoo's template copies tasks and stages. It knows nothing of cost nodes,
    so a project started from a template arrived with its plan and no budget
    at all - measured as zero nodes on a project created from the villa
    template.

    What travels is the structure and the planned figures. What does not: the
    approval, anything actual, anything committed, and every reference to the
    project the template came from. The copy arrives as a draft version that
    somebody still has to approve, because an approval belongs to the project
    it was given for.
    """
    _inherit = 'project.project'

    def copy_data(self, default=None):
        values = super().copy_data(default=default)
        for value in values:
            value.pop('cost_node_ids', None)
        return values

    def copy(self, default=None):
        """Duplicating a project carries its cost structure as a draft.

        Making a template out of a project is a copy, so without this the
        template itself arrives with no nodes - which is exactly how the
        villa template came to have 31 tasks and no budget.
        """
        copies = super().copy(default=default)
        for source, target in zip(self, copies):
            source._copy_cost_structure(target)
        return copies

    def action_create_from_template(self, values=None, role_to_users_mapping=None):
        result = super().action_create_from_template(
            values=values, role_to_users_mapping=role_to_users_mapping)
        # Odoo returns the new project itself here, not an action. Reading it
        # as an action was why the budget silently failed to travel: the hook
        # ran, found nothing to work on, and said nothing.
        target = result
        if isinstance(result, dict):
            target = self.browse(result.get('res_id'))
        if target and target._name == self._name:
            self._copy_cost_structure(target)
        return result

    def _copy_cost_structure(self, target):
        """Copy the nodes, then the planned budget into one draft version."""
        self.ensure_one()
        if not target or target == self:
            return False
        Node = self.env['construction.cost.node']
        # Check before reading anything: a user who may copy a project but
        # not keep a cost hierarchy cannot even read the source nodes, and an
        # ordinary project duplication must not fail because of this module.
        if not (Node.has_access('read') and Node.has_access('create')):
            target.message_post(body=_(
                "The cost structure and budget were not copied: you do not "
                "have the right to keep a cost hierarchy. Ask someone who "
                "does to copy them onto this project."))
            return False
        source_nodes = Node.search([('project_id', '=', self.id)],
                                   order='parent_path')
        if not source_nodes:
            return False
        if Node.search_count([('project_id', '=', target.id)]):
            # the action has been run before on this project; copying again
            # would double every node
            return False

        mapping = {}
        for node in source_nodes:
            copy = Node.create({
                'name': node.name,
                'code': node.code,
                'node_type': node.node_type,
                'sequence': node.sequence,
                'note': node.note,
                'project_id': target.id,
                'parent_id': mapping.get(node.parent_id.id, False),
                # a fresh analytic account is made for the new project; the
                # source project's own account must not be shared
                'analytic_account_id': False,
            })
            mapping[node.id] = copy.id

        planned = self.env['construction.cost.node.budget'].search(
            [('node_id', 'in', source_nodes.ids)])
        if not planned:
            return True

        self.env['construction.budget.version'].create({
            'project_id': target.id,
            'date': fields.Date.context_today(self),
            'reason': _("Copied from the template %s", self.display_name),
            'line_ids': [fields.Command.create({
                'node_id': mapping[line.node_id.id],
                'account_id': line.account_id.id,
                'name': line.name,
                'amount': line.amount,
            }) for line in planned if line.node_id.id in mapping],
        })
        return True
