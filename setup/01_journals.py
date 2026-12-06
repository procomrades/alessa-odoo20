"""Wire journals to the documented Kuwaiti contracting accounts.

Run with:  python3 -m odoo shell -c conf/odoo-alessa.conf -d <db> < 01_journals.py
Idempotent: safe to re-run.
"""

A = env['account.account'].with_context(active_test=False)
J = env['account.journal']


def acc(code):
    a = A.search([('code', '=', code)], limit=1)
    if not a:
        raise ValueError(f"account {code} not found")
    return a


main_bank = acc('110201')
proj_bank = acc('110202')
cash_box = acc('110101')
petty = acc('110102')
out_receipts = acc('110703')
out_payments = acc('210401')
suspense = acc('110701')

# --- Bank journal: main account ------------------------------------------
bank_j = J.search([('type', '=', 'bank')], order='id', limit=1)
if bank_j:
    bank_j.write({
        'name': 'Bank - Main Account',
        'code': 'BNK1',
        'default_account_id': main_bank.id,
        'suspense_account_id': suspense.id,
    })

# --- Second bank journal: projects account -------------------------------
proj_j = J.search([('code', '=', 'BNK2')], limit=1)
if not proj_j:
    proj_j = J.create({
        'name': 'Bank - Projects Account',
        'code': 'BNK2',
        'type': 'bank',
        'default_account_id': proj_bank.id,
        'suspense_account_id': suspense.id,
    })

# --- Cash journals -------------------------------------------------------
cash_j = J.search([('code', '=', 'CSH1')], limit=1)
if not cash_j:
    cash_j = J.search([('type', '=', 'cash'), ('code', '!=', 'PTY1')], order='id', limit=1)
if cash_j:
    cash_j.write({'name': 'Main Cash Box', 'code': 'CSH1',
                  'default_account_id': cash_box.id})
else:
    cash_j = J.create({'name': 'Main Cash Box', 'code': 'CSH1',
                       'type': 'cash', 'default_account_id': cash_box.id})

petty_j = J.search([('code', '=', 'PTY1')], limit=1)
if not petty_j:
    petty_j = J.create({'name': 'Petty Cash Custody', 'code': 'PTY1',
                        'type': 'cash', 'default_account_id': petty.id})

# --- Outstanding receipts / payments on every payment method line --------
for j in J.search([('type', 'in', ('bank', 'cash'))]):
    j.inbound_payment_method_line_ids.payment_account_id = out_receipts.id
    j.outbound_payment_method_line_ids.payment_account_id = out_payments.id

# --- Drop the auto-generated duplicates Odoo made from the code prefix ---
for code in ('110203', '110204', '110205'):
    dup = A.search([('code', '=', code)], limit=1)
    if not dup:
        continue
    if env['account.move.line'].search_count([('account_id', '=', dup.id)]):
        dup.active = False          # in use: archive instead of delete
        continue
    try:
        dup.unlink()
    except Exception:
        dup.active = False

env.cr.commit()

print("journals wired:")
for j in J.search([('type', 'in', ('bank', 'cash'))], order='code'):
    inb = j.inbound_payment_method_line_ids.payment_account_id[:1].code or '-'
    outb = j.outbound_payment_method_line_ids.payment_account_id[:1].code or '-'
    print(f"  {j.code:5} {j.name:28} default={j.default_account_id.code or '-':7}"
          f" in={inb:7} out={outb}")
leftovers = A.search([('code', 'in', ('110203', '110204', '110205'))])
print("leftover auto-accounts:", leftovers.mapped('code') or "none")
