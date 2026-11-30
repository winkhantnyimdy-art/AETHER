$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
$base = 'C:\Users\jpas\Documents\all in one\AETHER\SourceArt\CP02_Character\CP02_A'
$review = Join-Path $base 'Review'
$reference = 'C:\Users\jpas\Documents\all in one\AETHER\SourceArt\CP02_Character\References\Young_Explorer_Reference.jpg'
$bg = [System.Drawing.Color]::FromArgb(19,26,32)
$fg = [System.Drawing.SolidBrush]::new([System.Drawing.Color]::FromArgb(237,226,205))
$muted = [System.Drawing.SolidBrush]::new([System.Drawing.Color]::FromArgb(162,179,188))
$titleFont = [System.Drawing.Font]::new('Segoe UI',24,[System.Drawing.FontStyle]::Bold)
$labelFont = [System.Drawing.Font]::new('Segoe UI',17,[System.Drawing.FontStyle]::Bold)
$smallFont = [System.Drawing.Font]::new('Segoe UI',12)
function Draw-Fit($g, $file, [int]$x, [int]$y, [int]$w, [int]$h) {
    $img = [System.Drawing.Image]::FromFile($file)
    try {
        $scale = [Math]::Min($w / $img.Width, $h / $img.Height)
        $dw = [int]($img.Width * $scale)
        $dh = [int]($img.Height * $scale)
        $g.DrawImage($img,[System.Drawing.Rectangle]::new($x+([int](($w-$dw)/2)),$y+([int](($h-$dh)/2)),$dw,$dh))
    } finally { $img.Dispose() }
}
$sheetPath = Join-Path $review 'AETHER_CP02_A_Silhouette_ContactSheet.png'
$comparePath = Join-Path $review 'AETHER_CP02_A_Reference_Comparison.png'
if ((Test-Path -LiteralPath $sheetPath) -or (Test-Path -LiteralPath $comparePath)) { throw 'Refusing to overwrite review sheets' }
$sheet = [System.Drawing.Bitmap]::new(1800,1600)
$g = [System.Drawing.Graphics]::FromImage($sheet)
try {
    $g.Clear($bg)
    $g.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
    $g.TextRenderingHint = [System.Drawing.Text.TextRenderingHint]::AntiAliasGridFit
    $g.DrawString('AETHER / CP02-A - SILHOUETTE REVIEW',$titleFont,$fg,28,15)
    $g.DrawString('Editable blockout only | provisional height 1.30 m | no rig, fine decoration or Unity export',$smallFont,$muted,30,62)
    $tiles = @(
        @{ label='00 / APPROVED IMAGE'; path=$reference },
        @{ label='01 / FRONT'; path=(Join-Path $review '01_Front.png') },
        @{ label='02 / BACK - proposed'; path=(Join-Path $review '02_Back.png') },
        @{ label='03 / CHARACTER LEFT (+X)'; path=(Join-Path $review '03_Left.png') },
        @{ label='04 / CHARACTER RIGHT (-X)'; path=(Join-Path $review '04_Right.png') },
        @{ label='05 / THREE-QUARTER'; path=(Join-Path $review '05_ThreeQuarter.png') }
    )
    for ($i=0; $i -lt $tiles.Count; $i++) {
        $x = [int](($i % 3)*600)
        $y = [int](95 + [Math]::Floor($i/3)*730)
        $g.DrawString($tiles[$i].label,$labelFont,$fg,$x+22,$y)
        Draw-Fit $g $tiles[$i].path ($x+18) ($y+42) 564 660
    }
    $g.DrawString('Side/back forms are interpretations of one near-frontal reference. Awaiting user visual approval.',$smallFont,$muted,30,1565)
    $sheet.Save($sheetPath,[System.Drawing.Imaging.ImageFormat]::Png)
} finally { $g.Dispose(); $sheet.Dispose() }
$compare = [System.Drawing.Bitmap]::new(1500,1110)
$g = [System.Drawing.Graphics]::FromImage($compare)
try {
    $g.Clear($bg)
    $g.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
    $g.TextRenderingHint = [System.Drawing.Text.TextRenderingHint]::AntiAliasGridFit
    $g.DrawString('AETHER / CP02-A - REFERENCE COMPARISON',$titleFont,$fg,25,15)
    $g.DrawString('REFERENCE - original image, unchanged',$labelFont,$fg,30,72)
    $g.DrawString('BLOCKOUT - reference-angle camera',$labelFont,$fg,775,72)
    Draw-Fit $g $reference 25 114 700 910
    Draw-Fit $g (Join-Path $review '06_ReferenceAngle.png') 775 114 700 910
    $g.DrawString('Compare silhouette, hood/eyes/scarf, limb proportions, sleeves, hems, pouch and boots - not omitted fine details.',$smallFont,$muted,25,1050)
    $g.DrawString('The pose and camera are approximate; this is not a pixel-aligned reconstruction.',$smallFont,$muted,25,1077)
    $compare.Save($comparePath,[System.Drawing.Imaging.ImageFormat]::Png)
} finally {
    $g.Dispose(); $compare.Dispose()
    $fg.Dispose(); $muted.Dispose(); $titleFont.Dispose(); $labelFont.Dispose(); $smallFont.Dispose()
}
Write-Output "CONTACT_SHEET: $sheetPath"
Write-Output "REFERENCE_COMPARISON: $comparePath"
