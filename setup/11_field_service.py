"""Seed a field service project with visits at every stage. Idempotent."""
from datetime import timedelta
from odoo import Command, fields
from odoo.tools import BinaryBytes

company = env.company
now = fields.Datetime.now()
today = env.cr.now().date()

plan = env['account.analytic.plan'].search([('parent_id', '=', False)], limit=1) or \
    env['account.analytic.plan'].create({'name': 'Projects'})

project = env['project.project'].search([('is_fsm', '=', True)], limit=1)
if not project:
    analytic = env['account.analytic.account'].create(
        {'name': 'الخدمة الميدانية — تجريبي', 'plan_id': plan.id})
    project = env['project.project'].create({
        'name': 'الخدمة الميدانية — تجريبي',
        'is_fsm': True,
        'account_id': analytic.id,
        'fsm_worksheet_template_id': env.ref(
            'pc_construction_field_service.worksheet_installation').id,
    })

customer = env['res.partner'].search([('customer_rank', '>=', 0)], limit=1)
site = env['res.partner'].search([('name', '=', 'موقع العميل — قسيمة 12، بيان')], limit=1)
if not site:
    site = env['res.partner'].create({
        'name': 'موقع العميل — قسيمة 12، بيان', 'street': 'قطعة 5، شارع 366، قسيمة 8',
        'city': 'حولي'})

tech = env['res.users'].search([('login', '=', 'fsm.tech.demo')], limit=1)
if not tech:
    tech = env['res.users'].create({
        'name': 'فني التركيب — تجريبي', 'login': 'fsm.tech.demo',
        'group_ids': [Command.set([env.ref('base.group_user').id])]})

material = env['product.product'].search(
    [('type', '=', 'consu')], limit=1)

T = env['project.task']
SERVICE_TMPL = env.ref('pc_construction_field_service.worksheet_service')


def visit(name, vtype, offset_days, stage, template=None):
    task = T.search([('name', '=', name), ('project_id', '=', project.id)], limit=1)
    if task:
        return task
    task = T.create({
        'name': name, 'project_id': project.id,
        'partner_id': customer.id, 'fsm_site_partner_id': site.id,
        'fsm_type': vtype,
        'fsm_scheduled_start': now + timedelta(days=offset_days),
        'fsm_duration': 3.0,
        'user_ids': [Command.set(tech.ids)],
        'fsm_worksheet_template_id': (template or project.fsm_worksheet_template_id).id,
    })
    if stage in ('scheduled', 'dispatched', 'progress', 'done'):
        task.action_schedule()
    if stage in ('dispatched', 'progress', 'done'):
        task.action_dispatch()
    if stage in ('progress', 'done'):
        task.action_start()
        # a realistic arrival and departure, so time on site is not zero
        arrived = now + timedelta(days=offset_days)
        task.write({'fsm_started_on': arrived,
                    'fsm_ended_on': arrived + timedelta(hours=3, minutes=20)
                    if stage == 'done' else False})
    if stage == 'done':
        for line in task.fsm_worksheet_line_ids:
            if line.answer_type == 'check':
                line.answer_check = 'pass'
            elif line.answer_type == 'text':
                line.answer_text = 'تم التنفيذ حسب المخطط'
            else:
                line.answer_measure = 1.0
        if material:
            task.fsm_material_ids = [Command.create({
                'product_id': material.id, 'quantity': 4.0,
                'unit_cost': material.standard_price or 3.5})]
        task.write({'fsm_signature': BinaryBytes(b'\x89PNG\r\n\x1a\n demo signature'),
                    'fsm_signed_by': 'ممثل العميل'})
        task.action_sign()
        task.action_complete()
    return task


# the visits are named for the trade of the company being seeded, so each
# demo reads as its own business rather than a generic one
VISITS = {
    'default': [
        ('تركيب واجهة — الدور الأرضي', 'installation', -6, 'done', None),
        ('زيارة صيانة — ضبط المفصلات', 'repair', -1, 'progress', SERVICE_TMPL),
        ('فحص دوري — الواجهة الشمالية', 'inspection', 2, 'dispatched', SERVICE_TMPL),
        ('تركيب واجهة — الدور الأول', 'installation', 5, 'scheduled', None),
        ('زيارة ضمان — تسريب', 'warranty', 9, 'draft', SERVICE_TMPL),
    ],
    'مطابخ': [
        ('تركيب مطبخ — الوحدات السفلية', 'installation', -6, 'done', None),
        ('زيارة صيانة — ضبط أبواب الخزائن', 'repair', -1, 'progress', SERVICE_TMPL),
        ('فحص دوري — أسطح الكوريان', 'inspection', 2, 'dispatched', SERVICE_TMPL),
        ('تركيب مطبخ — الوحدات العلوية', 'installation', 5, 'scheduled', None),
        ('زيارة ضمان — تسريب حوض الجلي', 'warranty', 9, 'draft', SERVICE_TMPL),
    ],
}
trade = next((k for k in VISITS if k != 'default' and k in company.name), 'default')
for name, vtype, offset, stage, template in VISITS[trade]:
    visit(name, vtype, offset, stage, template)

env.cr.commit()

tasks = T.search([('project_id', '=', project.id)], order='fsm_scheduled_start')
print()
print(f"field service project: {project.name}")
print(f"{'visit':<36}{'type':<14}{'scheduled':<18}{'status':<12}{'hrs':>6}{'materials':>11}")
print("-" * 98)
for t in tasks:
    print(f"{t.name[:34]:<36}{t.fsm_type or '':<14}"
          f"{str(t.fsm_scheduled_start)[:16]:<18}{t.fsm_state:<12}"
          f"{t.fsm_time_on_site:>6.1f}{t.fsm_material_cost:>11,.2f}")
print("-" * 98)
done = tasks.filtered(lambda t: t.fsm_state == 'done')
print(f"completed {len(done)} | worksheet checks answered: "
      f"{sum(1 for l in done.fsm_worksheet_line_ids if l.answer_done)}"
      f"/{len(done.fsm_worksheet_line_ids)} | signed: "
      f"{all(t.fsm_signature for t in done)}")
cost = env['account.analytic.line'].search(
    [('account_id', '=', project.account_id.id)])
print(f"materials costed to the project: {-sum(cost.mapped('amount')):,.2f} د.ك")
