# RustyBox-inspired integration scope

Reference: WB2024/RustyBox, supplied archive revision
`7e46630244edfc3db823b842d5a0ec719bf25cb3` (MIT).
No upstream code or artwork is bundled in this initial UI adaptation.

## Implemented, pending acceptance

Games now combines saved console XEX discoveries and opted-in ISO/GOD layout
candidates. Explicit XEX inspection persists allowlisted execution metadata and
measured hashes. Conservative copy groups, format/copy filters, cached covers,
search, sorting and list/cover layouts work through the existing local bridge.
Trial 9 adds all-root scanning, bounded identification, saved categories/favorites,
counted filters and visible validated launch actions. Trial 10 separates physical
install items from raw files, hides auxiliary XEXs, selects package launchers and
reduces metadata reads. Later trials add recognized components, per-device views,
HDD-preferred known XEX copies, measured game-launcher deduplication, and local
trainer/title-update/mod candidate discovery. Existing shortcuts remain.
See [Games workspace](GAMES_WORKSPACE.md) for the full workflow and plugin adapter. Entries are
historical observations, not proof that a file is present. XEX size is not game
size. See [Unified library](UNIFIED_LIBRARY.md) for grouping boundaries, rollback
and hardware acceptance. The complete RustyBox feature set is not ported.

## Core adaptation queue

| Upstream feature | Nebulah status / next boundary |
| --- | --- |
| Unified library | Physical install catalogue and selected launchers; raw inventory/copy groups remain available to advanced callers; ISO/GOD parsing remains pending |
| Covers and metadata | Existing optional community lookup; IGDB not integrated |
| Duplicate and damaged copies | Measured game-launcher SHA-256 and size can collapse exact copies; known XEX filenames prefer an existing HDD path in the all-storage view. No health ranking, deletion or trust claim; Title ID alone is insufficient |
| Conversion | ISO/GOD parsing, conversion plans and tool isolation pending |
| Console transfer | Neighborhood stays serialized; FTP is a separate future adapter |
| Drive compare/mirror/tidy | Pending read-only comparison before any write plans |
| Discovery and download clients | Pending service configuration, bounded parsers and explicit destination approval |
| Browser drive access | Pending compatibility and permission design |
| Mods/trainers/updates | Read-only local file candidates by game folder and measured Title ID; plugin inspection/capability boundary implemented. Package applicability, activation and tested runtime loading remain pending |
| USB tools | Pending removable-device identification and explicit destructive-action confirmation |
| Safe writes and recovery | Existing staged uploads/holds; cleanup hardware acceptance remains open |

Upstream duplicate grouping includes title, media, disc and format. Its selection
rules target ISO/GOD collections. Do not apply its delete recommendations to XEX
shortcuts, distinct game modes or unmeasured console files.

## Debug acceptance

1. Scan a disposable game folder from Companion tools, then open Games.
2. Check locations and executable sizes; search, sort and switch List/Covers.
3. Read metadata explicitly; confirm browsing alone makes no inspection calls.
4. Confirm shortcuts still persist and launch still requires validation.
5. Test mobile layout and reconnect behavior. Keep Ethernet connected.

This scope is published for testing, not accepted as a stable release. Browser
rendering and real console acceptance for the newer library features remain pending.

