$ErrorActionPreference = 'Stop'
Add-Type -Path "$PSScriptRoot/../bridge/ComDispatch.cs"
. "$PSScriptRoot/../bridge/telemetry.ps1"
Add-Type -TypeDefinition @'
using System;
public class DispatchFixture {
    public uint ConnectTimeout { get; set; }
    public uint ConversationTimeout { get; set; }
    public string Drives { get { return "Hdd:\\;Usb0:\\"; } }
    public int ConsoleType { get { return 0; } }
    public ProcessFixture RunningProcessInfo { get { return new ProcessFixture { ProgramName="Usb0:\\test.xex" }; } }
    public DebugFixture DebugTarget { get { return new DebugFixture(); } }
    public bool Closed;
    public bool Received;
    public bool Launched;
    public bool FailFileObject;
    public int FileObjectCalls;
    public string FileName="test.xex";
    public uint OpenConnection(string handler) { if (handler != null) throw new Exception(); return 17; }
    public void CloseConnection(uint connection) { Closed=connection==17; }
    public void SendTextCommand(uint connection, string command, out string response) {
        if(connection!=17) throw new Exception();
        if(command.Contains("type=13 ")) response="200- 17559";
        else if(command.Contains("type=17 ")) response="200- Trinity";
        else if(command.Contains("type=16 ")) response="200- 415608C3";
        else if(command.Contains("type=15 ")) response="200- 3a";
        else throw new Exception("Unexpected command");
    }
    public void ReceiveSocketLine(uint connection, out string line) { line="."; }
    public FilesFixture DirectoryFiles(string path) { return new FilesFixture { FileName=FileName }; }
    public FileFixture GetFileObject(string path) { FileObjectCalls++; if(FailFileObject) throw new Exception("file object unavailable"); return new FileFixture { FileName=FileName }; }
    public void ReceiveFile(string local, string remote) { Received=local=="local" && remote=="remote"; }
    public void Reboot(string path,string directory,string args,uint flags) { Launched=path=="file" && directory=="dir" && args=="" && flags==0; }
}
public class ProcessFixture { public string ProgramName; }
public class DebugFixture { public ModulesFixture Modules { get { return new ModulesFixture(); } } }
public class ModulesFixture { public int Count { get { return 1; } } public ModuleFixture this[int index] { get { return new ModuleFixture(); } } }
public class ModuleFixture { public ModuleRecord ModuleInfo { get { return new ModuleRecord { Name="JRPC2.xex" }; } } }
public class ModuleRecord { public string Name; public string FullName="private"; }
public class FilesFixture { public string FileName="test.xex"; public int Count { get { return 1; } } public FileFixture this[int index] { get { return new FileFixture { FileName=FileName }; } } }
public class FileFixture {
    public string FileName="test.xex";
    public string Name { get { return FileName; } }
    public bool IsDirectory { get { return false; } }
    public long Size { get { return 1024; } }
}
'@
function Assert($condition,$message) { if(-not $condition){throw $message} }
$native=[DispatchFixture]::new();$console=[Nebulah.ConsoleDispatch]::new($native)
$console.ConnectTimeout=2000
Assert ($native.ConnectTimeout -eq 2000) 'Explicit setter'
$status=Get-ConsoleTelemetry $console
Assert ($status.temperatures.cpu -eq 58 -and $status.kernel -eq '17559') 'Dispatch telemetry with out-string marshalling'
Assert ($status.current_title.executable -eq 'Usb0:\test.xex') 'Process struct field projection'
Assert ($status.plugin_support.observed[0] -eq 'jrpc2.xex') 'Nested interface/indexer projection'
Assert ($native.Closed) 'Connection cleanup'
Assert (@(Convert-ConsoleDrives $console.Drives).Count -eq 2) 'Drive getter projection'
$line='';$console.ReceiveSocketLine(17,[ref]$line)
Assert ($line -eq '.') 'Socket out-string copyback'
$files=$console.DirectoryFiles('Usb0:\')
Assert ($files.Length -eq 1 -and $files[0].Size -eq 1024 -and -not $files[0].IsDirectory) 'File list projection'
Assert ($console.GetFileObject('Usb0:\test.xex').Name -eq 'test.xex') 'File object projection'
$native.FailFileObject=$true
$native.FileObjectCalls=0
Assert ($console.GetDownloadFileInfo('Usb0:\test.xex').Size -eq 1024) 'Download metadata reads exact directory entry'
$native.FileName='Screenshot 2025-10-11 at 3.38.24 PM.pdf'
Assert ($console.GetDownloadFileInfo('Hdd:\Screenshot 2025-10-11 at 3.38.24 PM.pdf').Name -eq $native.FileName) 'Download metadata accepts root-level screenshot PDF filename'
$native.FileName='Screenshot 2025-10-11 at 3.38.24' + [char]0xA0 + 'PM.pdf'
Assert ($console.GetDownloadFileInfo('Hdd:\' + $native.FileName).Name -eq $native.FileName) 'Download metadata preserves nonbreaking space in exact listing match'
Assert ($native.FileObjectCalls -eq 0) 'Listed files do not require the failing file-object lookup'
$wrongFileAccepted=$false
try { [void]$console.GetDownloadFileInfo('Usb0:\missing.bin');$wrongFileAccepted=$true } catch {}
Assert (-not $wrongFileAccepted) 'Download metadata never selects another file'
$native.FailFileObject=$false
$console.ReceiveFile('local','remote');$console.Reboot('file','dir','',0)
Assert ($native.Received -and $native.Launched) 'Preserve existing transfer and launch argument order'
Write-Output 'Dispatch managed-fixture tests passed; Windows COM acceptance remains pending.'

Assert ([Nebulah.Dispatch]::MemberName($true,'OpenConnection',110) -eq '[DispID=110]') 'COM invocation must bypass name lookup'
Assert ([Nebulah.Dispatch]::MemberName($true,'Drives',120) -eq '[DispID=120]') 'COM property must bypass name lookup'
Assert ([Nebulah.Dispatch]::MemberName($false,'OpenConnection',110) -eq 'OpenConnection') 'Managed fixture reflection stays separate'
Assert (($status | ConvertTo-Json -Depth 5) -notmatch 'private') 'ModuleInfo private fields are excluded'

# Validate the compiled interop contract: a partial interface MUST dispatch,
# never pretend to contain the complete native vtable.
$contract=[Nebulah.IConsoleAutomation]
Assert ($contract.IsImport -and $contract.GUID.ToString() -eq '75dd80a9-5a33-42d4-8a39-ab07c9b17cc3') 'Explicit console IID'
$kind=$contract.GetCustomAttributes([Runtime.InteropServices.InterfaceTypeAttribute],$false)[0].Value
Assert ($kind -eq [Runtime.InteropServices.ComInterfaceType]::InterfaceIsIDispatch) 'Partial contract must use dispatch'
$ids=@{ConnectTimeout=21;ConversationTimeout=22;Drives=120;ConsoleType=170;RunningProcessInfo=102;DebugTarget=51;OpenConnection=110;CloseConnection=111;SendTextCommand=112;ReceiveSocketLine=113;DirectoryFiles=127;GetFileObject=140;ReceiveFile=131;Reboot=100}
foreach($name in $ids.Keys){
  $member=$contract.GetMember($name)[0]
  Assert ($member.GetCustomAttributes([Runtime.InteropServices.DispIdAttribute],$false)[0].Value -eq $ids[$name]) ('Interop member ID: '+$name)
}
foreach($name in @('SendTextCommand','ReceiveSocketLine')){
  $parameter=$contract.GetMethod($name).GetParameters()[-1]
  Assert ($parameter.IsOut -and $parameter.ParameterType.IsByRef) ('Output string: '+$name)
  Assert ($parameter.GetCustomAttributes([Runtime.InteropServices.MarshalAsAttribute],$false)[0].Value -eq [Runtime.InteropServices.UnmanagedType]::BStr) ('Output marshalling: '+$name)
}
Write-Output 'Compiled console dispatch contract passed; Windows COM acceptance remains pending.'
foreach($pair in @(@('SendFile',130),@('ReadFileBytes',132),@('RenameFile',141))){
  $member=$contract.GetMethod($pair[0])
  Assert ($member.GetCustomAttributes([Runtime.InteropServices.DispIdAttribute],$false)[0].Value -eq $pair[1]) ('Transfer dispatch ID: '+$pair[0])
}

. "$PSScriptRoot/../bridge/module_runtime.ps1"
$script:modulePoll=0
function Get-ModuleNames($Console) {
  $script:modulePoll++
  if ($script:modulePoll -lt 3) { return @() }
  return @('late.xex')
}
Assert (Wait-ModuleCount $null 'late.xex' 1) 'Delayed XBDM inventory confirms module load'
Assert ($script:modulePoll -eq 3) 'Delayed load inventory uses bounded reads'
Write-Output 'Module inventory settling test passed.'

$script:notificationCommand=''
function Get-ModuleNames($Console) { return @('JRPC2.xex') }
function Invoke-JrpcReply($Console, [string]$Command) { $script:notificationCommand=$Command; return '' }
$sent=Send-ConsoleNotification $null 'Nebulah Link test' 14
Assert ($sent.accepted -and $script:notificationCommand -match '^consolefeatures ver=2 type=12 params=') 'JRPC2 notification is sent through fixed consolefeatures operation'
Assert ($script:notificationCommand.Contains('4E6562756C6168204C696E6B2074657374')) 'Notification text is hex encoded'
Assert ($script:notificationCommand.Contains('\1\14')) 'Notification icon type is passed to JRPC2'
$award=Send-ConsoleNotification $null 'Nebulah award' 60
Assert ($award.accepted -and $script:notificationCommand.Contains('\1\60')) 'Extended notification icon type is accepted'
$invalidAccepted=$false
try { [void](Send-ConsoleNotification $null "bad`ntext");$invalidAccepted=$true } catch {}
Assert (-not $invalidAccepted) 'Notification rejects control characters before dispatch'
Write-Output 'JRPC2 notification command fixture passed.'

Add-Type -TypeDefinition @'
using System;
using System.IO;
public class ModulePathFixture {
    public byte[] Original;
    public byte[] Alias;
    public bool AliasPresent = true;
    public int AliasReads;
    public ModuleFileFixture GetFileObject(string path) {
        if (path.StartsWith("Usb:", StringComparison.OrdinalIgnoreCase)) {
            if (!AliasPresent) throw new Exception("alias absent");
            return new ModuleFileFixture { Size=Alias.Length };
        }
        return new ModuleFileFixture { Size=Original.Length };
    }
    public void ReceiveFile(string local, string remote) {
        if (!remote.StartsWith("Usb:", StringComparison.OrdinalIgnoreCase)) throw new Exception("wrong alias");
        AliasReads++;
        File.WriteAllBytes(local, Alias);
    }
}
public class ModuleFileFixture { public bool IsDirectory = false; public long Size; }
'@
$pathFixture = [ModulePathFixture]::new()
$pathFixture.Original = [Text.Encoding]::ASCII.GetBytes('XEX2-verified-module-fixture-content')
$pathFixture.Alias = $pathFixture.Original
$hash = [BitConverter]::ToString(([Security.Cryptography.SHA256]::Create()).ComputeHash($pathFixture.Original)).Replace('-','').ToLowerInvariant()
$script:modulePathMode = 'selected-path'
Assert ((Resolve-ModuleLoadPath $pathFixture 'Usb0:\Plugin.xex' $hash $pathFixture.Original.Length) -eq 'Usb:\Plugin.xex') 'USB alias is selected only after a full digest match'
Assert ($script:modulePathMode -eq 'verified-usb-alias' -and $pathFixture.AliasReads -eq 1) 'USB alias records verified path mode'
$pathFixture.Alias = [Text.Encoding]::ASCII.GetBytes('XEX2-different-module-fixture-content')
$script:modulePathMode = 'selected-path'
Assert ((Resolve-ModuleLoadPath $pathFixture 'Usb0:\Plugin.xex' $hash $pathFixture.Original.Length) -eq 'Usb0:\Plugin.xex') 'Different alias bytes retain selected path'
Assert ($script:modulePathMode -eq 'selected-path') 'Mismatch never labels alias verified'
$pathFixture.AliasPresent = $false
Assert ((Resolve-ModuleLoadPath $pathFixture 'Usb0:\Plugin.xex' $hash $pathFixture.Original.Length) -eq 'Usb0:\Plugin.xex') 'Absent alias retains selected path'
$before = $pathFixture.AliasReads
Assert ((Resolve-ModuleLoadPath $pathFixture 'Hdd:\Plugin.xex' $hash $pathFixture.Original.Length) -eq 'Hdd:\Plugin.xex') 'HDD path is passed through'
Assert ($pathFixture.AliasReads -eq $before) 'HDD path never probes USB alias'
Write-Output 'Module alias digest fixture passed.'

function Get-ModuleNames($Console) { return @() }
function Test-JrpcModuleRuntime($Console) { return $true }
function Resolve-JrpcExport($Console, [string]$Module, [int]$Ordinal) { return [uint32]409 }
function Invoke-JrpcInt32($Console, [uint32]$Address, [object[]]$Arguments) { $script:lastModuleArguments=$Arguments; return [uint32]0 }
function Wait-ModuleCount($Console, [string]$Name, [int]$Expected) { return $true }
$pathFixture.AliasPresent = $true
$pathFixture.Alias = $pathFixture.Original
$loaded = Invoke-ModuleLoad $pathFixture 'Usb0:\Plugin.xex' $hash $pathFixture.Original.Length
Assert ($loaded.runtime_path -eq 'Usb:\Plugin.xex' -and $loaded.path_mode -eq 'verified-usb-alias') 'Verified alias is reported on load'
Assert ($script:lastModuleArguments[0] -eq 'Usb:\Plugin.xex' -and $script:lastModuleArguments.Count -eq 4) 'JRPC uses verified alias exactly once'
$pathFixture.AliasPresent = $false
$loaded = Invoke-ModuleLoad $pathFixture 'Usb0:\Plugin.xex' $hash $pathFixture.Original.Length
Assert ($loaded.runtime_path -eq 'Usb0:\Plugin.xex' -and $script:lastModuleArguments[0] -eq 'Usb0:\Plugin.xex') 'Unavailable alias uses selected path'
Write-Output 'Module load path selection fixture passed.'

$script:unloadCall = $null
$script:unloadWait = $null
function Get-ModuleNames($Console) { return @('Myten_VIP.xex') }
function Resolve-JrpcExport($Console, [string]$Module, [int]$Ordinal) { return [uint32]$Ordinal }
function Invoke-JrpcInt32($Console, [uint32]$Address, [object[]]$Arguments) {
  $script:unloadCall = @{address=$Address; arguments=$Arguments}
  if ($Address -eq 1102) { return [Convert]::ToUInt32('91CF0000',16) }
  return [uint32]0
}
function Wait-ModuleCount($Console, [string]$Name, [int]$Expected, [int]$Attempts=5) {
  $script:unloadWait = @{name=$Name; expected=$Expected; attempts=$Attempts}
  return $true
}
$unloaded = Invoke-ModuleUnload $null 'Myten_VIP.xex'
Assert ($unloaded.state -eq 'unloaded' -and $unloaded.name -eq 'Myten_VIP.xex') 'Unload returns only after inventory confirmation'
Assert ($script:unloadCall.address -eq 417 -and $script:unloadCall.arguments[0] -eq [Convert]::ToUInt32('91CF0000',16)) 'Unload sends resolved module handle to kernel ordinal 417'
Assert ($script:unloadWait.expected -eq 0 -and $script:unloadWait.attempts -eq 20) 'Unload waits up to 20 inventory reads for disappearance'
Assert ($script:modulePhase -eq 'module-inventory' -and $script:moduleStatus -eq '0x00000000') 'Unload records accepted call and inventory phase'
function Wait-ModuleCount($Console, [string]$Name, [int]$Expected, [int]$Attempts=5) { return $false }
$uncertain=$false
try { [void](Invoke-ModuleUnload $null 'Myten_VIP.xex') } catch { $uncertain=$true }
Assert ($uncertain -and $script:modulePhase -eq 'module-inventory' -and $script:moduleStatus -eq '0x00000000') 'Missing inventory confirmation remains a failure'
Write-Output 'Module unload confirmation fixture passed.'

