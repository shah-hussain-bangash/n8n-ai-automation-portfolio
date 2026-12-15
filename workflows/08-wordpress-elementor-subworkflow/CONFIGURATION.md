# Configuration

Assign an HTTP Basic Auth credential with a staging WordPress username and application password to the connected HTTP nodes. Replace `REPLACE_WITH_WORDPRESS_HOST.example.com` with the staging host in **WordPress – Connection Test**, **Create Draft Page**, **Save Elementor Layout**, and **Apply Requested Page Status**. The disconnected diagnostic also requires a chosen staging page ID.

## Parent workflow input

| Field | Expected value |
| --- | --- |
| `page_title` | Non-blank string |
| `page_slug` | Non-blank string. WordPress returns the assigned slug. |
| `page_status` | Optional. Defaults to `draft`. Supports `draft`, `pending`, `private`, and `publish`. |
| `elementor_data` | Non-empty array of Elementor layout objects |

Map the fields in the parent Execute Sub-workflow node. For multiple records, choose **Run once for each item** and wait for completion. A call containing multiple items returns an input error before any HTTP request.

## Custom Elementor save endpoint

The custom `POST /wp-json/zenith-n8n/v1/elementor/save` implementation is supplied by the WordPress installation. This repository contains the n8n caller. It sends a JSON body with a numeric `page_id` and `elementor_data` as a serialized JSON string. Configure the endpoint to return a JSON object with `success: true` and the same numeric `page_id`, only after persisting the layout. Run this contract against staging before requesting a non-draft status. A missing or mismatched receipt stops finalization.

[WordPress Pages REST API reference](https://developer.wordpress.org/rest-api/reference/pages/)
