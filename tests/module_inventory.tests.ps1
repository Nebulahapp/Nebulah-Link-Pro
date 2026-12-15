$ErrorActionPreference = 'Stop'
. "$PSScriptRoot/../bridge/telemetry.ps1"
function Assert($value,$message) { if (-not $value) { throw $message } }
class ModuleConsoleFixture {
  [object]$DebugTarget = @{Modules=@($null)}
  [System.Collections.Generic.Queue[string]]$Lines = [System.Collections.Generic.Queue[string]]::new()
  [string]$Reply = '202- multiline response follows'
  [bool]$Closed = $false
  [int]$Opened = 0
  [uint32] OpenConnection($handler) { $this.Opened++; return 7 }
  [void] CloseConnection([uint32]$connection) { $this.Closed=$true }
  [void] SendTextCommand([uint32]$connection,[string]$command,[ref]$response) {
    if ($command -ne 'modules') { throw 'Unexpected command' }
    $response.Value=$this.Reply
  }
  [void] ReceiveSocketLine([uint32]$connection,[ref]$line) { $line.Value=$this.Lines.Dequeue() }
}
$c=[ModuleConsoleFixture]::new()
$c.Lines.Enqueue('name="JRPC2.xex" base=0x12340000 size=0x1000')
$c.Lines.Enqueue('name="xbdm.xex" base=0x98760000 size=0x1000')
$c.Lines.Enqueue('.')
$r=Get-ConsoleModuleInventory $c
Assert ($r.source -eq 'xbdm' -and $r.state -eq 'observed' -and @($r.modules).Count -eq 2) 'Fallback failed'
Assert ($c.Closed) 'Connection not closed'
Assert (($r | ConvertTo-Json -Depth 4) -notmatch 'base|12340000|98760000') 'Raw fields leaked'
$c=[ModuleConsoleFixture]::new();$c.DebugTarget=@{Modules=@(@{Name='valid.xex'})}
$r=Get-ConsoleModuleInventory $c
Assert ($r.source -eq 'xdevkit' -and $c.Opened -eq 0) 'Valid COM should not use fallback'
$c=[ModuleConsoleFixture]::new();$c.Reply='400- rejected';$r=Get-ConsoleModuleInventory $c
Assert ($r.state -eq 'unavailable' -and @($r.modules).Count -eq 0 -and $c.Closed) 'Rejected command appeared successful'
$c=[ModuleConsoleFixture]::new();$c.Lines.Enqueue('base=0x12340000');$c.Lines.Enqueue('.')
$r=Get-ConsoleModuleInventory $c
Assert ($r.state -eq 'partial' -and $r.rejected -eq 1) 'Malformed row appeared successful'
$c=[ModuleConsoleFixture]::new();$c.Lines.Enqueue('name="valid.xex"')
$r=Get-ConsoleModuleInventory $c
Assert ($r.state -eq 'partial' -and @($r.modules).Count -eq 1 -and $c.Closed) 'Interrupted listing lost partial state'
$c=[ModuleConsoleFixture]::new();for($i=0;$i -lt 514;$i++){$c.Lines.Enqueue('name="valid.xex"')}
$r=Get-ConsoleModuleInventory $c
Assert ($r.state -eq 'partial' -and @($r.modules).Count -eq 512 -and $c.Closed) 'Listing limit failed'
Write-Output 'Module inventory fixtures passed (not hardware verification).'

