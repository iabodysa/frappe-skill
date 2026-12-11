---
name: telemetry-and-update-checks
description: Frappe sends usage to the pulse endpoint only when site_config holds pulse_api_key and the System Settings telemetry flag is on, and update notifications are a separate System Settings check.
triggers: ["pulse", "pulse_api_key", "enable_telemetry", "disable_system_update_notification", "telemetry off", "data sent to frappe", "app vendor data", "update check outbound", "block data to developer", "re-check after update telemetry"]
product: frappe
---

# Telemetry and update checks

## paths

frappe/utils/telemetry/pulse/client.py — is_enabled, boot_config, capture, send_queued_events
frappe/utils/telemetry/__init__.py — add_bootinfo
frappe/boot.py — get_sentry_dsn
frappe/utils/change_log.py — check_for_update, show_update_popup
frappe/core/doctype/system_settings/system_settings.py — enable_telemetry, disable_system_update_notification
frappe/utils/install.py — complete_setup_wizard

## rules

MUST re-check after every update and migrate: `enable_telemetry` is 0, `disable_system_update_notification` is 1, `pulse_api_key` is absent from site_config, and the pulse host resolves to nothing.
MUST run the re-check as `frappe.get_system_settings("enable_telemetry")`, `frappe.get_system_settings("disable_system_update_notification")` and `frappe.conf.get("pulse_api_key")` per site, and MUST read any other value as FAIL.
MUST expect a new install to seed `enable_telemetry` to 1.
MUST expect `get_sentry_dsn` to return nothing while `enable_telemetry` is off, whatever `FRAPPE_SENTRY_DSN` holds.

## how

`send_queued_events` and `is_enabled` both read `pulse_api_key` from the site config, so a site that never holds the key sends nothing even when the flag is on. The update-notification check in `change_log` reads its own System Settings flag and is independent of telemetry. The hosts-file block on the pulse hostname is operator policy outside the framework; it backstops a future key.

Policy, not framework: the owner bans any data sent to an app vendor. Company channels such as chat webhooks, mail, Drive backup and the host monitoring agent are not vendors and stay.
