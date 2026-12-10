# Pull Request

<!-- Thank you for contributing to Hello Fairy BLE! Please fill out the template
     below to help us review your change. Every contribution is appreciated. -->

## Summary

<!-- Briefly describe the change and the problem it solves. -->

## Type of change

<!-- Check the box that applies. -->

- [ ] 🚀 Feature (`feature` / `enhancement`)
- [ ] 🐛 Bug fix (`bug` / `fix`)
- [ ] 🛠 Maintenance (`maintenance` / `dependencies`)
- [ ] 📚 Documentation (`documentation`)

## Related issues / PRs

<!-- Link any related issues or pull requests, e.g. Fixes #123. -->

## Changes

<!-- Describe the changes in detail. Keep this PR focused: each PR should be a
     single, self-contained change. If your work spans multiple distinct fixes or
     features, split them into separate PRs so each can be reviewed and merged
     independently. -->

## Documentation

<!-- Check the boxes that apply. -->

- [ ] Updated the supported devices list in `README.md` (or `SUPPORTED_DEVICES.md` when present)
- [ ] Updated `README.md` or the relevant `docs/` page
- [ ] Updated `CONTRIBUTING.md` / other docs if the change affects them

## Hardware verification (if applicable)

- Device / model:
- Firmware:
- Bluetooth adapter or ESPHome proxy:
- What was tested on the physical device:
- What was only tested with the simulated BLE layer:

## Verification

<!-- What did you do to verify the change? Ensure every box that applies is
     ticked before requesting a review. -->

- [ ] This PR is a single, self-contained change (one fix or feature only)
- [ ] The PR is editable by maintainers (`maintainer_can_modify` / "Allow edits from maintainers")
- [ ] Ran `.venv/bin/ruff check --no-cache .` and `.venv/bin/ruff format --check --no-cache .` (or `.venv/bin/prek run --all-files` once hooks are configured) — all checks pass
- [ ] Ran `.venv/bin/python -m pytest tests/ha -q` — all tests pass
- [ ] Added or updated tests for the changed behaviour
- [ ] The actions are passing without any disabled checks in my repository

---

<!-- Thanks again for your contribution! 🙌 -->
