param(
    [Parameter(Mandatory=$true)][string]$Checkpoint,
    [Parameter(Mandatory=$true)][string]$PackTitle,
    [Parameter(Mandatory=$true)][string]$SubTitle,
    [Parameter(Mandatory=$true)][string]$ReviewSubDir,
    [Parameter(Mandatory=$true)][string]$OutFile,
    [Parameter(Mandatory=$true)][string]$ValJson
)

Add-Type -AssemblyName System.Drawing

$root = "C:\Users\jpas\Documents\all in one\AETHER\SourceArt\CP03_Opus_Expansion"
$rev = "$root\Review\$ReviewSubDir"
$val = Get-Content "$root\Reports\$ValJson" -Raw | ConvertFrom-Json

function Draw-Fit($g, $imgPath, $x, $y, $w, $h) {
    $img = [System.Drawing.Image]::FromFile($imgPath)
    try {
        $scale = [Math]::Min($w / $img.Width, $h / $img.Height)
        $dw = [int]($img.Width * $scale)
        $dh = [int]($img.Height * $scale)
        $dx = [int]($x + ($w - $dw) / 2)
        $dy = [int]($y + ($h - $dh) / 2)
        $g.DrawImage($img, $dx, $dy, $dw, $dh)
    } finally {
        $img.Dispose()
    }
}

$bg = [System.Drawing.Color]::FromArgb(24, 27, 34)
$card = [System.Drawing.Color]::FromArgb(34, 38, 46)
$fg = [System.Drawing.Brushes]::WhiteSmoke
$muted = [System.Drawing.Brushes]::LightGray
$accent = [System.Drawing.Brushes]::NavajoWhite
$cardBrush = [System.Drawing.SolidBrush]::new($card)

$titleFont = [System.Drawing.Font]::new("Segoe UI", 20, [System.Drawing.FontStyle]::Bold)
$subFont = [System.Drawing.Font]::new("Segoe UI", 12, [System.Drawing.FontStyle]::Regular)
$labelFont = [System.Drawing.Font]::new("Segoe UI", 12, [System.Drawing.FontStyle]::Bold)
$metaFont = [System.Drawing.Font]::new("Segoe UI", 10, [System.Drawing.FontStyle]::Regular)

$sheet = [System.Drawing.Bitmap]::new(1920, 1180)
$g = [System.Drawing.Graphics]::FromImage($sheet)
try {
    $g.Clear($bg)
    $g.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
    $g.TextRenderingHint = [System.Drawing.Text.TextRenderingHint]::AntiAliasGridFit

    $g.DrawString("AETHER / $Checkpoint - $PackTitle", $titleFont, $fg, 32, 20)
    $g.DrawString("$SubTitle | Total: $($val.total_triangles) Tris | $($val.shared_material_count) Materials | Validation: $($val.status)", $subFont, $accent, 34, 58)

    for ($i = 0; $i -lt $val.assets.Count; $i++) {
        $a = $val.assets[$i]
        $col = $i % 3
        $row = [Math]::Floor($i / 3)
        $x = 32 + $col * 624
        $y = 98 + $row * 515
        $g.FillRectangle($cardBrush, $x, $y, 600, 498)
        $idxStr = "{0:D2}" -f ($i + 1)
        $dims = "$($a.dimensions_m[0]) x $($a.dimensions_m[1]) x $($a.dimensions_m[2]) m"
        $g.DrawString("$idxStr / $($a.name)", $labelFont, $fg, $x + 16, $y + 10)
        $g.DrawString("$($a.triangles) tris | $dims | $($a.materials.Count) mats | $($a.status)", $metaFont, $muted, $x + 16, $y + 34)
        $imgPath = "$rev\$($a.name).png"
        Draw-Fit $g $imgPath ($x + 14) ($y + 60) 572 426
    }

    $g.DrawString("Source: $($val.pack_blend_file)", $metaFont, $muted, 32, 1142)
    $sheet.Save("$root\Review\$OutFile", [System.Drawing.Imaging.ImageFormat]::Png)
} finally {
    $g.Dispose()
    $sheet.Dispose()
}

$cardBrush.Dispose()
$titleFont.Dispose(); $subFont.Dispose(); $labelFont.Dispose(); $metaFont.Dispose()
Write-Output "SHEET_DONE $OutFile"
