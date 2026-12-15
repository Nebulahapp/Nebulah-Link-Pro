$ErrorActionPreference='Stop'
Add-Type -TypeDefinition ((Get-Content "$PSScriptRoot/../bridge/ComDispatch.cs" -Raw) + @'
namespace TestFixtures {
using System;
using System.IO;
using System.Runtime.InteropServices;
public static class ChunkFallbackTests {
    static void Require(bool pass) { if(!pass) throw new Exception("Fallback assertion failed"); }
    public static void Run() {
        string temporary=null; bool copied=false;
        Func<byte[]> fail=delegate {throw new COMException("fixture", unchecked((int)0x8000FFFF));};
        Action<string> copy=delegate(string path){temporary=path;copied=true;File.WriteAllBytes(path,new byte[]{1,2,3,4});};
        byte[] result=Nebulah.ChunkReadFallback.Read(fail,()=>4,copy,1,2);
        Require(result.Length==2 && result[0]==2 && result[1]==3 && !File.Exists(temporary));
        copied=false;
        result=Nebulah.ChunkReadFallback.Read(()=>new byte[]{9},()=>4,copy,0,1);
        Require(result[0]==9 && !copied);
        try {Nebulah.ChunkReadFallback.Read(()=>{throw new COMException("fixture",unchecked((int)0x80070005));},()=>4,copy,0,1);throw new Exception("Expected COM error");}
        catch(COMException){Require(!copied);}
        foreach(long length in new long[]{-1,134217729,1}) {
            try {Nebulah.ChunkReadFallback.Read(fail,()=>length,copy,1,2);throw new Exception("Expected limit error");}
            catch(InvalidOperationException){Require(!copied);}
        }
        try {Nebulah.ChunkReadFallback.Read(fail,()=>5,copy,0,2);throw new Exception("Expected changed-size error");}
        catch(InvalidOperationException){Require(!File.Exists(temporary));}
        try {Nebulah.ChunkReadFallback.Read(fail,()=>4,path=>{temporary=path;throw new IOException("fixture");},0,2);throw new Exception("Expected receive error");}
        catch(IOException){Require(!File.Exists(temporary));}
    }
}
}
'@)
[TestFixtures.ChunkFallbackTests]::Run()
Write-Output 'Chunk fallback tests passed; console acceptance pending.'

