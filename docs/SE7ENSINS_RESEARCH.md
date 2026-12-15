# Se7enSins Xbox 360 Tools research

Reviewed October 7, 2026. This pass covers the [Xbox 360 Tools forum](https://www.se7ensins.com/forums/forums/xbox-360-tools.207/) landing page and selected threads, not all 54 pages. It is a lead source, not a trusted artifact registry. Search snapshots returned by the research tool were 1.7–2.5 years old; current download and compatibility claims require separate checks. No binary was downloaded, executed, bundled or marked reviewed. Precise access states remain in the maintainer's ignored local file `.local/research/SE7ENSINS_UNAVAILABLE_DOWNLOADS.txt`.

## Ideas that fit Nebulah Link

1. **Title-aware RTE recipes.** The forum lists title-specific tools such as [BO2 Remote Recovery](https://www.se7ensins.com/forums/threads/bo2-remote-recovery-tool-jtag-rgh.1837764/), Crackdown console commands, and Forza/Resident Evil editors. Nebulah's first RTE slice now reads only 4–32 bytes of the active title module. Future recipes should bind Title ID, exact game version, module, address range and expected original bytes. The UI should preview every proposed change, reject a version mismatch, and allow a reversible one-session change only after hardware testing. Forum names and screenshots are research leads, not verified offsets.
2. **Save and package workbench.** Forza Studio, Too Human Save Editor and other listed save tools suggest a copy-first workflow: download a save, inspect its container and Title ID, create a backup, edit a local copy, then re-upload only after a read-back check. This belongs beside File transfer. Profile or account fields need a separate authorization and data-handling design.
3. **Live activity sharing.** The forum's [Discord Rich Presence bot](https://www.se7ensins.com/forums/threads/discord-rich-presence-bot-for-jtag-rgh-and-xbox-one.1829355/) suggests an opt-in PC-side activity card using Nebulah's existing running-title status. Any Discord connection would require its own consent and supported API; the console bridge should keep working when it is disabled.
4. **Tool discovery with evidence.** A searchable catalogue can record a tool's claimed platform, purpose, source, current link state, license, measured SHA-256, review status and hardware result. It should never infer safety from a forum post, VirusTotal link or checksum alone. Downloads and installation must remain separate from discovery.
5. **Local automation recipes.** The forum also lists console command and package installer tools. Nebulah can compose its existing inspected launch, transfer, module and console-control operations into explicit, reviewable steps with stop-on-error behavior. No arbitrary XBDM command box is needed.

## Leads to keep outside automatic console changes

[Custom boot animation work](https://www.se7ensins.com/forums/threads/xbox-360-custom-boot-animations-tutorial-without-fakeanim.1838814/) involves NAND patching and is better represented as documentation than a one-click Nebulah action. [Stasis](https://www.se7ensins.com/forums/threads/stasis-xbox-api-tool.1830021/) describes account/party manipulation and token capture; those features do not fit this repository's local Neighborhood bridge or its rule against collecting private account identifiers. Third-party cracked binaries and spoofing tools are not candidates for automatic ingestion.

## Suggested order

1. Finish browser and phone hardware trials for the read-only RTE workspace.
2. Add Title ID and version-aware bookmarks with a strict local import format; keep reads bounded.
3. Add copy-first save inspection and backups.
4. Prototype one documented, reversible title-specific recipe against a disposable offline session.
5. Add optional activity sharing and a reviewed tool catalogue after data and artifact review.

