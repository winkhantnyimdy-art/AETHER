Add-Type -AssemblyName System.Drawing

$root = "C:\Users\jpas\Documents\all in one\AETHER\SourceArt\CP03_Opus_Expansion"
$rev = "$root\Review\Character"
$refOrig = "C:\Users\jpas\Documents\all in one\AETHER\SourceArt\CP02_Character\References\Young_Explorer_Reference.jpg"
$refSheet = "C:\Users\jpas\Documents\all in one\AETHER\SourceArt\CP02_Character\References\Aether Young Explorer Reference Sheet.png"
$cp02Render = "C:\Users\jpas\Documents\all in one\AETHER\SourceArt\CP02_Character\CP02_A\Review\06_ReferenceAngle.png"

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
$labelFont = [System.Drawing.Font]::new("Segoe UI", 13, [System.Drawing.FontStyle]::Bold)
$smallFont = [System.Drawing.Font]::new("Segoe UI", 10, [System.Drawing.FontStyle]::Regular)

# 1. Turnaround Contact Sheet (Front, Back, Left, Right, Three-Quarter, Reference Angle)
$sheet = [System.Drawing.Bitmap]::new(1920, 1480)
$g = [System.Drawing.Graphics]::FromImage($sheet)
try {
    $g.Clear($bg)
    $g.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
    $g.TextRenderingHint = [System.Drawing.Text.TextRenderingHint]::AntiAliasGridFit

    $g.DrawString("AETHER / CP03-01 - YOUNG EXPLORER RECONSTRUCTION TURNAROUND", $titleFont, $fg, 32, 22)
    $g.DrawString("Editable Blender 5.2 Character | 33 Mesh Parts | 26 Procedural Materials | 1.30 m Height | Unrigged", $subFont, $accent, 34, 62)

    $tiles = @(
        @{ label = "01 / FRONT VIEW"; path = "$rev\AE_CH_YoungExplorer_01_Front.png" },
        @{ label = "02 / THREE-QUARTER VIEW"; path = "$rev\AE_CH_YoungExplorer_05_ThreeQuarter.png" },
        @{ label = "03 / REFERENCE ANGLE"; path = "$rev\AE_CH_YoungExplorer_06_ReferenceAngle.png" },
        @{ label = "04 / LEFT PROFILE"; path = "$rev\AE_CH_YoungExplorer_03_Left.png" },
        @{ label = "05 / RIGHT PROFILE"; path = "$rev\AE_CH_YoungExplorer_04_Right.png" },
        @{ label = "06 / BACK VIEW"; path = "$rev\AE_CH_YoungExplorer_02_Back.png" }
    )

    for ($i = 0; $i -lt $tiles.Count; $i++) {
        $col = $i % 3
        $row = [Math]::Floor($i / 3)
        $x = 32 + $col * 624
        $y = 104 + $row * 665
        $g.FillRectangle($cardBrush, $x, $y, 600, 645)
        $g.DrawString($tiles[$i].label, $labelFont, $fg, $x + 18, $y + 12)
        Draw-Fit $g $tiles[$i].path ($x + 15) ($y + 44) 570 585
    }
    $g.DrawString("Source: SourceArt/CP03_Opus_Expansion/Character/AETHER_CP03_01_YoungExplorer_v001.blend", $smallFont, $muted, 32, 1442)
    $sheet.Save("$root\Review\AETHER_CP03_01_Character_Turnaround_ContactSheet.png", [System.Drawing.Imaging.ImageFormat]::Png)
} finally {
    $g.Dispose()
    $sheet.Dispose()
}

# 2. Reference-Angle Comparison (Original Reference vs CP02-A Blockout vs CP03-01 Reconstruction)
$comp = [System.Drawing.Bitmap]::new(1920, 1180)
$g2 = [System.Drawing.Graphics]::FromImage($comp)
try {
    $g2.Clear($bg)
    $g2.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
    $g2.TextRenderingHint = [System.Drawing.Text.TextRenderingHint]::AntiAliasGridFit

    $g2.DrawString("AETHER / CP03-01 - YOUNG EXPLORER REFERENCE COMPARISON", $titleFont, $fg, 32, 22)
    $g2.DrawString("Authoritative Reference Illustration vs CP02-A Blockout vs CP03-01 Faithful Reconstruction", $subFont, $accent, 34, 62)

    $cols = @(
        @{ label = "1. AUTHORITATIVE REFERENCE"; path = $refOrig },
        @{ label = "2. PREVIOUS CP02-A BLOCKOUT"; path = $cp02Render },
        @{ label = "3. CP03-01 RECONSTRUCTION (NEW)"; path = "$rev\AE_CH_YoungExplorer_06_ReferenceAngle.png" }
    )
    for ($i = 0; $i -lt 3; $i++) {
        $x = 32 + $i * 624
        $y = 104
        $g2.FillRectangle($cardBrush, $x, $y, 600, 1010)
        $g2.DrawString($cols[$i].label, $labelFont, $fg, $x + 18, $y + 14)
        Draw-Fit $g2 $cols[$i].path ($x + 15) ($y + 52) 570 940
    }
    $g2.DrawString("CP03-01 adds inverted-V arched hood with thickness/folds, overlapping scarf, pink markings, red charm, jade ring, gloved hands, baggy plum trousers, and sculpted teal-accented boots.", $smallFont, $muted, 32, 1136)
    $comp.Save("$root\Review\AETHER_CP03_01_Character_Reference_Comparison.png", [System.Drawing.Imaging.ImageFormat]::Png)
} finally {
    $g2.Dispose()
    $comp.Dispose()
}

$cardBrush.Dispose()
$titleFont.Dispose(); $subFont.Dispose(); $labelFont.Dispose(); $smallFont.Dispose()
Write-Output "CP03_01_SHEETS_DONE"
