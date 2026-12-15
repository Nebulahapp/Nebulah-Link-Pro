# Exercise the actual bulk upload/verification actions with managed IO.
$ErrorActionPreference = 'Stop'
Add-Type @'
using System.IO;
public class TransferFile { public bool IsDirectory=false; public long Size; }
public class TransferFixture {
    public byte[] Data;
    public bool FailFileObject;
    public bool FailMetadata;
    public bool FailReceive;
    public string ReceivedPath;
    public void SendFile(string local, string remote) { Data=File.ReadAllBytes(local); }
    public void ReceiveFile(string local, string remote) { if(FailReceive)throw new System.Exception("receive unavailable");ReceivedPath=remote; File.WriteAllBytes(local,Data); }
    public TransferFile GetFileObject(string path) {if(FailFileObject)throw new System.Exception("direct lookup unavailable");return new TransferFile {Size=Data.Length};}
    public TransferFile GetDownloadFileInfo(string path) {if(FailMetadata)throw new System.Exception("metadata unavailable");return new TransferFile {Size=Data.Length};}
}
'@
$source=Get-Content "$PSScriptRoot/../bridge/neighborhood.ps1" -Raw
function ActionBody($name,$next) {
 $marker="    '$name' {"
 $start=$source.IndexOf($marker)+$marker.Length
 $end=$source.IndexOf("    '$next' {",$start)
 $body=$source.Substring($start,$end-$start).TrimEnd()
 return [scriptblock]::Create($body.Substring(0,$body.LastIndexOf('}')))
}
$download=ActionBody 'download-file' 'upload-file'
$send=ActionBody 'upload-file' 'create-directory'
$verify=ActionBody 'verify-upload' 'rename-transfer'
$inspect=ActionBody 'receive' 'launch'
foreach($size in @(0,1,404910)) {
 $bytes=New-Object byte[] $size
 if($size){$bytes[0]=65}
 $local=[IO.Path]::GetTempFileName()
 try {
  [IO.File]::WriteAllBytes($local,$bytes)
  $console=[TransferFixture]::new()
  $console.Data=[byte[]]@()
  $request=@{path='fixture';local=$local;size=$size}
  if($size){ & $send | Out-Null }
  [IO.File]::WriteAllBytes($local,[byte[]]@())
  & $download | Out-Null
  if((Get-Item -LiteralPath $local).Length -ne $size){throw 'Downloaded size mismatch'}
  $result=(& $verify) | ConvertFrom-Json
  $expected=(Get-FileHash -LiteralPath $local -Algorithm SHA256).Hash.ToLowerInvariant()
  if($result.sha256 -ne $expected){throw "Upload hash mismatch at size $size"}
 } finally {Remove-Item -LiteralPath $local -Force}
}
$local=[IO.Path]::GetTempFileName()
try {
 $console=[TransferFixture]::new()
 $console.Data=New-Object byte[] 32
 $console.FailFileObject=$true
 $request=@{path='Usb0:\Games\Example\default.xex';local=$local}
 $result=(& $inspect) | ConvertFrom-Json
 if(-not $result.ok -or $console.ReceivedPath -ne $request.path -or (Get-Item -LiteralPath $local).Length -ne 32){throw 'Game inspection must use listed file metadata before receive'}
} finally {Remove-Item -LiteralPath $local -Force}
foreach($failure in @('info','read')) {
 $console=[TransferFixture]::new()
 $console.Data=New-Object byte[] 32
 $console.FailMetadata=$failure -eq 'info'
 $console.FailReceive=$failure -eq 'read'
 $request=@{path='Usb0:\Plugins\Example.xex';local=$local}
 $stage='operation';$failureCode='ADAPTER_OPERATION_FAILED'
 try { . $inspect | Out-Null; throw 'Expected inspection failure' }
 catch {
  if($_.Exception.Message -eq 'Expected inspection failure'){throw}
  $expectedStage=if($failure -eq 'info'){'transfer-info'}else{'transfer-read'}
  $expectedCode=if($failure -eq 'info'){'TRANSFER_INFO_FAILED'}else{'TRANSFER_READ_FAILED'}
  if($stage -ne $expectedStage -or $failureCode -ne $expectedCode){throw "Inspection diagnostic step mismatch: $failure"}
 }
}
Write-Output 'Bulk upload passed for one-byte and 404910-byte files; empty download and full verification passed. Empty upload uses the live XBDM trial.'

