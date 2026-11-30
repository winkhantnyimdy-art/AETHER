param(
    [Parameter(Mandatory=$true)][string]$Checkpoint,
    [Parameter(Mandatory=$true)][string]$AssetName,
    [Parameter(Mandatory=$true)][string]$DisplayName,
    [Parameter(Mandatory=$true)][string]$RefCropName,
    [Parameter(Mandatory=$true)][string]$ValidationJson,
    [Parameter(Mandatory=$true)][string]$OutSheetPath
)

Add-Type -AssemblyName System.Drawing

$cp04 = "C:\Users\jpas\Documents\all in one\AETHER\SourceArt\CP04_Creatures"
$revDir = "$cp04\Review\$AssetName"
$refPath = "$cp04\Review\ref_crops\$RefCropName"
$val = Get-Content -Path $ValidationJson -Raw | ConvertFrom-Json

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

$bg = [System.Drawing.Color]::FromArgb(22, 25, 32)
$card = [System.Drawing.Color]::FromArgb(32, 36, 45)
$fg = [System.Drawing.Brushes]::WhiteSmoke
$muted = [System.Drawing.Brushes]::LightGray
$accent = [System.Drawing.Brushes]::NavajoWhite
$cardBrush = [System.Drawing.SolidBrush]::new($card)

$titleFont = [System.Drawing.Font]::new("Segoe UI", 20, [System.Drawing.FontStyle]::Bold)
$subFont = [System.Drawing.Font]::new("Segoe UI", 12, [System.Drawing.FontStyle]::Regular)
$labelFont = [System.Drawing.Font]::new("Segoe UI", 12, [System.Drawing.FontStyle]::Bold)
$smallFont = [System.Drawing.Font]::new("Segoe UI", 10, [System.Drawing.FontStyle]::Regular)

$sheet = [System.Drawing.Bitmap]::new(1920, 1660)
$g = [System.Drawing.Graphics]::FromImage($sheet)
try {
    $g.Clear($bg)
    $g.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
    $g.TextRenderingHint = [System.Drawing.Text.TextRenderingHint]::AntiAliasGridFit

    $dimsStr = "$($val.dimensions_m[0]) x $($val.dimensions_m[1]) x $($val.dimensions_m[2]) m"
    $g.DrawString("AETHER / $Checkpoint - $DisplayName ($AssetName) TURNAROUND", $titleFont, $fg, 32, 20)
    $subText = "Parts: $($val.mesh_part_count) | Base Tris: $($val.base_triangles) | Eval Tris: $($val.evaluated_triangles) | Verts: $($val.evaluated_vertices) | Mats: $($val.material_count) | Size: $dimsStr | Status: $($val.status)"
    $g.DrawString($subText, $subFont, $accent, 34, 58)

    # Authoritative Reference Strip Banner
    $g.FillRectangle($cardBrush, 32, 92, 1856, 232)
    $g.DrawString("AUTHORITATIVE 360 REFERENCE SHEET STRIP (AETHER_CP04_Creature_Reference.png)", $labelFont, $fg, 48, 100)
    Draw-Fit $g $refPath 44 128 1832 188

    $tiles = @(
        @{ label = "01 / HERO ANGLE (REFERENCE MATCH)"; path = "$revDir\${AssetName}_06_HeroAngle.png" },
        @{ label = "02 / FRONT VIEW";                   path = "$revDir\${AssetName}_01_Front.png" },
        @{ label = "03 / 3/4 FRONT VIEW";               path = "$revDir\${AssetName}_02_ThreeQuarterFront.png" },
        @{ label = "04 / SIDE PROFILE";                 path = "$revDir\${AssetName}_03_Side.png" },
        @{ label = "05 / 3/4 BACK VIEW";                path = "$revDir\${AssetName}_04_ThreeQuarterBack.png" },
        @{ label = "06 / BACK VIEW";                    path = "$revDir\${AssetName}_05_Back.png" }
    )

    for ($i = 0; $i -lt $tiles.Count; $i++) {
        $col = $i % 3
        $row = [Math]::Floor($i / 3)
        $x = 32 + $col * 624
        $y = 342 + $row * 635
        $g.FillRectangle($cardBrush, $x, $y, 608, 618)
        $g.DrawString($tiles[$i].label, $labelFont, $fg, $x + 16, $y + 12)
        Draw-Fit $g $tiles[$i].path ($x + 16) ($y + 42) 576 562
    }

    $g.DrawString("Source: $($val.blend_file) | SHA-256: $($val.blend_sha256)", $smallFont, $muted, 32, 1624)
    $sheet.Save($OutSheetPath, [System.Drawing.Imaging.ImageFormat]::Png)
} finally {
    $g.Dispose()
    $sheet.Dispose()
    $cardBrush.Dispose()
    $titleFont.Dispose(); $subFont.Dispose(); $labelFont.Dispose(); $smallFont.Dispose()
}
Write-Output ("SHEET_SAVED=" + $OutSheetPath)
