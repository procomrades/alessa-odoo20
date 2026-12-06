"""Reclassify 110303 Retention Receivable from receivable to another current asset.

Odoo allows only the payment-term line to be receivable on a customer invoice,
so retention has to be a different kind of current asset for a payment
certificate to be an invoice. It remains an asset owed by the customer; it
simply stops competing with live invoices in the receivables ageing.

Idempotent.
"""
A = env['account.account']
account = A.search([('code', '=', '110303')], limit=1)
if not account:
    raise SystemExit("110303 not found")

print(f"110303 {account.name}: {account.account_type}")
if account.account_type == 'asset_receivable':
    lines = env['account.move.line'].search([('account_id', '=', account.id)])
    print(f"  journal items on it: {len(lines)}")
    account.account_type = 'asset_current'
    account.reconcile = True
    env.cr.commit()
    print(f"  -> {account.account_type} (reconcilable: {account.reconcile})")
else:
    print("  already reclassified")
