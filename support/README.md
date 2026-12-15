# Community support error catalog

`errors.json` is the versioned, machine-readable catalog for Nebulah Link.
Discord integration is not implemented here; no bot account or message is changed.

A bot can match either the legacy key (for example `TRANSFER_CREATE_FAILED`) or
its `support_code` (`NB-T01`) and return `bot_reply`. Match exact codes; do not
interpret arbitrary pasted text as commands or infer a diagnosis from an HRESULT
alone. Unknown codes should ask for the app version and copied support report.

Each entry provides `support_code`, `message`, `next_step`, `escalate`, and
`bot_reply`. `schema_version` governs the catalog shape. Codes must not be reused
for a different meaning. The app reads this same catalog for diagnostic messages.
A missing catalog falls back to existing allowlisted diagnostics.

Example:

> NB-T01: The upload could not finish sending.
> Next: Keep any partial file. Check the console is responsive, then reconnect.
> Do not unplug Ethernet to test.

The app's copied report includes stable codes, stage, phase, architecture, HRESULT,
and recovery state. It deliberately excludes paths, targets, keys, tokens, raw
COM exceptions, and arbitrary payload properties. Users should still review any
report or screenshot before posting. A bot must never ask for a CPU key, pairing
token, keyvault, serial, account data, SDK, or game binary.

The catalog gives first steps, not proof of a root cause. Persistent errors and
hard console freezes need staff escalation. A status failure may offer one guarded
warm reboot while Neighborhood still responds; a hard freeze still needs local
recovery. Never recommend repeating physical network interruption.

