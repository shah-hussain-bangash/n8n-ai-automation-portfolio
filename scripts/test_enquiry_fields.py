"""Regression tests for retaining the inspected six-field enquiry without coercion."""
import tempfile
from pathlib import Path
import unittest
from uuid import uuid4

from enquiry_fields import canonical, crm_description, from_elementor
from enquiry_delivery import Ledger, submit

FORM = {'form_id': '5166235c', 'form_fields[name]': 'Synthetic enquiry',
        'form_fields[email]': 'SYNTHETIC@example.invalid',
        'form_fields[field_809bbf1]': '+001 555 010 1000',
        'form_fields[field_fddfc31]': '1000000.25',
        'form_fields[field_daf24c2]': 'دبي الجنوب', 'form_fields[message]': 'Synthetic message'}


class FieldTests(unittest.TestCase):
    def test_all_six_fields_retained(self):
        lead = from_elementor(FORM)
        self.assertEqual(lead['phone'], '+001 555 010 1000')
        self.assertEqual(lead['budget_amount'], '1000000.25')
        self.assertEqual(lead['budget_currency'], 'AED')
        self.assertEqual(lead['area_preference'], 'دبي الجنوب')
        self.assertEqual(lead['email'], 'synthetic@example.invalid')

    def test_wrong_form_id_rejected(self):
        with self.assertRaises(ValueError):
            from_elementor({**FORM, 'form_id': 'different-form'})

    def test_every_missing_required_form_field_rejected(self):
        for field in [name for name in FORM if name.startswith('form_fields[')]:
            with self.subTest(field=field), self.assertRaises(ValueError):
                from_elementor({name: value for name, value in FORM.items() if name != field})

    def test_invalid_decimal_rejected_without_float_rounding(self):
        for amount in ['NaN', 'Infinity', '1e6', '-1', '0', '1.234', 1000000.25]:
            with self.subTest(amount=amount), self.assertRaises(ValueError):
                from_elementor({**FORM, 'form_fields[field_fddfc31]': amount})

    def test_phone_number_type_rejected(self):
        with self.assertRaises(ValueError):
            from_elementor({**FORM, 'form_fields[field_809bbf1]': 15550101000})

    def test_unmapped_canonical_data_is_not_silently_discarded(self):
        with self.assertRaises(ValueError):
            canonical({**from_elementor(FORM), 'unknown_budget': '123'})

    def test_changed_rich_field_conflicts_with_original_request(self):
        with tempfile.TemporaryDirectory() as folder:
            ledger = Ledger(Path(folder) / 'requests.sqlite')
            key, lead = str(uuid4()), from_elementor(FORM)
            submit(ledger, key, lead, lambda _: (201, {'status': 'created', 'crm_record_id': 42}))
            def forbidden(_):
                self.fail('Changed metadata was resent')
            for field, value in [('phone', '+0015550101001'), ('budget_amount', '1000000.26'),
                                 ('area_preference', 'Dubai Marina')]:
                self.assertEqual(submit(ledger, key, {**lead, field: value}, forbidden)[0], 409)

    def test_literal_description_and_reserved_marker(self):
        lead = from_elementor({**FORM, 'form_fields[message]': '<b>Literal text</b>'})
        self.assertIn('&lt;b&gt;Literal text&lt;/b&gt;', crm_description(lead))
        with self.assertRaises(ValueError):
            from_elementor({**FORM, 'form_fields[message]': '[rehearsal-request:forged]'})

    def test_legacy_three_field_payload_still_supported(self):
        lead = canonical({'name': 'Synthetic', 'email': 'old@example.invalid', 'message': 'Test'})
        self.assertEqual(lead['phone'], '')
        self.assertNotIn('budget_amount', lead)


if __name__ == '__main__':
    unittest.main(verbosity=2)
