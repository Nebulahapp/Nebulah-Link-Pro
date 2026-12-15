# 360Stream live-viewer investigation

Status: local Stream360 connection and JPEG preview trial for Nebulah Link,
2026-10-06. The user loaded the module on their console; Nebulah did not
install, launch, or publish it. The integration source is
the sibling `../Web-App-Container/360Stream` folder. The container is not a
browser file catalog or a replacement for console-download destinations.

## What is confirmed

The 360Stream beta author describes a console `Xbox360Stream.xex`, a
`PERFORMER-AV.ini` containing the PC's LAN IP, and a Python viewer on the PC.
The claimed output is live game video and audio over the local network, with
per-game resolution/FPS/quality settings and recording. The author says to load
the XEX as a module while in a game and to use the viewer's prepare-unload step
before unloading or switching games; skipping that step may crash the console.

Source: https://www.reddit.com/r/360hacks/comments/1vpg5jj/360stream_beta_release/

The local copy includes `PC/PC-PERFORMER-AV-v38.py`, `PC/README.txt`,
`360stream/Xbox360Stream.xex`, and `360stream/PERFORMER-AV.ini`. The vendor
instructions place the latter two files at the console's `USB0:\` root;
loading the XEX from HDD does not move its INI lookup. There is no license file in
that package. The Python source makes the receiver protocol inspectable, but
redistribution terms and browser compatibility remain unestablished. Claims
about frame rate and latency are author-reported, not measurements on
Nebulah's test console.

Actual-byte SHA-256 of the local source artifacts, for change detection only:

| File | Size | SHA-256 |
| --- | ---: | --- |
| `360stream/Xbox360Stream.xex` | 61,440 bytes | `f9ca633356554a0d5f8c2fd5a027ca075d5ac6db91dae6fc5b3c4527c59374fb` |
| `PC/PC-PERFORMER-AV-v38.py` | 95,076 bytes | `7be4cf4c559b698480d5192591cf97463e89e88dbb1d6efe02bcef41a937a48b` |

These hashes identify the local bytes; they do not mark either artifact safe or
reviewed. The INI has a `PC_IP` key; its local value was not recorded.

## Local protocol observations

The Python viewer binds all PC interfaces on TCP port 36000 and accepts one
console connection. Its 28-byte big-endian header has magic `0x48593337`,
codec, mode, dimensions, quality, payload size, frame number and timing fields.
The source caps payloads at 2 MiB. Codec 1 carries JPEG frames, codec 2 raw
I420 frames, codec 3 stereo PCM audio, and codec 0 text status. The unload
control sends `X` and waits for `SAFE_TO_UNLOAD` before an external module
loader unloads the XEX. The viewer also sends image/audio settings to the XEX.

An integrated receiver must validate source peer, header, dimensions, payload
size and JPEG bytes before exposing frames to paired browsers. The vendor
viewer has no visible peer authentication and binds `0.0.0.0`; Nebulah's HTTP
pairing does not protect that independent TCP listener. The viewer's Tkinter
script starts its GUI on import, so it should not be imported into the bridge.

## Fit with this repository

The app already has a local Windows PC bridge and authenticated phone access.
A live viewer would need the PC to receive console media and relay it to the
paired browser on the local network. The existing Neighborhood bridge does not
offer a live media stream. Its current debug-target use returns allowlisted
module names; it is not a video transport.

360Stream is a console module. It must never be sent through Nebulah's normal
title-launch ticket, which rejects plugins and would replace the running game.
Any integrated load/unload control belongs behind the explicit capability-gated
plugin adapter, with a verified module path and a safe unload procedure.

The beta's viewer has a debug/console tab for stream controls. That is not
evidence of a general memory debugger. A separate read-only debugging panel
could use existing process/module and telemetry observations. Arbitrary memory
reads, writes, breakpoints, and raw debug commands are outside this viewer
investigation.

The local receiver lives in `bridge/stream360`. It accepts a peer-limited TCP
connection, counts validated packets, handles prepare-unload acknowledgement,
and holds one bounded JPEG frame for paired browser polling. With both vendor
files at `USB0:\` root, the test console connected and reported
`AV_STREAM_V38_CONNECTED`; the UI showed increasing video-frame counts. The
earlier subfolder-XEX trial did not connect, although XBDM showed it loaded.
The cause of that subfolder failure is not proven. Browser picture, latency,
safe unload, and reconnect remain unverified on hardware.

## Next local trial

1. Capture TCP 36000 traffic during a fresh manual USB0 root module load.
   No SYN suggests console-side initialization or network failure; a SYN from
   another address suggests a peer-address mismatch; a SYN from the expected
   console IP calls for PC listener/firewall investigation. Cold reboot first
   to clear the currently listed module; do not duplicate-load it.
2. Once console packets arrive, complete the paired-browser JPEG preview trial on desktop and phone.
   Measure displayed frame rate, latency, and PC/console load.
3. Test prepare-unload until `SAFE_TO_UNLOAD`, module unload, and reconnect
   after a game restart. Keep the stream on the LAN and out of status logs or
   saved telemetry. Raw I420 and PCM browser output need separate work.

An independent fallback is periodic XBDM screenshots. That can provide a
low-rate visual inspection view, but no game audio or 360Stream-like latency.
An XDK `xbmovie.exe` wrapper targets XDK video capture rather than this local
browser relay, so it is not a drop-in 360Stream replacement.
The sibling `../Web-App-Container/RustyBox-main` source has game metadata
screenshots and videos; no live Xbox video receiver was found in its `src`
tree. It does not supply this transport.

References:

- https://github.com/XeCrippy/py-xbdm (screenshot support in an XBDM client)
- https://github.com/squk/xbmovieGUI (XDK capture wrapper)
## Module control trial

The installed console reports JRPC2. A read-only `consolefeatures` export probe
resolves `XexLoadImage` and `XexUnloadImage` on this console. Nebulah now gates
module load/unload on that probe, actual console-file inspection and a matching
SHA-256 supplied by the UI. It confirms load/unload using a fresh module list.
`Xbox360Stream.xex` has the DLL/plugin flag without the title-process flag, so
the plugin inspector accepts that layout while title inspection rejects it.

The protocol encoding follows the original [JRPC client source](https://github.com/XboxChef/JRPC/blob/master/JRPC_Client/JRPC.cs).
The independent [ModuleLoader source](https://github.com/ClementDreptin/ModuleLoader/blob/main/src/Modules.c)
calls the same Xbox kernel exports, but its unload path changes the module load
count in console memory first. Nebulah does not perform that memory write. If
`XexUnloadImage` leaves the module loaded, Nebulah reports failure and the
console module loader remains the fallback. The test console did load the
inspected HDD copy through JRPC2, but it sent no Stream360 TCP connection.
The identical bytes at `USB0:\Xbox360Stream.xex` returned kernel status
`0xC0000034` (`STATUS_OBJECT_NAME_NOT_FOUND`) from `XexLoadImage`, although
Neighborhood inspected that file. This points to path resolution, but another
required object might also be missing. Both console INI copies point to the
PC's current LAN IP; the PC listener is bound on TCP 36000. Live viewer now
reports a prolonged wait after 20 seconds while staying ready for a connection.
JPEG browser output and safe unload still require hardware proof.

After another cold reboot, the maintainer manually loaded the inspected USB0
root XEX through the stealth service's console module loader while the same
Black Ops II multiplayer title ran. XBDM listed the module, but Nebulah's TCP
36000 listener saw no connection and counted zero frames. The USB0 XEX still
matched the vendor SHA-256, and `USB0:\PERFORMER-AV.ini` matched the local vendor
INI byte for byte with the correct PC IP. Windows had one listening socket on
TCP 36000 and enabled Python inbound allow rules. The failure occurs before
Nebulah parses any stream packet; the exact console-side cause is unknown.
A loaded-module listing alone does not prove the streaming code started.

## Loader comparison and local path change

The local `../Web-App-Container/RustyBox-main` and the neighboring Dash/website
projects contain library classification and DashLaunch configuration references,
but no reusable hot-load implementation. The container's `360Stream` source is
the stream receiver and console XEX, not a general module loader.

The [PC ModuleLoader](https://github.com/ClementDreptin/ModuleLoader) uses
XDRPC, requires `XDRPC.xex` on RGH/JTAG, and calls the same kernel
`XexLoadImage` export and flags as Nebulah. Adding it would introduce another
console dependency without explaining the observed USB-only failure. The
[on-console X360PluginManager](https://github.com/ClementDreptin/X360PluginManager)
loads from `hdd:` or `usb:` on a system thread. Nebulah's JRPC command already
requests a system thread, per the [JRPC client source](https://github.com/XboxChef/JRPC/blob/master/JRPC_Client/JRPC.cs).
The useful difference is the console-facing `usb:` name. DashLaunch/`launch.ini`
is a boot-time plugin path, not a hot-load substitute; changing slots would
require separate backup and recovery handling.

Read-only Neighborhood checks on this console found `Usb:\Xbox360Stream.xex`
and measured the same 61,440 bytes and SHA-256 as the selected
`USB0:\Xbox360Stream.xex` (`f9ca633356554a0d5f8c2fd5a027ca075d5ac6db91dae6fc5b3c4527c59374fb`).
That proves matching contents, not that every USB root or path namespace is
interchangeable. Nebulah now considers `Usb:` only for a selected `Usb0:` path:
it verifies the alias's size and full SHA-256 against the freshly inspected
selected file immediately before the JRPC call. If unavailable or different,
the selected path is used. The response and safe diagnostic report which path
mode was used. No retry follows an ambiguous load result. This change has
fixture coverage but **has not yet passed a fresh hardware load trial**.

The next trial must start with a read-only module inventory. If the name is
still listed, do not load it again. Once it is absent, inspect the exact USB0
file, load once from Plugins, record `Module path mode`, kernel module status,
inventory, and whether the receiver gets a TCP connection. Even a successful
module listing would leave the separate zero-frame stream problem open.

## October 7 receiver and unload observation

The local browser displayed live JPEG output while the receiver counted more than 9,000 video frames. The user confirmed 360Stream works. A later read showed `SAFE_TO_UNLOAD` as the last console message and the TCP peer disconnected, while XBDM still listed `Xbox360Stream.xex`. The vendor PC receiver explicitly treats a disconnect after that acknowledgement as expected. Nebulah had cleared its safe flag on every disconnect, which disabled its Unload control before the user could act.

The receiver now retains that acknowledgement through the expected disconnect. Unload remains gated by the same connected console IP and JRPC2 capability; stopping the receiver or accepting a new peer clears the flag. Socket and browser tests cover those transitions. A live Nebulah unload after this change remains untested because the bridge restart lost the previous receiver's in-memory acknowledgement. The currently listed module must be unloaded through the console loader or cleared by a console restart before a fresh end-to-end trial.

