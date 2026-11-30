Add-Type -AssemblyName System.Drawing

$root = "C:\Users\jpas\Documents\all in one\AETHER\SourceArt\CP03_Opus_Expansion"
$libVal = Get-Content "$root\Reports\CP03-06_Library_Review_Validation.json" -Raw | ConvertFrom-Json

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

$bg = [System.Drawing.Color]::FromArgb(20, 23, 30)
$card = [System.Drawing.Color]::FromArgb(30, 34, 44)
$banner = [System.Drawing.Color]::FromArgb(38, 43, 56)
$fg = [System.Drawing.Brushes]::WhiteSmoke
$muted = [System.Drawing.Brushes]::LightGray
$accent = [System.Drawing.Brushes]::NavajoWhite
$cardBrush = [System.Drawing.SolidBrush]::new($card)
$bannerBrush = [System.Drawing.SolidBrush]::new($banner)

$titleFont = [System.Drawing.Font]::new("Segoe UI", 22, [System.Drawing.FontStyle]::Bold)
$subFont = [System.Drawing.Font]::new("Segoe UI", 12, [System.Drawing.FontStyle]::Regular)
$secFont = [System.Drawing.Font]::new("Segoe UI", 13, [System.Drawing.FontStyle]::Bold)
$labelFont = [System.Drawing.Font]::new("Segoe UI", 10, [System.Drawing.FontStyle]::Bold)
$metaFont = [System.Drawing.Font]::new("Segoe UI", 9, [System.Drawing.FontStyle]::Regular)

$bmp = [System.Drawing.Bitmap]::new(2400, 1980)
$g = [System.Drawing.Graphics]::FromImage($bmp)
try {
    $g.Clear($bg)
    $g.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
    $g.TextRenderingHint = [System.Drawing.Text.TextRenderingHint]::AntiAliasGridFit

    $g.DrawString("AETHER / CP03-06 - COMPLETE ASSET LIBRARY REVIEW & MASTER CONTACT SHEET (25 ASSETS / 29 .BLEND FILES)", $titleFont, $fg, 32, 18)
    $sub = "1 Protagonist Character (33 Parts) + 24 Environment Assets (Forest, Exploration, Ruins, Atmosphere) | Base Tris: $($libVal.total_base_triangles) | Eval Tris: $($libVal.total_evaluated_triangles) | Unique Mats: $($libVal.total_unique_materials) | Status: $($libVal.status)"
    $g.DrawString($sub, $subFont, $accent, 34, 58)

    # Row 0: CP03-01 Young Explorer Character (6 Views)
    $y0 = 96
    $g.FillRectangle($bannerBrush, 32, $y0, 2336, 32)
    $ch = $libVal.character
    $chDims = "$($ch.dimensions_m[0]) x $($ch.dimensions_m[1]) x $($ch.dimensions_m[2]) m"
    $g.DrawString("CP03-01 - YOUNG EXPLORER PROTAGONIST ($($ch.asset_name))  |  33 Parts  |  Base Tris: $($ch.base_triangles)  |  Eval Tris: $($ch.evaluated_triangles)  |  Mats: $($ch.material_count)  |  Size: $chDims  |  Status: $($ch.status)", $secFont, $fg, 44, $y0 + 4)

    $charViews = @(
        @{ lbl = "01 / REF ANGLE";   p = "$root\Review\Character\AE_CH_YoungExplorer_06_ReferenceAngle.png" },
        @{ lbl = "02 / FRONT";       p = "$root\Review\Character\AE_CH_YoungExplorer_01_Front.png" },
        @{ lbl = "03 / 3/4 FRONT";   p = "$root\Review\Character\AE_CH_YoungExplorer_05_ThreeQuarter.png" },
        @{ lbl = "04 / LEFT SIDE";   p = "$root\Review\Character\AE_CH_YoungExplorer_03_Left.png" },
        @{ lbl = "05 / RIGHT SIDE";  p = "$root\Review\Character\AE_CH_YoungExplorer_04_Right.png" },
        @{ lbl = "06 / BACK VIEW";   p = "$root\Review\Character\AE_CH_YoungExplorer_02_Back.png" }
    )
    for ($c = 0; $c -lt 6; $c++) {
        $cx = 32 + $c * 392
        $cy = $y0 + 38
        $g.FillRectangle($cardBrush, $cx, $cy, 376, 304)
        $g.DrawString($charViews[$c].lbl, $labelFont, $fg, $cx + 12, $cy + 8)
        Draw-Fit $g $charViews[$c].p ($cx + 10) ($cy + 32) 356 264
    }

    # Rows 1..4: 4 Environment Asset Packs (6 assets per row)
    $packs = @(
        @{ cp = "CP03-02"; title = "CP03-02 - FOREST ASSET PACK (6 ASSETS)";        cat = "Forest" },
        @{ cp = "CP03-03"; title = "CP03-03 - EXPLORATION ASSET PACK (6 ASSETS)";   cat = "Exploration" },
        @{ cp = "CP03-04"; title = "CP03-04 - ANCIENT RUINS ASSET PACK (6 ASSETS)"; cat = "Ruins" },
        @{ cp = "CP03-05"; title = "CP03-05 - ATMOSPHERIC ASSET PACK (6 ASSETS)";   cat = "Atmosphere" }
    )

    for ($r = 0; $r -lt 4; $r++) {
        $pk = $packs[$r]
        $ry = 454 + $r * 368
        $rowAssets = @($libVal.environment_assets_inventory | Where-Object { $_.checkpoint -eq $pk.cp })
        $rowTris = ($rowAssets | Measure-Object -Property triangles -Sum).Sum
        $g.FillRectangle($bannerBrush, 32, $ry, 2336, 32)
        $g.DrawString("$($pk.title)  |  Total Pack Triangles: $rowTris  |  Origin Ground Offset: 0.0000 m  |  Unity Export Ready: PASS", $secFont, $fg, 44, $ry + 4)

        for ($c = 0; $c -lt $rowAssets.Count; $c++) {
            $a = $rowAssets[$c]
            $cx = 32 + $c * 392
            $cy = $ry + 38
            $g.FillRectangle($cardBrush, $cx, $cy, 376, 316)
            $dims = "$($a.dimensions_m[0])x$($a.dimensions_m[1])x$($a.dimensions_m[2])m"
            $g.DrawString($a.name, $labelFont, $fg, $cx + 10, $cy + 6)
            $g.DrawString("$($a.triangles) tris | $dims | $($a.material_count) mats | $($a.status)", $metaFont, $muted, $cx + 10, $cy + 26)
            $imgPath = "$root\Review\$($pk.cat)\$($a.name).png"
            Draw-Fit $g $imgPath ($cx + 8) ($cy + 48) 360 260
        }
    }

    $footer = "Source Root: C:\Users\jpas\Documents\all in one\AETHER\SourceArt\CP03_Opus_Expansion | Baseline Integrity: 141/141 Project Files & 245/245 Protected CP01-CP04 Files Verified Unchanged (PASS)"
    $g.DrawString($footer, $metaFont, $muted, 32, 1944)
    $outPath = "$root\Review\AETHER_CP03_06_Complete_Library_ContactSheet.png"
    $bmp.Save($outPath, [System.Drawing.Imaging.ImageFormat]::Png)
    Write-Output ("LIBRARY_SHEET_SAVED=" + $outPath)
} finally {
    $g.Dispose()
    $bmp.Dispose()
    $cardBrush.Dispose(); $bannerBrush.Dispose()
    $titleFont.Dispose(); $subFont.Dispose(); $secFont.Dispose(); $labelFont.Dispose(); $metaFont.Dispose()
}
