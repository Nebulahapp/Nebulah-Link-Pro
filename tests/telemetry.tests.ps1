$ErrorActionPreference = 'Stop'
. "$PSScriptRoot/../bridge/telemetry.ps1"
function Assert($condition, $message) { if (-not $condition) { throw $message } }
class FakeConsole {
  [int]$ConsoleType = 0
  [object]$RunningProcessInfo = @{ProgramName=''}
  [System.Collections.Generic.List[string]]$Commands = [System.Collections.Generic.List[string]]::new()
  [System.Collections.Generic.Queue[string]]$Lines = [System.Collections.Generic.Queue[string]]::new()
  [object]$DebugTarget = @{Modules=@()}
  [bool]$RejectFeatures = $false
  [bool]$FailOpen = $false
  [bool]$BadGpu = $false
  [bool]$Closed = $false
  [uint32] OpenConnection($handler) {
    if ($null -ne $handler) { throw 'Expected default handler' }
    if ($this.FailOpen) { throw 'sensitive COM error' }
    return 1
  }
  [void] CloseConnection($connection) { $this.Closed=$true }
  [void] SendTextCommand($connection, [string]$command, [ref]$response) {
    $this.Commands.Add($command)
    if ($this.RejectFeatures -and $command.StartsWith('consolefeatures')) { $response.Value='407- unknown command'; return }
    switch -Exact ($command) {
      'consolefeatures ver=2 type=15 params="A\0\A\1\1\0\"' { $response.Value='200- 3a'; break }
      'consolefeatures ver=2 type=15 params="A\0\A\1\1\1\"' { if ($this.BadGpu) { $response.Value='200- secret' } else { $response.Value='200- 0x3F' }; break }
      'consolefeatures ver=2 type=15 params="A\0\A\1\1\2\"' { $response.Value='200 38'; break }
      'consolefeatures ver=2 type=15 params="A\0\A\1\1\3\"' { $response.Value='200- 25'; break }
      'consolefeatures ver=2 type=13 params="A\0\A\0\"' { $response.Value='200- 17559'; break }
      'consolefeatures ver=2 type=16 params="A\0\A\0\"' { $response.Value='200- 415608c3'; break }
      'consolefeatures ver=2 type=17 params="A\0\A\0\"' { $response.Value='200- Trinity'; break }
      'systeminfo' {
        $response.Value='202- multiline response follows'
        $this.Lines.Enqueue('Platform=Mongrel System=Trinity')
        $this.Lines.Enqueue('BaseKrnl=2.0.7371.0 Krnl=2.0.17559.0 XDK=2.0.20353.0')
        $this.Lines.Enqueue('Serial=private')
        $this.Lines.Enqueue('.')
        break
      }
      'xbeinfo running' {
        $response.Value='202- multiline response follows'
        $this.Lines.Enqueue('timestamp=0x1 checksum=0x2')
        $this.Lines.Enqueue('name="\Device\Harddisk0\Partition1\Games\default_mp.xex"')
        $this.Lines.Enqueue('.')
        break
      }
      default { throw 'Unexpected command' }
    }
  }
  [void] ReceiveSocketLine($connection, [ref]$line) { $line.Value=$this.Lines.Dequeue() }
}
$c=[FakeConsole]::new();$s=Get-ConsoleTelemetry $c
Assert ($s.temperatures.cpu -eq 58 -and $s.temperatures.gpu -eq 63 -and $s.temperatures.edram -eq 56 -and $s.temperatures.motherboard -eq 37) 'Hex sensor decoding'
Assert ($s.kernel -eq '17559') 'Kernel must be decimal'
Assert ($s.current_title.title_id -ceq '415608C3') 'Title ID hex normalization'
Assert ($s.motherboard -eq 'Trinity' -and $s.type -eq 'Development kit') 'Board and console class must stay distinct'
Assert ($s.current_title.executable -eq '\Device\Harddisk0\Partition1\Games\default_mp.xex') 'XBDM running title fallback'
Assert ($s.telemetry_fields.executable.source -eq 'xbdm' -and $c.Lines.Count -eq 0 -and $c.Closed) 'Drain multiline and close channel'
Assert ($c.Commands.Count -eq 8) 'Only fixed status command allowlist'
$c=[FakeConsole]::new();$c.BadGpu=$true;$s=Get-ConsoleTelemetry $c
Assert ($null -eq $s.temperatures.gpu -and $s.temperatures.cpu -eq 58 -and $s.kernel -eq '17559') 'Partial failure must preserve other fields'
Assert ($s.telemetry_fields.gpu.state -eq 'INVALID_RESPONSE') 'Malformed response diagnostic'
Assert (($s | ConvertTo-Json -Depth 5) -notmatch 'secret') 'Never return raw reply'
$c=[FakeConsole]::new();$c.FailOpen=$true;$c.RunningProcessInfo=@{ProgramName='Usb2:\Apps\default.xex'};$s=Get-ConsoleTelemetry $c
Assert ($s.telemetry_fields.cpu.state -eq 'CHANNEL_FAILED') 'Channel failure diagnostic'
Assert ($s.current_title.executable -eq 'Usb2:\Apps\default.xex') 'COM title survives channel failure'
foreach ($bad in @('DEBUG','200- error=secret','400- unsupported','201- 3a',"200- 3a`nsecret")) {
  # Parser tested through a minimal object exposing a script method.
  $obj=[pscustomobject]@{Reply=$bad}
  $obj | Add-Member ScriptMethod SendTextCommand { param($id,$cmd,$reply) $reply.Value=$this.Reply }
  $failed=$false
  try { $value=Read-TelemetryReply $obj 1 'test'; [void](Convert-TelemetryNumber $value 16) } catch { $failed=$true }
  Assert $failed 'Reject malformed status/number'
}
Write-Output 'Telemetry fixture checks passed (no hardware claims).'

$c=[FakeConsole]::new();$c.RejectFeatures=$true;$c.DebugTarget=@{Modules=@(@{Name='xrpc.xex'},@{Name='private.xex'})};$s=Get-ConsoleTelemetry $c
Assert ($s.kernel -eq '2.0.17559.0' -and $s.motherboard -eq 'Trinity') 'XRPC-only XBDM fallback'
Assert ($s.telemetry_fields.kernel.source -eq 'xbdm' -and $s.telemetry_fields.cpu.state -eq 'COMMAND_REJECTED') 'Fallback source and sensor reason'
Assert ($s.plugin_support.jrpc -eq 'rejected' -and $s.plugin_support.observed.Count -eq 1 -and $s.plugin_support.observed[0] -eq 'xrpc.xex') 'Known module projection'
Assert (($s | ConvertTo-Json -Depth 5) -notmatch 'private') 'No raw systeminfo/module inventory leak'
$c=[FakeConsole]::new();$c.DebugTarget=@{Modules=@(@{Name='JRPC2.xex'},@{Name='XRPC.xex'})};$s=Get-ConsoleTelemetry $c
Assert ($s.plugin_support.jrpc -eq 'responding' -and $s.plugin_support.observed.Count -eq 2) 'Coexisting plugins do not disable JRPC2'
$c=[FakeConsole]::new();$c.DebugTarget=@{Modules=@(@{Name='RPC.xex'},@{Name='private.xex'})};$s=Get-ConsoleTelemetry $c
Assert ($s.plugin_support.observed.Count -eq 1 -and $s.plugin_support.observed[0] -eq 'rpc.xex') 'RPC module is projected without exposing unrelated modules'
$c=[FakeConsole]::new();$c.RejectFeatures=$true;$c.DebugTarget=@{Modules=@(@{Name='JRPC2.xex'})};$s=Get-ConsoleTelemetry $c
Assert ($s.plugin_support.jrpc -eq 'rejected') 'Loaded JRPC2 is not evidence of responding handler'
Write-Output 'JRPC2 / XRPC compatibility fixtures passed.'
$roots = @(Convert-ConsoleDrives 'Hdd:\;Usb0:\;Flash:\;')
Assert ($roots.Count -eq 3 -and $roots[0] -eq 'Hdd:\' -and $roots[1] -eq 'Usb0:\') 'Split actual XDevkit BSTR drives'
$roots = @(Convert-ConsoleDrives @('CustomDisk:', 'USB4', 'usB4:\', 'Bad:\folder', '..', ''))
Assert ($roots.Count -eq 2 -and $roots[0] -eq 'CustomDisk:\') 'Drive validation and deduplication'
Assert (@(Convert-ConsoleDrives '').Count -eq 0) 'Empty roots must not become a drive'
Write-Output 'Neighborhood drive BSTR fixtures passed.'

function New-StorageFixture([string]$drives, [string[]]$lines) {
  $fixture=[pscustomobject]@{ Drives=$drives; Lines=[Collections.Generic.Queue[string]]::new(); Commands=@(); Closed=$false }
  foreach($line in $lines){$fixture.Lines.Enqueue($line)}
  $fixture | Add-Member ScriptMethod OpenConnection {param($handler) return 9}
  $fixture | Add-Member ScriptMethod CloseConnection {param($id) $this.Closed=$true}
  $fixture | Add-Member ScriptMethod SendTextCommand {param($id,$command,$reply) $this.Commands+= $command; $reply.Value='202- multiline response follows'}
  $fixture | Add-Member ScriptMethod ReceiveSocketLine {param($id,$line) $line.Value=$this.Lines.Dequeue()}
  return $fixture
}
$c=New-StorageFixture 'Usb4:\;' @();$s=Get-ConsoleStorage $c
Assert ($s.source -eq 'xdevkit' -and $s.drives[0] -eq 'Usb4:\' -and $c.Commands.Count -eq 0) 'Prefer real COM discovery'
$c=New-StorageFixture '' @('drivename="Hdd"','drivename="Usb3:"','.');$s=Get-ConsoleStorage $c
Assert ($s.source -eq 'xbdm' -and $s.drives.Count -eq 2 -and $s.drives[1] -eq 'Usb3:\') 'XBDM roots parsed and normalized'
Assert ($c.Commands.Count -eq 1 -and $c.Commands[0] -eq 'drivelist' -and $c.Closed -and $c.Lines.Count -eq 0) 'Read-only fallback drains reply and closes channel'
$c=New-StorageFixture '' @('drivename="Hdd"','drivename="../private"','.');$s=Get-ConsoleStorage $c
Assert ($s.state -eq 'FAILED' -and $s.drives.Count -eq 0 -and $c.Closed) 'Malformed fallback cannot grant roots'
$c=New-StorageFixture '' @('.');$s=Get-ConsoleStorage $c
Assert ($s.state -eq 'EMPTY' -and $s.drives.Count -eq 0) 'Never invent HDD or USB when none returned'
Write-Output 'Storage fallback fixtures passed (no hardware claims).'
$c=New-StorageFixture 'Hdd:\;Usb3:\' @()
$c | Add-Member ScriptMethod DirectoryExists {param($root) return $root -eq 'Usb3:\'}
$s=Find-AccessibleConsoleStorage $c
Assert ($s.drives.Count -eq 1 -and $s.drives[0] -eq 'Usb3:\') 'Only accessible discovered roots enter active inventory'
Assert ($s.storage.checked -eq 2 -and $s.storage.unavailable -eq 1) 'Report inaccessible candidates without inventing roots'
$c=New-StorageFixture 'Hdd:\' @()
$c | Add-Member ScriptMethod DirectoryExists {param($root) throw 'private exception'}
$s=Find-AccessibleConsoleStorage $c
Assert ($s.drives.Count -eq 0 -and $s.storage.state -eq 'INACCESSIBLE') 'Failed access probes never become available drives'
Assert (($s | ConvertTo-Json -Depth 4) -notmatch 'private') 'No raw probe exceptions in storage output'

