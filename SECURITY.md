# Security Policy

## Reporting a vulnerability

Please **do not** report security vulnerabilities in the public issue tracker.
Instead, report vulnerabilities privately through **GitHub's private
vulnerability reporting**, which goes directly to the maintainers:

> **Report a security vulnerability** → **https://github.com/timlaing/hello_fairy_ble/security/advisories**

You can also use **GitHub Security Advisories** from the repository's
**Security** tab.

### What to include

- Description of the vulnerability
- Steps to reproduce
- Potential impact
- Suggested fix (if any)

### What happens next

- We aim to acknowledge receipt of security reports within a reasonable
  timeframe and to keep you informed as we triage.
- We will coordinate on a fix and release before the issue is publicly
  disclosed wherever possible.
- We ask that reporters allow time for a fix and release before public
  disclosure, and we will credit the reporter if they wish.

## Scope

This policy covers the `ha_hello_fairy_ble` custom integration in this
repository. It does not cover:

- Home Assistant core vulnerabilities (report to
  [Home Assistant Security](https://www.home-assistant.io/security/))
- The upstream [hello_fairy_ble](https://github.com/nzrutman/hello_fairy_ble)
  project by @nzrutman (report to that repository)
- Bluetooth stack, adapter or firmware vulnerabilities (report to your OS,
  adapter vendor or the Bluetooth SIG)
- Devices being physically accessible to someone in radio range (see below)

## Security considerations

This integration talks to Hello Fairy BLE lights and curtains locally through
Home Assistant's Bluetooth integration. There is no cloud account, no API
token and no telemetry. Key properties:

- The device's BLE GATT service does not require pairing or bonding, and the
  integration stores no long-term keys or device credentials. Anyone within
  radio range of the lights can talk to them, so treat physical/radio range as
  the trust boundary.
- Config entries store the Bluetooth address, the device profile and the
  patterns you saved in the options flow. They contain no passwords, tokens or
  encryption keys.
- Diagnostics are allowlisted: they never include Bluetooth addresses, device
  names, artwork or raw packets, and they perform no new BLE queries (only
  cached capability/status metadata). Review the JSON before attaching it to
  an issue anyway.

## Supported Versions

| Version  | Supported |
| -------- | --------- |
| Latest   | Yes       |
| < Latest | No        |

## Security tooling

This project uses automated checks to help keep the codebase secure:

- GitHub **CodeQL** analysis runs in CI ([`.github/workflows/codeql.yml`](.github/workflows/codeql.yml)).
- **SonarQube Cloud** reports security ratings and vulnerabilities
  (`sonar.projectKey=timlaing_hello_fairy_ble`).
- GitHub **Dependabot** monitors dependency and GitHub Actions updates and
  known-vulnerability advisories.
- The lint configuration runs a `detect-private-key` hook to prevent
  committing private keys.
