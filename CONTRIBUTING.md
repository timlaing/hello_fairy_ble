# Contributing to Hello Fairy BLE

Thanks for your interest in improving the Hello Fairy Bluetooth integration for Home
Assistant. Bug reports, compatibility reports and pull requests are all welcome.

This integration controls Hello Fairy BLE string lights and curtains locally. It was
originally created by [@nzrutman](https://github.com/nzrutman) as
[hello_fairy_ble](https://github.com/nzrutman/hello_fairy_ble); the protocol
reverse-engineering comes from that project, and this fork continues it.

## Reporting a bug or requesting device support

- Use the [issue templates](.github/ISSUE_TEMPLATE) rather than a blank issue.
- Include the integration version, Home Assistant version, device model and firmware.
- Attach **Download diagnostics** output from the device page whenever you can. The file
  is allowlisted (no device addresses, names or artwork), with one exception: virtual
  group entries list their members' Bluetooth addresses. Review the file and redact the
  group member addresses before posting.
- For behaviour problems, enable debug logging and include the relevant lines:
  ```yaml
  logger:
    logs:
      custom_components.ha_hello_fairy_ble: debug
  ```
- For compatibility reports, say what worked and what did not on the physical lights, and
  which Bluetooth adapter or ESPHome proxy you used. BLE behaviour differs between
  adapters and between direct connections and proxies.

## Development setup

The integration targets **Python 3.14** and **Home Assistant 2026.12 or newer**.

1. Clone the repository.
2. Create and activate a virtual environment:
   ```sh
   python3 -m venv .venv
   . .venv/bin/activate
   ```
3. Install the development dependencies:
   ```sh
   pip install -r requirements-dev.txt
   ```
   `requirements-dev.txt` is the single source for every dev/test dependency, including
   the Home Assistant Bluetooth/USB/network/frontend component requirements (e.g.
   `bleak`) that the tests import. Bump those pins together with
   `pytest-homeassistant-custom-component`.
4. Copy (or symlink) `custom_components/ha_hello_fairy_ble` into your Home Assistant
   `config/custom_components/` directory and restart Home Assistant to test on real hardware.

## Running checks

Run these before opening a pull request:

```sh
# Lint and format
.venv/bin/ruff check --no-cache .
.venv/bin/ruff format --check --no-cache .

# Tests (HA fixtures; BLE radio I/O is simulated)
.venv/bin/python -m pytest tests -q
```

Or run all configured hooks through prek (install uv first, e.g. `brew install uv`; the pytest hook runs as `uv run --with .[dev] …`, in an ephemeral uv environment resolved from `requirements-dev.txt` via the dynamic link in `pyproject.toml`, while ruff and yamllint use their upstream hook repos):

```sh
.venv/bin/prek run --all-files
```

All hooks and tests must pass. `ruff` is configured in `pyproject.toml` (line length 100,
target Python 3.14).

## Code layout

| Path                                    | Content                                                               |
| --------------------------------------- | --------------------------------------------------------------------- |
| `custom_components/ha_hello_fairy_ble/` | The integration: BLE API, coordinator, entities, protocols, services  |
| `tests/`                                | Home Assistant backed tests (`pytest-homeassistant-custom-component`) |
| `docs/`                                 | Protocol notes and curtain controls documentation                     |
| `scripts/`                              | Repository maintenance scripts                                        |

Keep hardware-independent logic in small modules (for example `curtain_protocol.py`,
`pixel_protocol.py`, `rendering.py`) so it can be tested without a radio, and add tests in
`tests/` for every behaviour change.

## Pull request process

1. Fork the repository and create a branch from `main`
   (`git checkout -b feature/my-change`).
2. Make one focused change per pull request. Do not reformat unrelated files.
3. Run the checks above (`ruff check`, `ruff format --check` and `pytest tests -q`).
4. Open the pull request and fill in the template, including what you verified and on
   which hardware.
5. Keep the branch editable by maintainers ("Allow edits from maintainers").

Pull requests that change device behaviour should say what was tested on a physical
device and what was only tested against the simulated BLE layer.
