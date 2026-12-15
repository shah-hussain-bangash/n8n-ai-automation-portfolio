# Facebook Leads to Odoo CRM

Reads Facebook Lead Ads form responses, classifies each lead with deterministic rules, checks Odoo for existing opportunities, and sends welcome messages only when the lead opted into the relevant channel.

**Status:** Inactive by default. The Odoo node ran against a loopback JSON-RPC service. The Facebook trigger, Slack, Gmail and WhatsApp were simulated.

## Setup

1. Import [workflow.json](workflow.json) and select the staging Facebook page and lead form.
2. Configure Odoo, Slack, Gmail and WhatsApp using [CONFIGURATION.md](CONFIGURATION.md).
3. Check the form field names and capture email and WhatsApp permission in separate fields.
4. Run test leads through a staging CRM before connecting live Facebook events and welcome messages.

## Processing rules

- The workflow accepts the trigger's nested `data` shape, raw `field_data`, and legacy flat data. Each lead needs a Facebook lead ID and at least one valid contact.
- Odoo lookup checks email first, then an exact international phone string when available. Keep existing phone values in the same format. Lookup errors route to review without creating an opportunity. Serialize intake for the same contact because a search followed by create is a non-atomic operation.
- A new opportunity gets a segment, a desk and a score. Salesperson assignment uses a real Odoo user ID only when the desk mapping contains a positive ID.
- An Odoo record ID is required before either welcome channel can run. Email and WhatsApp opt-in are evaluated independently, and a failure in one welcome channel does not block the other or the internal notification.

## Validation

The corrected workflow passed **12 of 12** isolated scenarios in n8n 2.50.6. The original passed **1 of 12** on the same checks. The suite exercised nested form intake, email and phone duplicates, consent gates, invalid contacts, Odoo failure paths, independent welcome channels, and multiple leads in one event.

![Twelve isolated execution results for Facebook Leads to Odoo CRM](../../docs/images/execution-evidence/facebook-leads-to-odoo.png)

[Execution evidence](../../docs/evidence/2026-12-15/facebook-leads-to-odoo.json) · [Structural validation](validation.json). Live Facebook permissions, the deployed Odoo instance and outbound delivery remain unverified.

## Source

Prepared from the owner-supplied export `Real Estate Lead Pipeline → Odoo CRM.json`. The original segment desks are retained. Unmapped desks are recorded in the opportunity description.
