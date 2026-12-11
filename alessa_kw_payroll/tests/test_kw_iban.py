"""The IBAN check digits, and the mistakes they catch.

The point of this check is narrow and worth stating: a clerk copying thirty
characters off a bank letter gets the *length* right. So a shape check -
thirty characters beginning KW - passes exactly the mistake that happens,
and the file is then rejected by the bank days later without saying which
line, or the transfer bounces a month after the employee was not paid.

Every IBAN below is arithmetically valid or arithmetically invalid by
construction, computed rather than invented: the first version of these
fixtures used made-up check digits, one of which turned out to be valid by
luck and the other not.
"""
from odoo.addons.alessa_kw_payroll.models.hr_employee import (
    iban_check_digits, iban_is_valid, iban_numeric)
from odoo.exceptions import ValidationError
from odoo.tests import TransactionCase, tagged

# KW + check digits + CBKU + 22 digits, check digits computed.
GOOD = 'KW81CBKU0000000000001234560101'
GOOD_NBK = 'KW41NBOK0000000000009876540202'


@tagged('post_install', '-at_install')
class TestKwIban(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.employee = cls.env['hr.employee'].create({'name': 'حامل الآيبان'})

    def _set(self, iban):
        self.employee.kw_iban = iban

    # --- the arithmetic ------------------------------------------------
    def test_the_fixtures_really_do_check_out(self):
        """Asserted, not assumed: these are the basis of every test below."""
        for iban in (GOOD, GOOD_NBK):
            self.assertEqual(iban_numeric(iban) % 97, 1, iban)
            self.assertTrue(iban_is_valid(iban), iban)

    def test_the_letters_map_from_ten(self):
        """A is 10 and Z is 35, which is what makes the remainder work.

        KW00AB00 → AB00KW00 → A=10 B=11 0 0 K=20 W=32 0 0.
        """
        self.assertEqual(iban_numeric('KW00AB00'), 101100203200)

    def test_the_check_digits_are_derivable(self):
        self.assertEqual(iban_check_digits(GOOD[4:]), GOOD[2:4])
        self.assertEqual(iban_check_digits(GOOD_NBK[4:]), GOOD_NBK[2:4])

    # --- what passes ----------------------------------------------------
    def test_a_valid_iban_is_accepted(self):
        self._set(GOOD)
        self.assertEqual(self.employee.kw_iban, GOOD)

    def test_spaces_and_lower_case_are_tolerated(self):
        """A bank letter prints an IBAN in groups of four."""
        self._set('kw81 cbku 0000 0000 0000 1234 5601 01')
        self.assertTrue(self.employee.kw_iban)

    def test_an_empty_iban_is_allowed(self):
        """An employee may be recorded before his account is opened; the
        wage file refuses him separately, by name, before it is built."""
        self._set(False)
        self.assertFalse(self.employee.kw_iban)

    # --- what fails -----------------------------------------------------
    def test_a_single_digit_typo_is_refused(self):
        """The mistake this check exists for. Length is right, shape is
        right, one digit is wrong - and the old shape-only check passed
        it."""
        typo = GOOD[:12] + ('1' if GOOD[12] != '1' else '2') + GOOD[13:]
        self.assertEqual(len(typo), 30)
        self.assertTrue(typo.startswith('KW'))
        self.assertFalse(iban_is_valid(typo))
        with self.assertRaises(ValidationError) as caught:
            self._set(typo)
        message = str(caught.exception)
        # The right answer is in the message, in both languages: a clerk
        # told only "wrong" reads the letter again and types the same thing.
        self.assertIn(iban_check_digits(typo[4:]), message)
        self.assertIn('MOD-97', message)
        self.assertIn('الآيبان', message)

    def test_a_transposed_pair_is_refused(self):
        """MOD-97 catches a swap, which a digit-sum check would not."""
        swapped = GOOD_NBK[:20] + GOOD_NBK[21] + GOOD_NBK[20] + GOOD_NBK[22:]
        self.assertNotEqual(swapped, GOOD_NBK)
        self.assertFalse(iban_is_valid(swapped))
        with self.assertRaises(ValidationError):
            self._set(swapped)

    def test_wrong_check_digits_are_refused(self):
        wrong = 'KW00' + GOOD[4:]
        with self.assertRaises(ValidationError):
            self._set(wrong)

    def test_a_short_iban_is_refused_on_its_length(self):
        """Still the first thing said, because it is the clearer message."""
        with self.assertRaises(ValidationError) as caught:
            self._set(GOOD[:27])
        self.assertIn('ثلاثون', str(caught.exception))

    def test_a_non_kuwaiti_iban_is_refused(self):
        self._set(False)
        with self.assertRaises(ValidationError):
            self._set('GB29NWBK60161331926819' + '00000000')

    def test_punctuation_is_refused(self):
        with self.assertRaises(ValidationError):
            self._set('KW81-CBKU-0000-0000-0000-1234-5601')

    # --- the helper's own edges -------------------------------------------
    def test_the_helper_refuses_rubbish_without_raising(self):
        """It is called from the WPS builder too, where a raise would stop
        a whole batch over one bad row instead of naming the row."""
        for rubbish in ('', None, 'KW', 'not an iban at all', 'KW81' + 'Z' * 26):
            self.assertFalse(iban_is_valid(rubbish), repr(rubbish))
