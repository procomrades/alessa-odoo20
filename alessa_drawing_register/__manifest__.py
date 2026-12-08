{
    'name': 'Drawing Register & Transmittals (سجل المخططات ومحضر التسليم)',
    'summary': 'Shop, issued-for-construction and as-built drawings with revisions, '
               'submittal approval, transmittals, overdue alerts and register reports',
    'description': """
Drawing register and transmittals
=================================

A register of every drawing on a project, through its whole life:

* **Drawing types** - shop drawings, issued for construction, and as-built.
* **Per project**: code, title, discipline, current revision and status.
* **Revision log** - each revision carries its own attachment, submission date,
  review outcome and the consultant's comments. Nothing is overwritten.
* **Submittal outcomes** - submitted, approved, approved with comments, rejected.
  A rejection or an approval with comments asks for the next revision.
* **Transmittals** (محضر التسليم) - the formal note handing a set of revisions to
  the consultant or client, with acknowledgement.
* **Overdue alerts** - a daily check raises an activity on drawings that have
  missed their planned submission, and on revisions the consultant has sat on
  past the agreed review period.
* **Register report** - PDF and Excel.
    """,
    'author': 'Pro Comrades',
    'website': 'https://www.procomrades.com',
    'category': 'Services/Project',
    'version': '20.0.1.1.2',
    'depends': ['project', 'mail'],
    'data': [
        'security/ir.access.csv',
        'data/sequences.xml',
        'data/disciplines.xml',
        'data/cron.xml',
        'report/drawing_register_report.xml',
        'report/transmittal_report.xml',
        'views/drawing_views.xml',
        'views/drawing_revision_views.xml',
        'views/transmittal_views.xml',
        'views/drawing_discipline_views.xml',
        'wizard/drawing_register_xlsx_views.xml',
        'views/menus.xml',
    ],
    'license': 'LGPL-3',
    'installable': True,
    'application': True,
}
