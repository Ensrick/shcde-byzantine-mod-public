param(
  [string]$AtlasDir = 'C:\Program Files (x86)\Steam\steamapps\common\Stronghold Crusader Definitive Edition\BepInEx\plugins\ByzantineUnits\units\FireSiphoner\body_arab_grenadier',
  [string]$Out = 'C:\Users\danjo\AppData\Local\Temp\claude\C--Users-danjo-source-repos\872640a3-1743-45ff-b9be-f6156e1511b1\scratchpad\offline-checks\U-FIR-06\frame_mask_stats.tsv'
)
# Read-only: opens the installed atlas pages for reading and writes one TSV into the scratch folder.
Add-Type -AssemblyName System.Drawing
$src = @'
public static class PageStats {
  // BGRA buffers; returns {opaque, teamRed, green, maxRed}
  public static int[] Stats(byte[] colour, byte[] mask, int pageW, int x, int yTop, int w, int h) {
    int opaque = 0, red = 0, green = 0, maxRed = 0;
    for (int yy = yTop; yy < yTop + h; yy++) for (int xx = x; xx < x + w; xx++) {
      int i = (yy * pageW + xx) * 4;
      if (colour[i + 3] > 0) opaque++;
      int r = mask[i + 2];
      if (r > 0) red++;
      if (r > maxRed) maxRed = r;
      if (mask[i + 1] > 0) green++;
    }
    return new int[] { opaque, red, green, maxRed };
  }
}
'@
Add-Type -TypeDefinition $src -ErrorAction Stop
function Load-Page([string]$path) {
  $fs = [System.IO.File]::Open($path, 'Open', 'Read', 'Read')
  try {
    $bmp = [System.Drawing.Bitmap]::new($fs)
    try {
      $w = $bmp.Width; $h = $bmp.Height
      $rect = [System.Drawing.Rectangle]::new(0, 0, $w, $h)
      $data = $bmp.LockBits($rect, [System.Drawing.Imaging.ImageLockMode]::ReadOnly, [System.Drawing.Imaging.PixelFormat]::Format32bppArgb)
      $buf = [byte[]]::new($w * $h * 4)
      for ($y = 0; $y -lt $h; $y++) { [System.Runtime.InteropServices.Marshal]::Copy([IntPtr]::Add($data.Scan0, $y * $data.Stride), $buf, $y * $w * 4, $w * 4) }
      $bmp.UnlockBits($data)
      return ,@($buf, $w, $h)
    } finally { $bmp.Dispose() }
  } finally { $fs.Dispose() }
}
$pages = @{}
foreach ($p in 0, 1) {
  $c = Load-Page (Join-Path $AtlasDir "page$p.png")
  $m = Load-Page (Join-Path $AtlasDir "page${p}_m.png")
  if ($c[1] -ne $m[1] -or $c[2] -ne $m[2]) { throw "page $p colour/mask size differ" }
  $pages[$p] = @{ c = $c[0]; m = $m[0]; w = $c[1]; h = $c[2] }
}
$lines = [System.Collections.Generic.List[string]]::new()
$lines.Add("slot`talt`tpage`tw`th`topaque`tteam_red_px`tgreen_px`tmax_red")
$rows = Get-Content -LiteralPath (Join-Path $AtlasDir 'frames.tsv') | Select-Object -Skip 1
foreach ($row in $rows) {
  $f = $row -split "`t"
  $slot = [int]$f[0]; $alt = [int]$f[1]; $p = [int]$f[2]; $x = [int]$f[3]; $yb = [int]$f[4]; $w = [int]$f[5]; $h = [int]$f[6]
  $pg = $pages[$p]
  $yTop = $pg.h - $yb - $h
  $s = [PageStats]::Stats($pg.c, $pg.m, $pg.w, $x, $yTop, $w, $h)
  $lines.Add("$slot`t$alt`t$p`t$w`t$h`t$($s[0])`t$($s[1])`t$($s[2])`t$($s[3])")
}
[System.IO.File]::WriteAllLines($Out, $lines)
"rows: $($lines.Count - 1)"
