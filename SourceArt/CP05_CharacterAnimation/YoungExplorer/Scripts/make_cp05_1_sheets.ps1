# CP05.1 Contact Sheet & Before/After Visual Comparison Builder
Add-Type -AssemblyName System.Drawing

$rev = "C:\Users\jpas\Documents\all in one\AETHER\SourceArt\CP05_CharacterAnimation\YoungExplorer\Review"

function New-GridSheet {
    param(
        [string]$OutPath,
        [string]$Title,
        [int]$Cols,
        [int]$CellW,
        [int]$CellH,
        [array]$Items
    )
    $rows = [int][math]::Ceiling($Items.Count / [double]$Cols)
    $pad = 16
    $headerH = 64
    $labelH = 32
    $W = $pad + $Cols * ($CellW + $pad)
    $H = $headerH + $pad + $rows * ($CellH + $labelH + $pad)

    $bmp = New-Object System.Drawing.Bitmap($W, $H)
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $g.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::HighQuality
    $g.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
    $g.Clear([System.Drawing.Color]::FromArgb(255, 20, 22, 28))

    $titleFont = New-Object System.Drawing.Font("Segoe UI", 18, [System.Drawing.FontStyle]::Bold)
    $labelFont = New-Object System.Drawing.Font("Consolas", 10, [System.Drawing.FontStyle]::Bold)
    $white = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 238, 240, 245))
    $subtle = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 40, 44, 54))

    $g.DrawString($Title, $titleFont, $white, $pad, 16)

    for ($i = 0; $i -lt $Items.Count; $i++) {
        $r = [int][math]::Floor($i / $Cols)
        $c = $i % $Cols
        $x = $pad + $c * ($CellW + $pad)
        $y = $headerH + $r * ($CellH + $labelH + $pad)

        $g.FillRectangle($subtle, $x, $y, $CellW, $CellH + $labelH)
        $p = $Items[$i].path
        if (Test-Path $p) {
            $img = [System.Drawing.Image]::FromFile($p)
            $g.DrawImage($img, $x, $y, $CellW, $CellH)
            $img.Dispose()
        }
        $g.DrawString($Items[$i].label, $labelFont, $white, $x + 8, $y + $CellH + 6)
    }

    $bmp.Save($OutPath, [System.Drawing.Imaging.ImageFormat]::Png)
    $g.Dispose()
    $bmp.Dispose()
    Write-Output "SAVED_SHEET $OutPath ($W x $H)"
}

# 1. CP05.1 7-Action Keyframe Matrix (4 cols x 7 rows = 28 frames)
$animSpec = @(
    @("YE_Idle",          @(1, 13, 25, 37), "Loop 48f"),
    @("YE_Walk",          @(1,  7, 13, 19), "Loop 24f"),
    @("YE_Run",           @(1,  5,  9, 13), "Loop 16f"),
    @("YE_Jump_Start",    @(1,  4,  7, 10), "Once 10f"),
    @("YE_Jump_Airborne", @(1,  5,  9, 13), "Loop 16f"),
    @("YE_Fall_Loop",     @(1,  6, 11, 16), "Loop 20f"),
    @("YE_Jump_Land",     @(1,  4,  8, 12), "Once 12f")
)
$animItems = @()
foreach ($row in $animSpec) {
    $aName = $row[0]; $frames = $row[1]; $tag = $row[2]
    foreach ($f in $frames) {
        $fStr = "{0:D2}" -f $f
        $animItems += @{
            path  = "$rev\06_CP05_1_Animations\${aName}_f${fStr}.png"
            label = "CP05.1 $aName f$fStr ($tag)"
        }
    }
}
New-GridSheet -OutPath "$rev\AETHER_CP05_1_Animations_ContactSheet.png" `
              -Title "AETHER CP05.1 — Polished 7 Locomotion & Jump Actions Keyframe Matrix (24 FPS)" `
              -Cols 4 -CellW 340 -CellH 340 -Items $animItems

# 2. Before (CP05) vs. After (CP05.1) Key Refinements Comparison Sheet (4 cols x 4 rows = 16 frames)
$compItems = @(
    # Row 1: Walk Arm Swing & Left Satchel Clearance (f01 & f19)
    @{ path="$rev\05_Animations\YE_Walk_f01.png";          label="BEFORE CP05: Walk f01 (Stiff A-arm)" },
    @{ path="$rev\06_CP05_1_Animations\YE_Walk_f01.png";   label="AFTER CP05.1: Walk f01 (Natural Swing)" },
    @{ path="$rev\05_Animations\YE_Walk_f19.png";          label="BEFORE CP05: Walk f19 (Satchel Clip)" },
    @{ path="$rev\06_CP05_1_Animations\YE_Walk_f19.png";   label="AFTER CP05.1: Walk f19 (0 Overlaps)" },

    # Row 2: Run Energy, Knee Drive & Torso Wave (f01 & f13)
    @{ path="$rev\05_Animations\YE_Run_f01.png";           label="BEFORE CP05: Run f01 (Stride 0.145m)" },
    @{ path="$rev\06_CP05_1_Animations\YE_Run_f01.png";    label="AFTER CP05.1: Run f01 (Strong Drive)" },
    @{ path="$rev\05_Animations\YE_Run_f13.png";           label="BEFORE CP05: Run f13 (Tunic Stretch)" },
    @{ path="$rev\06_CP05_1_Animations\YE_Run_f13.png";    label="AFTER CP05.1: Run f13 (Clean Hem)" },

    # Row 3: Airborne vs Fall_Loop Silhouette Distinction (f05 & f06)
    @{ path="$rev\05_Animations\YE_Jump_Airborne_f05.png";        label="BEFORE CP05: Airborne f05 (Flared)" },
    @{ path="$rev\06_CP05_1_Animations\YE_Jump_Airborne_f05.png"; label="AFTER CP05.1: Airborne f05 (Reach Up)" },
    @{ path="$rev\05_Animations\YE_Fall_Loop_f06.png";            label="BEFORE CP05: Fall f06 (Similar Arm)" },
    @{ path="$rev\06_CP05_1_Animations\YE_Fall_Loop_f06.png";     label="AFTER CP05.1: Fall f06 (Wing Brake)" },

    # Row 4: Jump_Start Crouch & Jump_Land Recovery (f04 & f04)
    @{ path="$rev\05_Animations\YE_Jump_Start_f04.png";           label="BEFORE CP05: JumpStart f04 (Pitch 20)" },
    @{ path="$rev\06_CP05_1_Animations\YE_Jump_Start_f04.png";    label="AFTER CP05.1: JumpStart f04 (Gaze Up)" },
    @{ path="$rev\05_Animations\YE_Jump_Land_f04.png";            label="BEFORE CP05: Land f04 (55 deg Bow!)" },
    @{ path="$rev\06_CP05_1_Animations\YE_Jump_Land_f04.png";     label="AFTER CP05.1: Land f04 (10 deg Level!)" }
)
New-GridSheet -OutPath "$rev\AETHER_CP05_1_BeforeAfter_Comparison.png" `
              -Title "AETHER CP05 vs CP05.1 — Before & After Animation Polish Comparison" `
              -Cols 4 -CellW 360 -CellH 360 -Items $compItems
