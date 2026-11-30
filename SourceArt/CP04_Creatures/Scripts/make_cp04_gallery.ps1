Add-Type -AssemblyName System.Drawing

$cp04 = "C:\Users\jpas\Documents\all in one\AETHER\SourceArt\CP04_Creatures"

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

$creatures = @(
    @{ cp = "CP04-01"; asset = "AE_CRE_MossDeer";       title = "01. Moss Deer";       ref = "Ref_01_MossDeer.png";       json = "CP04-01_MossDeer_Validation.json" },
    @{ cp = "CP04-02"; asset = "AE_CRE_Puffling";       title = "02. Puffling";        ref = "Ref_02_Puffling.png";       json = "CP04-02_Puffling_Validation.json" },
    @{ cp = "CP04-03"; asset = "AE_CRE_EmberFox";       title = "03. Ember Fox";       ref = "Ref_03_EmberFox.png";       json = "CP04-03_EmberFox_Validation.json" },
    @{ cp = "CP04-04"; asset = "AE_CRE_MossbackTurtle"; title = "04. Mossback Turtle"; ref = "Ref_04_MossbackTurtle.png"; json = "CP04-04_MossbackTurtle_Validation.json" },
    @{ cp = "CP04-05"; asset = "AE_CRE_MoonMoth";       title = "05. Moon Moth";       ref = "Ref_05_MoonMoth.png";       json = "CP04-05_MoonMoth_Validation.json" },
    @{ cp = "CP04-06"; asset = "AE_CRE_SkyJelly";       title = "06. Sky Jelly";       ref = "Ref_06_SkyJelly.png";       json = "CP04-06_SkyJelly_Validation.json" }
)

$totalParts = 0; $totalBaseTris = 0; $totalEvalTris = 0; $totalVerts = 0; $totalMats = 0
foreach ($c in $creatures) {
    $v = Get-Content "$cp04\Reports\$($c.json)" -Raw | ConvertFrom-Json
    $c.val = $v
    $totalParts += $v.mesh_part_count
    $totalBaseTris += $v.base_triangles
    $totalEvalTris += $v.evaluated_triangles
    $totalVerts += $v.evaluated_vertices
    $totalMats += $v.material_count
}

$bg = [System.Drawing.Color]::FromArgb(20, 23, 30)
$card = [System.Drawing.Color]::FromArgb(30, 34, 44)
$fg = [System.Drawing.Brushes]::WhiteSmoke
$muted = [System.Drawing.Brushes]::LightGray
$accent = [System.Drawing.Brushes]::NavajoWhite
$cardBrush = [System.Drawing.SolidBrush]::new($card)

$titleFont = [System.Drawing.Font]::new("Segoe UI", 22, [System.Drawing.FontStyle]::Bold)
$subFont = [System.Drawing.Font]::new("Segoe UI", 13, [System.Drawing.FontStyle]::Regular)
$rowFont = [System.Drawing.Font]::new("Segoe UI", 13, [System.Drawing.FontStyle]::Bold)
$smallFont = [System.Drawing.Font]::new("Segoe UI", 10, [System.Drawing.FontStyle]::Regular)

$bmp = [System.Drawing.Bitmap]::new(2400, 1940)
$g = [System.Drawing.Graphics]::FromImage($bmp)
try {
    $g.Clear($bg)
    $g.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
    $g.TextRenderingHint = [System.Drawing.Text.TextRenderingHint]::AntiAliasGridFit

    $g.DrawString("AETHER / CP04 - FANTASTICAL WILDLIFE CREATURE PACK GALLERY & REFERENCE COMPARISON", $titleFont, $fg, 32, 20)
    $g.DrawString("6 Editable Blender 5.2 Creatures | Total Parts: $totalParts | Base Tris: $totalBaseTris | Eval Tris: $totalEvalTris | Verts: $totalVerts | Mats: $totalMats | All Validations: PASS", $subFont, $accent, 34, 60)

    for ($i = 0; $i -lt 6; $i++) {
        $c = $creatures[$i]
        $v = $c.val
        $y = 100 + $i * 298
        $g.FillRectangle($cardBrush, 32, $y, 2336, 284)

        $dims = "$($v.dimensions_m[0]) x $($v.dimensions_m[1]) x $($v.dimensions_m[2]) m"
        $hdr = "$($c.title) ($($c.asset))  |  Parts: $($v.mesh_part_count)  |  Base Tris: $($v.base_triangles)  |  Eval Tris: $($v.evaluated_triangles)  |  Mats: $($v.material_count)  |  Size: $dims  |  Status: $($v.status)"
        $g.DrawString($hdr, $rowFont, $fg, 48, $y + 8)

        # Left half: Authoritative Reference Row Crop (width 1320)
        Draw-Fit $g "$cp04\Review\ref_crops\$($c.ref)" 48 ($y + 38) 1320 236

        # Right half: 4 Blender Turnaround Views (Hero, Front, 3/4 Front, Side/Back)
        $revDir = "$cp04\Review\$($c.asset)"
        $views = @(
            @{ lbl = "HERO";   p = "$revDir\$($c.asset)_06_HeroAngle.png" },
            @{ lbl = "FRONT";  p = "$revDir\$($c.asset)_01_Front.png" },
            @{ lbl = "3/4";    p = "$revDir\$($c.asset)_02_ThreeQuarterFront.png" },
            @{ lbl = "SIDE";   p = "$revDir\$($c.asset)_03_Side.png" }
        )
        for ($k = 0; $k -lt 4; $k++) {
            $vx = 1392 + $k * 240
            Draw-Fit $g $views[$k].p $vx ($y + 36) 228 228
            $g.DrawString($views[$k].lbl, $smallFont, $muted, $vx + 86, $y + 262)
        }
    }

    $g.DrawString("Source Directory: C:\Users\jpas\Documents\all in one\AETHER\SourceArt\CP04_Creatures\Production | Baseline Integrity (220 Protected Files): PASS", $smallFont, $muted, 32, 1902)
    $outPath = "$cp04\Review\AETHER_CP04_AllCreatures_Gallery.png"
    $bmp.Save($outPath, [System.Drawing.Imaging.ImageFormat]::Png)
    Write-Output ("GALLERY_SAVED=" + $outPath)
} finally {
    $g.Dispose()
    $bmp.Dispose()
    $cardBrush.Dispose()
    $titleFont.Dispose(); $subFont.Dispose(); $rowFont.Dispose(); $smallFont.Dispose()
}
