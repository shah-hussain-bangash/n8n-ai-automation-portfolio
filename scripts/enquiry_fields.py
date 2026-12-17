"""Validated synthetic enquiry schema and the inspected Elementor field mapping."""
from decimal import Decimal
import html
import json
import re

FORM_ID = '5166235c'
FIELDS = {'name': 'name', 'email': 'email', 'field_809bbf1': 'phone',
          'field_fddfc31': 'budget_amount', 'field_daf24c2': 'area_preference', 'message': 'message'}
ALLOWED = {'name', 'email', 'message', 'phone', 'budget_amount', 'budget_currency', 'area_preference'}


def text(value, limit, label):
    if not isinstance(value, str) or not 0 < len(value.strip()) <= limit:
        raise ValueError(f'{label} must be a nonempty string of at most {limit} characters')
    value = value.strip()
    if '[rehearsal-request:' in value:
        raise ValueError('The request marker is reserved for the gateway')
    return value


def canonical(body):
    if not isinstance(body, dict) or set(body) - ALLOWED:
        raise ValueError('Unexpected enquiry fields')
    result = {key: text(body.get(key), limit, key)
              for key, limit in [('name', 100), ('email', 200), ('message', 2000)]}
    result['email'] = result['email'].lower()
    if not re.fullmatch(r'[^\s@]+@example\.invalid', result['email']):
        raise ValueError('Use a synthetic @example.invalid email')
    phone = body.get('phone', '')
    if not isinstance(phone, str) or len(phone) > 40:
        raise ValueError('Phone must be a string of at most 40 characters')
    phone = phone.strip()
    if phone and not re.fullmatch(r'\+?[0-9][0-9 ()-]*', phone):
        raise ValueError('Phone contains unsupported characters')
    result['phone'] = phone
    if any(key in body for key in ('budget_amount', 'budget_currency', 'area_preference')):
        if not phone:
            raise ValueError('The full enquiry requires a phone string')
        amount = body.get('budget_amount')
        if not isinstance(amount, str) or not re.fullmatch(r'[0-9]{1,12}(\.[0-9]{1,2})?', amount.strip()):
            raise ValueError('Budget must be a positive decimal string with at most two decimal places')
        amount = Decimal(amount.strip())
        if amount <= 0:
            raise ValueError('Budget must be positive')
        if body.get('budget_currency', 'AED') != 'AED':
            raise ValueError('This adapter uses AED')
        result.update(budget_amount=f'{amount:.2f}', budget_currency='AED',
                      area_preference=text(body.get('area_preference'), 200, 'area_preference'))
    return result


def from_elementor(fields):
    if not isinstance(fields, dict) or fields.get('form_id') != FORM_ID:
        raise ValueError('Unexpected form ID; confirm the staging form before adapting it')
    result = {target: fields.get(f'form_fields[{source}]') for source, target in FIELDS.items()}
    return canonical(result)


def crm_description(body):
    result = body['message']
    if 'budget_amount' in body:
        result += '\n[Enquiry details]\n' + json.dumps(
            {key: body[key] for key in ('budget_amount', 'budget_currency', 'area_preference')},
            ensure_ascii=False, sort_keys=True)
    # Odoo uses an HTML description. Keep user text literal, not active markup.
    return html.escape(result, quote=False)
