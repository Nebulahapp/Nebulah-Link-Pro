# Live view rewrite

This note locks the Stream360 receiver rewrite. The investigation record remains `docs/LIVE_VIEWER_RESEARCH.md`. Edition classification stays deferred in `docs/REPOSITORY_POLICY.md`. This note does not assign the feature to Basic or Pro.

The new receiver is a local TCP session for a console that dials this PC. It holds one JPEG for a paired browser and treats unload acknowledgement as a fact that outlives the socket. It does not load modules, write console files, or embed the vendor XEX.

## Package

New code lives in `bridge/liveview/`:

| File | Role |
| --- | --- |
| `__init__.py` | Facade only. Re-exports the public session. |
| `wire.py` | 28-byte header, codecs, and the 2 MiB cap. No socket. |
| `session.py` | Listen socket, one client, peer check, JPEG slot, disconnect cleanup. |
| `audio_clock.py` | Opt-in PCM clock: one driver, four-deep queue. |
| `unload.py` | Safe acknowledgement, `note_module_absent()`, stop. |
| `operator.py` | Peer-mismatch record and this PC's LAN IPv4 list. |

Importing `liveview`, and constructing the facade, does not open a socket. Listening starts only when the operator starts the receiver.

The package does not import `rte`, `editors`, `linkui`, `server`, or `plugin_adapter`. Loader, INI, JRPC, XBDM, and reboot logic stay outside the package. The package does not embed the vendor XEX. It does not write `PERFORMER-AV.ini` or any other console file.

`bridge/stream360/` stays on disk until `tests/test_liveview.py` passes. After that pass, `server.py` may switch its stream import to `liveview`. Until that pass, `server.py` keeps the current import.

## Protocol

The console dials the PC. The receiver listens on TCP port 36000 with backlog 1. Each frame begins with a 28-byte big-endian header. The magic is `0x48593337`. The payload cap is 2 MiB.

Codec numbers stay in the header:

- `0` text
- `1` JPEG
- `2` I420
- `3` PCM

Codec 2 stays on the wire and is discarded. It is not a preview product. Discarding it leaves the last JPEG in place.

The opening handshake is the bytes `D`, `Q`, `T`, `W`, `Z`, then `K` or `J`, then `~`, `L`, `L`, `O`. `K` means audio off. `J` means audio on. A later audio change sends only `J` or `K`. Prepare-unload sends `X`.

Recognized status texts are `AV_STREAM_V38_CONNECTED`, `AUDIO_HOOK_INSTALLED`, `STOPPING_AUDIO`, `STOPPING_WORKERS`, and `SAFE_TO_UNLOAD`.

Control bytes are copied out of the session, then written without holding the state lock.

A bind failure reports the operating-system error and the address and port that were used. The error text is the real failure. It is not a fixed sentence that always names port 36000.

## Improvements

These five changes are the point of the rewrite, in this order. An earlier item wins if a later change would weaken it.

1. **Unload honesty.** `SAFE_TO_UNLOAD` sets the safe flag. The expected TCP close leaves the flag set. A later `accept` leaves the flag set, whether that peer is rejected or becomes the new live peer. `stop` clears the flag. The bridge clears the flag by calling `note_module_absent()`. A kernel status of `0` is not an unload: the bridge must not call `note_module_absent()` for that status, and the package must not treat it as absence. There is no second `preparing_unload` flag. Prepare-unload is the `X` send plus the later status text. While a peer is still connected, ordinary `stop` is refused until `SAFE_TO_UNLOAD`. Bridge shutdown may force `stop`. A completed stop still clears the flag.

2. **Operator errors.** A peer whose address is not the expected console IPv4 is closed and recorded as a peer mismatch. That record stays visible. The listener keeps waiting. The operator surface lists this PC's LAN IPv4 addresses so the human can type one as `PC_IP` on the console. The package does not write that value anywhere. A loaded module is not evidence that frames started. Frame counts move only after accepted media.

3. **Reconnect.** A new matching peer starts a live session and does not clear the safe flag. Media from the previous peer is already gone. The new peer supplies its own frames.

4. **Audio.** Audio is off until the operator turns it on. One driver is active. The header field `capture_us` is that driver id. A new driver id replaces the active id and drops the queue. The queue holds four packets and keeps the four newest. A format change drops the queue. The browser poll reads audio that is already enabled. The poll does not enable audio.

5. **Latency.** Latency on this console is unmeasured. The rewrite adds no latency budget, frame pacing, or extra buffer to chase it.

## States

The receiver `state` field stays one of `stopped`, `listening`, `connected`, or `receiving`. Unload and failure facts are separate fields, not extra state names.

| Field | Meaning |
| --- | --- |
| `state=stopped` | The listener is closed. The safe flag is clear. |
| `state=listening` | TCP 36000 is open and no peer is connected. |
| `state=connected` or `receiving` | The expected console is the accepted peer. |
| `safe_to_unload` | `SAFE_TO_UNLOAD` is held. It stays set across the expected close and a later accept. |
| `unload_uncertain` | Set by the bridge when an unload was attempted and the module may still be listed. The receiver does not invent this from kernel status `0`. |
| `last_error` | `peer-mismatch`, `invalid-packet`, or `connection-closed`. A peer mismatch leaves the listener up. |

After the expected close, `state` returns to `listening` and `safe_to_unload` stays set. A matching reconnect can report `connected` or `receiving` and leaves the flag set. `stop` and `note_module_absent()` clear the flag. After `note_module_absent()`, an idle open listener reports `listening`.

An ordinary console disconnect clears in-memory JPEG and audio and writes no file. The safe flag decides whether that close is an acknowledged unload or only `connection-closed`.

## Removed

The new receiver drops these current behaviors:

- I420 as a product. Codec 2 is discarded and does not clear the last JPEG.
- `sendall` while the state lock is held.
- A bind error whose text always says port 36000.
- `preparing_unload` as a second flag beside the safe acknowledgement.
- Loader, INI, JRPC, XBDM, and reboot logic inside the package.

## UI

The live-viewer page keeps the console LAN IPv4 field, start, audio, prepare-unload, stop, refresh, and the JPEG preview. It also shows this PC's LAN IPv4 for the human to type as `PC_IP`.

The page drops Unload 360Stream, Open Plugins, and Clear by cold reboot. It does not call `plugins/unload` or `rte`. It does not click the Console cold-reboot button. A cold reboot, if one is ever offered for `unload-uncertain`, is a separate confirmed console power call.

The page does not say that a loaded module means frames have started.

## Acceptance

`tests/test_liveview.py` is the gate. The five checks are loopback only. They use the package facade, open a socket only inside the test, and write no capture file.

1. **Peer reject.** A connection from an address other than the expected console IPv4 is closed, recorded as a peer mismatch, and produces no frame. The listener stays up. The safe flag is unchanged.

2. **JPEG bounds.** A codec-1 payload within the 2 MiB cap, with a JPEG start and end, becomes the preview. A payload over the cap, or a codec-1 body that is not a JPEG, does not replace that preview. A following codec-2 payload does not replace it either.

3. **Safe flag.** After a loopback `SAFE_TO_UNLOAD`, the flag stays set when that peer closes, and it stays set when a later peer is accepted. `stop` clears it. `note_module_absent()` clears it. A kernel status of `0` does not clear it, because that status never calls `note_module_absent()`.

4. **Disconnect.** When the peer closes, the JPEG slot and the audio queue are empty, and the test process has written no media file.

5. **Audio opt-in.** With audio left off, PCM does not enter the browser queue, and a poll does not turn audio on. After the explicit enable, packets for the active `capture_us` driver enter a queue of at most four. A format change leaves that queue empty.

## Hardware smoke

These unit tests do not cover a real JPEG from a console, a real `SAFE_TO_UNLOAD` from the module, or a cold reboot that clears the module. Those remain hardware smoke, outside `tests/test_liveview.py`.
