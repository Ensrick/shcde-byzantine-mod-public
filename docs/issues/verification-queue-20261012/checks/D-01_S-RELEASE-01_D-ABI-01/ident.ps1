param([string]$OutJson)
$ErrorActionPreference = 'Stop'
$g = "C:\Program Files (x86)\Steam\steamapps\common\Stronghold Crusader Definitive Edition"
$plug = Join-Path $g "BepInEx\plugins"
Add-Type -AssemblyName System.Reflection.Metadata

function Read-SerString([byte[]]$b, [ref]$pos) {
    $p = $pos.Value
    if ($b[$p] -eq 0xFF) { $pos.Value = $p + 1; return $null }
    $len = 0
    if (($b[$p] -band 0x80) -eq 0) { $len = $b[$p]; $p += 1 }
    elseif (($b[$p] -band 0xC0) -eq 0x80) { $len = (($b[$p] -band 0x3F) -shl 8) -bor $b[$p+1]; $p += 2 }
    else { $len = (($b[$p] -band 0x1F) -shl 24) -bor ($b[$p+1] -shl 16) -bor ($b[$p+2] -shl 8) -bor $b[$p+3]; $p += 4 }
    $s = [System.Text.Encoding]::UTF8.GetString($b, $p, $len)
    $pos.Value = $p + $len
    return $s
}

function Get-AttrTypeName($md, $attr) {
    $ctor = $attr.Constructor
    if ($ctor.Kind -eq [System.Reflection.Metadata.HandleKind]::MemberReference) {
        $mr = $md.GetMemberReference([System.Reflection.Metadata.MemberReferenceHandle]$ctor)
        $parent = $mr.Parent
        if ($parent.Kind -eq [System.Reflection.Metadata.HandleKind]::TypeReference) {
            $tr = $md.GetTypeReference([System.Reflection.Metadata.TypeReferenceHandle]$parent)
            return ($md.GetString($tr.Namespace) + "." + $md.GetString($tr.Name))
        }
    } elseif ($ctor.Kind -eq [System.Reflection.Metadata.HandleKind]::MethodDefinition) {
        $mdef = $md.GetMethodDefinition([System.Reflection.Metadata.MethodDefinitionHandle]$ctor)
        $td = $md.GetTypeDefinition($mdef.GetDeclaringType())
        return ($md.GetString($td.Namespace) + "." + $md.GetString($td.Name))
    }
    return "?"
}

$targets = Get-ChildItem $plug -Recurse -File -Include *.dll, info.json | Where-Object { $_.FullName -notmatch '\\000shcdese\\' }
$rows = @()
foreach ($f in $targets) {
    $rel = "BepInEx/plugins/" + $f.FullName.Substring($plug.Length + 1).Replace('\', '/')
    $sha = (Get-FileHash -Algorithm SHA256 -LiteralPath $f.FullName).Hash
    $row = [ordered]@{ target = $rel; sha256 = $sha; bytes = $f.Length; mtime = $f.LastWriteTime.ToString("yyyy-MM-dd HH:mm:ss") }
    if ($f.Extension -eq '.dll') {
        $fvi = [System.Diagnostics.FileVersionInfo]::GetVersionInfo($f.FullName)
        $row.win32FileVersion = $fvi.FileVersion
        $row.win32ProductVersion = $fvi.ProductVersion
        try {
            $bytes = [System.IO.File]::ReadAllBytes($f.FullName)
            $ms = New-Object System.IO.MemoryStream(, $bytes)
            $pe = New-Object System.Reflection.PortableExecutable.PEReader($ms)
            if ($pe.HasMetadata) {
                $md = [System.Reflection.Metadata.PEReaderExtensions]::GetMetadataReader($pe)
                $ad = $md.GetAssemblyDefinition()
                $row.assemblyName = $md.GetString($ad.Name)
                $row.assemblyVersion = $ad.Version.ToString()
                $row.mvid = $md.GetGuid($md.GetModuleDefinition().Mvid).ToString()
                foreach ($h in $ad.GetCustomAttributes()) {
                    $a = $md.GetCustomAttribute($h)
                    $tn = Get-AttrTypeName $md $a
                    $blob = $md.GetBlobBytes($a.Value)
                    $pos = 2
                    if ($tn -eq 'System.Reflection.AssemblyFileVersionAttribute') { $row.attrFileVersion = Read-SerString $blob ([ref]$pos) }
                    elseif ($tn -eq 'System.Reflection.AssemblyInformationalVersionAttribute') { $row.attrInformationalVersion = Read-SerString $blob ([ref]$pos) }
                }
                $plugins = @()
                foreach ($th in $md.TypeDefinitions) {
                    $td = $md.GetTypeDefinition($th)
                    foreach ($ch in $td.GetCustomAttributes()) {
                        $a = $md.GetCustomAttribute($ch)
                        $tn = Get-AttrTypeName $md $a
                        if ($tn -eq 'BepInEx.BepInPlugin') {
                            $blob = $md.GetBlobBytes($a.Value)
                            $pos = 2
                            $guid = Read-SerString $blob ([ref]$pos)
                            $name = Read-SerString $blob ([ref]$pos)
                            $ver = Read-SerString $blob ([ref]$pos)
                            $plugins += ("{0}|{1}|{2}|{3}.{4}" -f $guid, $name, $ver, $md.GetString($td.Namespace), $md.GetString($td.Name))
                        }
                    }
                }
                $row.bepInPlugins = $plugins
                # const string fields named like Version / PluginVersion
                $consts = @()
                foreach ($th in $md.TypeDefinitions) {
                    $td = $md.GetTypeDefinition($th)
                    foreach ($fh in $td.GetFields()) {
                        $fd = $md.GetFieldDefinition($fh)
                        $fname = $md.GetString($fd.Name)
                        if ($fname -match '(?i)version' -and -not $fd.GetDefaultValue().IsNil) {
                            $c = $md.GetConstant($fd.GetDefaultValue())
                            if ($c.TypeCode -eq [System.Reflection.Metadata.ConstantTypeCode]::String) {
                                $br = $md.GetBlobReader($c.Value)
                                $consts += ("{0}.{1}={2}" -f $md.GetString($td.Name), $fname, $br.ReadUTF16($br.Length))
                            }
                        }
                    }
                }
                $row.versionConsts = $consts
            } else { $row.managed = $false }
            $pe.Dispose()
        } catch { $row.metadataError = $_.Exception.Message }
    } else {
        $txt = [System.IO.File]::ReadAllText($f.FullName)
        $row.infoJsonRaw = $txt
        try { $row.infoJson = $txt | ConvertFrom-Json } catch { $row.infoJsonError = $_.Exception.Message }
    }
    $rows += [pscustomobject]$row
}
$rows | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath $OutJson -Encoding utf8
"wrote $($rows.Count) rows"
