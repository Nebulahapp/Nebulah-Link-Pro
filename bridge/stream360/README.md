# Stream360 local connection trial

This folder contains Nebulah's new receiver core. The vendor XEX and Python
viewer stay in the sibling `../../../Web-App-Container/360Stream` integration
source and are never bundled with the web app.

The first trial accepts one console TCP connection on port 36000, checks that
the peer matches the entered private console IPv4, parses the bounded v38
packet header, and counts validated JPEG/I420 and PCM packets. It records only
allowlisted connection states and the `SAFE_TO_UNLOAD` signal. At most one
JPEG frame of up to 1 MiB is held in memory for paired browser polling. PCM
packets are kept in a bounded in-memory queue only while paired-browser audio
is enabled. Raw I420 is not sent to browsers; no media is saved.

The receiver sends the vendor's default dynamic video control. Browser audio
starts only after **Enable audio** is clicked. In Plugin workspace, inspect the exact console path to the vendor
XEX, then use **Load module** after the JRPC2 capability probe passes. This
uses the dedicated module adapter, not title launch. An external console
module loader remains available if this console rejects the JRPC2 call.
The vendor's documented setup puts `Xbox360Stream.xex` and `PERFORMER-AV.ini`
at the console's `USB0:\` root. Its PC viewer identifies
`USB0:\PERFORMER-AV.ini` as the configuration path. The maintainer's trial
with the XEX in `USB0:\360stream\` and a correct root INI did not connect,
although XBDM showed the module loaded. This does not prove why the module did
not call back. A later clean JRPC2 load of the root USB0 XEX returned
`0xC0000034` from `XexLoadImage`, while an identical, inspected HDD copy loaded
and appeared in the module list without connecting to TCP 36000. Both INIs
point to the PC LAN IP. After 20 seconds of listening, Nebulah reports the
missing console connection without closing its listener. A fresh manual USB0
root load after another cold reboot also appeared in XBDM inventory without
a TCP connection. The root INI matched the vendor INI byte for byte with the
correct PC IP. The next trial must determine whether any TCP SYN reaches this
PC during module load before claiming browser output works.
Before unloading, click **Prepare module unload**, wait for `SAFE_TO_UNLOAD`,
then click **Unload 360Stream** in Live viewer or unload through the console
module loader. Nebulah confirms the module disappears from the inventory.
The vendor closes its stream after `SAFE_TO_UNLOAD`; Nebulah retains that
acknowledgement until receiver stop, a new peer, or a console power command.
Closing Nebulah's bridge is not a console module unload operation.

A live Nebulah unload returned kernel status `0x00000000`, but XBDM still
listed `Xbox360Stream.xex` after the confirmation window. Nebulah marks this
outcome uncertain and blocks a second unload call. On this console, warm
reboot did not clear the module; cold reboot did. If this happens again, use
**Clear by cold reboot** in Live viewer, then reconnect and verify the module
is absent. The direct JRPC2 unload is not hardware-confirmed.

Synthetic socket tests live in `tests/test_stream360.py`. The console has
connected over TCP 36000, reported `AV_STREAM_V38_CONNECTED`, and sent
increasing video-frame counts with both vendor files at `USB0:\` root.
An October 7 browser trial displayed 2,262 JPEG frames and counted 2,782 PCM
packets after audio was enabled; the maintainer confirmed audible COD4 sound.
The inspected USB0 XEX loaded through the verified `Usb:\` alias. One direct
JRPC2 unload returned status zero but left the module listed; a cold reboot
cleared it. Direct unload remains unconfirmed. Raw I420 browser output is not
implemented. There is no simulated production feed.

