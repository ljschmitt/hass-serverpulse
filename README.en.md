# ServerPulse

[Deutsch](README.md) · [Report a security issue](SECURITY.md)

ServerPulse 1.0.2 monitors public websites, Plesk, Nextcloud and TLS certificates from Home Assistant Core 2026.12.0 or later. It measures service availability from a single location. It does not report operating system uptime.

![Simulated shop outage and two reference services](docs/overview-en.png)

<!-- ha-marketplace:exclude-start -->
## Install

1. Back up Home Assistant. As an administrator, open **Settings → Marketplace** and search for **ServerPulse**.
2. Select **ServerPulse** and install the stable release. Leave **Include pre-releases** off for stable updates only.

**If ServerPulse does not appear in the search results**, use the button below or choose **Add from link** in the Marketplace. Enter `https://github.com/ljschmitt/hass-serverpulse` and select **Integration** if prompted. Adding a custom repository requires a GitHub connection. Then install the stable release.

[![Open ServerPulse in Home Assistant Marketplace](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=ljschmitt&repository=hass-serverpulse&category=integration)
<!-- ha-marketplace:exclude-end -->

## After installation

Restart Home Assistant Core if prompted. For a new installation, open **Settings → Devices & services → Add integration → ServerPulse**. Choose mobile devices for site alerts and new targets. Leave the selection empty to disable notifications.

Open **ServerPulse** in the sidebar as an administrator. New installations start with paused targets. Confirm the targets and recipient settings before enabling checks. No extra container, broker or access token is required.

The panel and dashboard card follow your Home Assistant profile language. German profiles use German. Other profiles use English. The underlying sensor values and mobile notification text remain in German. Reload the page after updating if it still shows the previous interface.

## Configure checks

- Add only public services you are authorized to monitor. Enter the final HTTP or HTTPS address without credentials, query parameters or fragments. Redirects and private addresses are blocked. Text checks read up to 256 KiB. Never use secrets as match text.
- The Plesk profile checks for text on the sign-in page. The Nextcloud profile checks installation, maintenance and pending database upgrades. Neither needs account credentials. Neither verifies sign-in or synchronization.
- Choose two independent HTTPS reference hosts to help distinguish a site connectivity problem from individual service failures. The suggested references start paused. Check the target IP before grouping services during migrations.
- By default each service is checked every 60 seconds with a ten-second timeout. Two consecutive failures open an incident. The first subsequent success resolves it. Manual checks on active targets do not change statistics or alarm counters.
- Schedule maintenance for a target or its group. Checks continue without alerts. After maintenance, pending notifications wait for a fresh result. Changing the URL or profile starts a new availability series after confirmation. The history labels earlier samples and retains maintenance windows.
- Set notification recipients per service or in settings for site alerts and new targets. Bulk replacement also changes paused services and targets with notifications disabled. Removing a recipient cancels their pending attempts. A successful test means Home Assistant accepted the request. Verify receipt on the device.

### TLS and certificates

For HTTPS, ServerPulse checks the certificate chain against Python’s trusted roots, the certificate’s validity period and the hostname in the URL. If the certificate has expired, the hostname does not match or the issuer is untrusted, the connection fails with a TLS error. ServerPulse offers no verification bypass and never falls back to HTTP.

The remaining certificate lifetime in days is available only after a successful TLS handshake. Prefer HTTPS for websites. Only the web profile accepts explicitly configured HTTP URLs. Plain HTTP provides no encryption or certificate verification.

## Read the panel and build automations

Select a summary tile to filter the service list. Select it again to clear the filter. Confirmed incidents appear first. Open a row to inspect response time, address, certificate expiry, the last 100 samples and up to 50 incidents. The first result refreshes automatically. Gaps, paused periods, maintenance and uncertain site connectivity are excluded from availability.

Each target has a device with status, response time, last check, last success, a problem binary sensor and, for HTTPS, remaining certificate days. The site device provides a connectivity problem sensor and the pending notification count. For automations, select the device's **Problem** binary sensor and trigger when it turns on. Avoid duplicate alerts if built-in notifications are enabled.

For a read-only dashboard card, add `/serverpulse-card.js` as a JavaScript module in dashboard resources. Add a manual card with this configuration.

```yaml
type: custom:serverpulse-card
title: Service health
show_references: false
```

The card discovers status sensors automatically. Optionally supply an `entities` list to restrict the selection. Normal Home Assistant visibility rules apply.

## Storage, updates and recovery

New installations default to 160 MB. Choose 8–4096 MB in settings. Existing limits are retained. The capacity estimate assumes 140 bytes per sample including index overhead. Actual coverage depends on the data. At 95% usage ServerPulse rotates the oldest samples independently of the retention period. Confirming a smaller limit may discard old samples. Incidents, settings and pending notifications are protected from sample rotation.

Samples expire after 30 days by default and closed incidents after 90 days. Cleanup runs at startup and hourly. Open incidents remain. The limit covers the ServerPulse SQLite file only. Temporary files, backups and the Home Assistant recorder use additional space.

Before updating, take a Home Assistant backup containing the configuration and the database under `.storage/serverpulse.<entry>.sqlite`. While Home Assistant copies configuration, checks, notification delivery and edits pause. The panel remains readable. If the pause times out after 15 minutes, verify the backup separately. For a manual database copy, disable the integration first.

Update through the Marketplace. Restart Core if requested. To roll back, restore the matching configuration and database with the previous version. Test restoration in an isolated instance without real notification recipients. Disabling preserves data. Removing the integration deletes its local history. Remove dashboard resources and any separate local profile manually if no longer needed.

Keep local profiles, real targets, device identifiers, exports and credentials out of Git and bug reports. See [SECURITY.md](SECURITY.md).

## Development

Use Python 3.14 and Chrome. Install `requirements-dev.txt`, then run `python -m pytest -q`, `python scripts/sync_version.py --check` and `python package.py`. The ZIP in `build/` contains the integration and its [MIT license](LICENSE).
