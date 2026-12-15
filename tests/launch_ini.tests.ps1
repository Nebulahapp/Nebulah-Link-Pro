$ErrorActionPreference = 'Stop'
. "$PSScriptRoot/../bridge/launch_ini.ps1"
Add-Type -TypeDefinition @'
using System;
using System.IO;
using System.Collections.Generic;
public class IniFileRecord { public long Size; public bool IsDirectory = false; }
public class IniConsoleFixture {
    public Dictionary<string,byte[]> Files = new Dictionary<string,byte[]>(StringComparer.OrdinalIgnoreCase);
    public bool FailFinalRename;
    public IniFileRecord GetDownloadFileInfo(string path) { return new IniFileRecord { Size = Files[path].Length }; }
    public IniFileRecord GetFileObject(string path) { if (!Files.ContainsKey(path)) throw new Exception("missing"); return GetDownloadFileInfo(path); }
    public void ReceiveFile(string local, string remote) { File.WriteAllBytes(local, Files[remote]); }
    public void SendFile(string local, string remote) { if (Files.ContainsKey(remote)) throw new Exception("exists"); Files[remote] = File.ReadAllBytes(local); }
    public void RenameFile(string source, string destination) {
        if (FailFinalRename && source.EndsWith(".new")) throw new Exception("rename failed");
        if (Files.ContainsKey(destination)) throw new Exception("exists");
        Files[destination] = Files[source]; Files.Remove(source);
    }
}
'@
function Assert($value, $message) { if (-not $value) { throw $message } }
$path = 'Hdd:\launch.ini'
$old = [Text.Encoding]::ASCII.GetBytes("[Plugins]`r`nplugin1 = Hdd:\xbdm.xex`r`n")
$new = [Text.Encoding]::ASCII.GetBytes("[Plugins]`r`nplugin1 = Hdd:\JRPC2.xex`r`n")
$oldHash = Get-BytesSha256 $old
$newHash = Get-BytesSha256 $new
$temp = [IO.Path]::GetTempFileName()
try {
  [IO.File]::WriteAllBytes($temp, $new)
  $console = [IniConsoleFixture]::new()
  $console.Files[$path] = $old
  $saved = Save-LaunchIniFile $console $path $oldHash $newHash $temp
  Assert ($saved.state -eq 'saved' -and $saved.sha256 -eq $newHash) 'Verified save result'
  Assert ((Get-BytesSha256 $console.Files[$path]) -eq $newHash) 'Final file matches'
  Assert ((Get-BytesSha256 $console.Files[$saved.backup_path]) -eq $oldHash) 'Backup retains exact old bytes'

  $changed = Save-LaunchIniFile $console $path $oldHash $newHash $temp
  Assert ($changed.state -eq 'changed') 'Stale source blocks write'

  $console = [IniConsoleFixture]::new()
  $console.Files[$path] = $old
  $console.FailFinalRename = $true
  $failed = Save-LaunchIniFile $console $path $oldHash $newHash $temp
  Assert ($failed.state -eq 'failed' -and $failed.restored) 'Failed promotion restores original'
  Assert ((Get-BytesSha256 $console.Files[$path]) -eq $oldHash) 'Rollback retains old bytes'
  'launch.ini staging, backup and rollback fixture passed'
} finally {
  Remove-Item -LiteralPath $temp -Force -ErrorAction SilentlyContinue
}

