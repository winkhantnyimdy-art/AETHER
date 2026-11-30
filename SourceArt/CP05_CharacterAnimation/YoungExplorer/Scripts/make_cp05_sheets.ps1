# CP05 Contact Sheet Builder (uses built-in .NET System.Drawing)
Add-Type -AssemblyName System.Drawing

$rev = "C:\Users\jpas\Documents\all in one\AETHER\SourceArt\CP05_CharacterAnimation\YoungExplorer\Review"

function New-GridSheet {
    param(
        [string]$OutPath,
        [string]$Title,
        [int]$Cols,
        [int]$CellW,
        [int]$CellH,
        [array]$Items # array of @{ path=...; label=... }
    )
    $rows = [int][math]::Ceiling($Items.Count / [double]$Cols)
    $pad = 16
    $headerH = 64
    $labelH = 30
    $W = $pad + $Cols * ($CellW + $pad)
    $H = $headerH + $pad + $rows * ($CellH + $labelH + $pad)

    $bmp = New-Object System.Drawing.Bitmap($W, $H)
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $g.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::HighQuality
    $g.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
    $g.Clear([System.Drawing.Color]::FromArgb(255, 20, 22, 28))

    $titleFont = New-Object System.Drawing.Font("Segoe UI", 18, [System.Drawing.FontStyle]::Bold)
    $labelFont = New-Object System.Drawing.Font("Consolas", 11, [System.Drawing.FontStyle]::Bold)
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
        $g.DrawString($Items[$i].label, $labelFont, $white, $x + 8, $y + $CellH + 5)
    }

    $bmp.Save($OutPath, [System.Drawing.Imaging.ImageFormat]::Png)
    $g.Dispose()
    $bmp.Dispose()
    Write-Output "SAVED_SHEET $OutPath ($W x $H)"
}

# 1. Turnaround & Skeleton Overlay Contact Sheet (4x2)
$turnItems = @(
    @{ path="$rev\01_Baseline\Baseline_Front.png";             label="01 Front (-Y)" },
    @{ path="$rev\01_Baseline\Baseline_ThreeQuarter.png";      label="02 Three-Quarter Front" },
    @{ path="$rev\01_Baseline\Baseline_Left.png";              label="03 Left Side (+X)" },
    @{ path="$rev\01_Baseline\Baseline_Back.png";              label="04 Back (+Y)" },
    @{ path="$rev\01_Baseline\Baseline_RearThreeQuarter.png";  label="05 Rear Three-Quarter" },
    @{ path="$rev\02_Armature\RigOverlay_Front.png";           label="06 Rig X-Ray Front (26 bones)" },
    @{ path="$rev\02_Armature\RigOverlay_Left.png";            label="07 Rig X-Ray Side (IK + Roll)" },
    @{ path="$rev\02_Armature\RigOverlay_ThreeQuarter.png";    label="08 Rig X-Ray Three-Quarter" }
)
New-GridSheet -OutPath "$rev\AETHER_CP05_Turnaround_ContactSheet.png" `
              -Title "AETHER CP05 — Young Explorer Turnaround & Humanoid Armature Overlay" `
              -Cols 4 -CellW 420 -CellH 420 -Items $turnItems

# 2. Deformation QA Contact Sheet (4x2)
$defItems = @(
    @{ path="$rev\04_DeformationQA\01_Shoulder_Elevation_Rotation.png"; label="01 Shoulder Elev/Rot (r=1.65)" },
    @{ path="$rev\04_DeformationQA\02_Elbow_Bending.png";               label="02 Elbow Bend 55 deg (r=1.85)" },
    @{ path="$rev\04_DeformationQA\03_Wrist_Rotation.png";              label="03 Wrist Rotation (r=1.44)" },
    @{ path="$rev\04_DeformationQA\04_Torso_Bend_Twist.png";            label="04 Torso Bend/Twist (r=1.40)" },
    @{ path="$rev\04_DeformationQA\05_Hip_Movement_Stride.png";         label="05 Hip Stride (r=2.03)" },
    @{ path="$rev\04_DeformationQA\06_Knee_Bending.png";                label="06 Knee Bend (r=1.19)" },
    @{ path="$rev\04_DeformationQA\07_Ankle_Rotation.png";              label="07 Ankle & Toe Rot (r=1.81)" },
    @{ path="$rev\04_DeformationQA\08_Head_Turn_Tilt.png";              label="08 Head Turn/Tilt (r=1.34)" }
)
New-GridSheet -OutPath "$rev\AETHER_CP05_DeformationQA_ContactSheet.png" `
              -Title "AETHER CP05 — Phase 04 Joint Deformation QA (8 Articulation Tests)" `
              -Cols 4 -CellW 420 -CellH 420 -Items $defItems

# 3. Locomotion & Jump Animations Contact Sheet (4 cols x 7 rows = 28 frames)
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
            path  = "$rev\05_Animations\${aName}_f${fStr}.png"
            label = "$aName f$fStr ($tag)"
        }
    }
}
New-GridSheet -OutPath "$rev\AETHER_CP05_Animations_ContactSheet.png" `
              -Title "AETHER CP05 — 7 Locomotion & Jump Actions Keyframe Matrix (24 FPS)" `
              -Cols 4 -CellW 340 -CellH 340 -Items $animItems
