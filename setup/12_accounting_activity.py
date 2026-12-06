"""Give the accounting screens real content: receipts, a vendor bill, a customer
invoice where that is correct, and payments.

Deliberately NOT done where a billing module already recognises revenue by
percentage of completion: raising a sales invoice there would credit revenue a
second time, which is the exact defect this build exists to prevent. Those
companies bill through payment certificates instead.

Idempotent.
"""
from odoo import fields

company = env.company
today = env.cr.now().date()
A = env['account.account']
acc = lambda c: A.search([('code', '=', c)], limit=1)
bank = env['account.journal'].search([('code', '=', 'BNK1')], limit=1)
has_poc = 'construction.contract' in env

report = []

# ---------------------------------------------------------------- receipts
po = env['purchase.order'].search([('state', '=', 'purchase')], limit=1)
if po:
    for picking in po.picking_ids.filtered(lambda p: p.state not in ('done', 'cancel')):
        for move in picking.move_ids:
            move.quantity = move.product_uom_qty
            move.picked = True
        picking.button_validate()
    report.append(f"receipts validated for {po.name}")

# ------------------------------------------------------------- vendor bill
bill = po.invoice_ids.filtered(lambda m: m.state == 'posted')[:1] if po else None
if po and not bill:
    po.action_create_invoice()
    bill = po.invoice_ids.filtered(lambda m: m.state == 'draft')[:1]
    if bill:
        bill.invoice_date = today
        bill.action_post()
if bill:
    report.append(f"vendor bill {bill.name} {bill.amount_total:,.2f} {bill.state}")

# ---------------------------------------------------------- customer invoice
invoice = env['account.move'].search(
    [('move_type', '=', 'out_invoice'), ('state', '=', 'posted')], limit=1)
if has_poc:
    report.append("customer invoice skipped: this company recognises revenue by "
                  "percentage of completion and bills through payment "
                  "certificates, so a sales invoice would double-count revenue")
elif not invoice:
    so = env['sale.order'].search([('state', '=', 'sale')], limit=1)
    if so and so.invoice_status == 'to invoice':
        invoice = so._create_invoices()
        invoice.invoice_date = today
        invoice.action_post()
        report.append(f"customer invoice {invoice.name} "
                      f"{invoice.amount_total:,.2f} {invoice.state}")
elif invoice:
    report.append(f"customer invoice {invoice.name} already posted")

# ----------------------------------------------------------------- payments
def pay(move, amount, memo):
    existing = env['account.payment'].search([('memo', '=', memo)], limit=1)
    if existing:
        return existing
    inbound = move.move_type == 'out_invoice'
    payment = env['account.payment'].create({
        'payment_type': 'inbound' if inbound else 'outbound',
        'partner_type': 'customer' if inbound else 'supplier',
        'partner_id': move.partner_id.id,
        'amount': amount,
        'date': today,
        'journal_id': bank.id,
        'memo': memo,
    })
    payment.action_post()
    return payment


if invoice and invoice.state == 'posted':
    p = pay(invoice, round(invoice.amount_total * 0.4, 3),
            f"دفعة من العميل — {invoice.name}")
    report.append(f"customer payment {p.name} {p.amount:,.2f}")
elif has_poc:
    # settle part of what the payment certificate put into receivables
    cert = env['construction.payment.certificate'].search(
        [('state', '=', 'posted')], limit=1)
    if cert:
        memo = f"تحصيل {cert.name}"
        existing = env['account.payment'].search([('memo', '=', memo)], limit=1)
        if existing:
            report.append(f"customer payment {existing.name} already posted")
        else:
            payment = env['account.payment'].create({
                'payment_type': 'inbound', 'partner_type': 'customer',
                'partner_id': cert.partner_id.id,
                'amount': round(cert.net_payable * 0.5, 3),
                'date': today, 'journal_id': bank.id, 'memo': memo,
            })
            payment.action_post()
            report.append(f"customer payment {payment.name} {payment.amount:,.2f} "
                          f"(against certificate {cert.name})")

if bill and bill.state == 'posted':
    p = pay(bill, round(bill.amount_total * 0.5, 3), f"دفعة للمورد — {bill.name}")
    report.append(f"vendor payment {p.name} {p.amount:,.2f}")

env.cr.commit()

print()
print(f"company: {company.name}")
for line in report:
    print(f"  - {line}")
AML = env['account.move.line'].search([('parent_state', '=', 'posted')])
print(f"\nposted entries: {env['account.move'].search_count([('state','=','posted')])}"
      f" | imbalance {sum(AML.mapped('debit')) - sum(AML.mapped('credit')):,.2f}")
print(f"{'code':<8}{'account':<40}{'balance':>14}")
for code in ('110201', '110301', '210101', '410101', '510201', '110401'):
    a = acc(code)
    if not a:
        continue
    ls = AML.filtered(lambda l: l.account_id == a)
    bal = sum(ls.mapped('debit')) - sum(ls.mapped('credit'))
    if abs(bal) > 0.0005:
        print(f"{code:<8}{a.name[:38]:<40}{bal:>14,.2f}")
