param([string]$ReviewDirectory)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
if (-not $ReviewDirectory) { throw 'Pass the existing Review directory.' }
$OutputPath = [System.IO.Path]::Combine($ReviewDirectory, 'AETHER_CP01_C_Visual_Review_ContactSheet.png')
if ([System.IO.File]::Exists($OutputPath)) { throw "Refusing to overwrite $OutputPath" }

$Views = @(
    @{Number='01'; Tag='COMPOSITION'; Title='Cinematic sunset assembly'; File='sunset_composition.png'; Note='Linked-data preview; not a finished Unity environment.'},
    @{Number='02'; Tag='MAIN ISLAND'; Title='Silhouette and floating underside'; File='island_side_validation.png'; Note='Review cliff bands, rear features and pointed underside.'},
    @{Number='03'; Tag='A / TERRAIN COLLECTION'; Title='Island and reusable terrain kit'; File='terrain_overview.png'; Note='Organic base, cliffs, ledges, grass sections and stone spire.'},
    @{Number='04'; Tag='B / FOREST COLLECTION'; Title='Pines and forest-floor assets'; File='forest_overview.png'; Note='Tall, wide and young pines, sapling and five small props.'},
    @{Number='05'; Tag='C / NATURAL PROPS'; Title='Rocks, roots and ground debris'; File='natural_overview.png'; Note='Review faceting, moss coverage and silhouette variation.'},
    @{Number='06'; Tag='D / EXPLORATION COLLECTION'; Title='Wooden structures and path kit'; File='exploration_overview.png'; Note='Bridge, sign, fence, lantern, paths, bench and lookout.'},
    @{Number='07'; Tag='E / ATMOSPHERIC GEOMETRY'; Title='Clouds, islands and waterfall'; File='atmosphere_overview.png'; Note='Opaque stylized geometry; no volumetrics or water effects.'},
    @{Number='08'; Tag='TERRAIN MODULE DETAIL'; Title='Cliffs, ledges and small island'; File='terrain_modules_overview.png'; Note='Overlap-dressed modules, not seamless snap-together terrain.'},
    @{Number='09'; Tag='FOREST PROP DETAIL'; Title='Bush, grass, flowers, log and stump'; File='forest_detail_overview.png'; Note='Existing overview retained at its original framing.'},
    @{Number='10'; Tag='REVIEW DETAIL / WATERFALL'; Title='Waterfall close-up'; File='Details/waterfall_closeup.png'; Note='Weakest asset: static opaque ribbons; no foam or animation.'},
    @{Number='11'; Tag='REVIEW DETAIL / CLOUDS'; Title='Cloud silhouette close-up'; File='Details/clouds_closeup.png'; Note='Chunky faceted puffs; intended for distant placement.'},
    @{Number='12'; Tag='REVIEW DETAIL / CLIFF RIM'; Title='Upper cliff band and rock ribs'; File='Details/cliff_rim_closeup.png'; Note='Intentional close crop: inspect graphic banding and joins.'},
    @{Number='13'; Tag='REVIEW DETAIL / SMALL FOLIAGE'; Title='Grass and optimized wildflowers'; File='forest_micro_detail.png'; Note='Angular solid geometry; no wind, animation or LODs.'}
)
foreach ($v in $Views) {
    $path = [System.IO.Path]::Combine($ReviewDirectory, $v.File.Replace('/', [System.IO.Path]::DirectorySeparatorChar))
    if (-not [System.IO.File]::Exists($path)) { throw "Missing source image: $path" }
}
function C([string]$Hex) { return [System.Drawing.ColorTranslator]::FromHtml($Hex) }
function F([single]$Size, [bool]$Bold=$false) {
    $style = if ($Bold) { [System.Drawing.FontStyle]::Bold } else { [System.Drawing.FontStyle]::Regular }
    return [System.Drawing.Font]::new('Segoe UI', $Size, $style, [System.Drawing.GraphicsUnit]::Pixel)
}
$Fonts = @{Hero=(F 69 $true); Subtitle=(F 28); Tag=(F 23 $true); Title=(F 34 $true); Caption=(F 25); NotesHeading=(F 42 $true); Notes=(F 31); Small=(F 24)}
$Ink = [System.Drawing.SolidBrush]::new((C '#203139'))
$Muted = [System.Drawing.SolidBrush]::new((C '#5B686D'))
$Amber = [System.Drawing.SolidBrush]::new((C '#9E4D22'))
$CardBrush = [System.Drawing.SolidBrush]::new((C '#FFFEFA'))
$ImageMat = [System.Drawing.SolidBrush]::new((C '#283339'))
$Line = [System.Drawing.Pen]::new((C '#D4D6D1'), 2)
$Format = [System.Drawing.StringFormat]::new()
$Format.Trimming = [System.Drawing.StringTrimming]::EllipsisWord
$Bitmap = [System.Drawing.Bitmap]::new(3600, 4560, [System.Drawing.Imaging.PixelFormat]::Format24bppRgb)
$Bitmap.SetResolution(180,180)
$G = [System.Drawing.Graphics]::FromImage($Bitmap)
$G.Clear((C '#ECEDE7'))
$G.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::HighQuality
$G.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
$G.PixelOffsetMode = [System.Drawing.Drawing2D.PixelOffsetMode]::HighQuality
$G.TextRenderingHint = [System.Drawing.Text.TextRenderingHint]::AntiAliasGridFit
function Text([string]$Value, $Font, $Brush, [single]$X, [single]$Y, [single]$W, [single]$H) {
    $G.DrawString($Value, $Font, $Brush, [System.Drawing.RectangleF]::new($X,$Y,$W,$H), $Format)
}
try {
    Text 'AETHER / CP01-C' $Fonts.Hero $Ink 56 34 2400 93
    Text 'FINAL VISUAL REVIEW  /  SAVED LIBRARY v002' $Fonts.Tag $Muted 2420 52 1124 42
    Text 'Five asset collections, island composition and candid close-ups of the weaker areas.' $Fonts.Subtitle $Muted 60 131 3400 47
    $CardW=1144; $CardH=824; $Gap=28; $Top=208
    for ($i=0; $i -lt $Views.Count; $i++) {
        $v=$Views[$i]; $col=$i % 3; $row=[math]::Floor($i/3)
        [single]$x=56+$col*($CardW+$Gap); [single]$y=$Top+$row*($CardH+$Gap)
        $G.FillRectangle($CardBrush, $x,$y,$CardW,$CardH)
        $G.DrawRectangle($Line, $x,$y,$CardW,$CardH)
        $tagBrush = if ($v.Tag.StartsWith('REVIEW DETAIL')) { $Amber } else { $Muted }
        Text ($v.Number+'  /  '+$v.Tag) $Fonts.Tag $tagBrush ($x+22) ($y+15) ($CardW-44) 35
        Text $v.Title $Fonts.Title $Ink ($x+22) ($y+50) ($CardW-44) 51
        [single]$ix=$x+14; [single]$iy=$y+111; [single]$iw=$CardW-28; [single]$ih=630
        $G.FillRectangle($ImageMat, $ix,$iy,$iw,$ih)
        $path=[System.IO.Path]::Combine($ReviewDirectory, $v.File.Replace('/',[System.IO.Path]::DirectorySeparatorChar))
        $Image=[System.Drawing.Image]::FromFile($path)
        try {
            $ratio=[math]::Min($iw/$Image.Width, $ih/$Image.Height)
            [single]$dw=$Image.Width*$ratio; [single]$dh=$Image.Height*$ratio
            $dest=[System.Drawing.RectangleF]::new($ix+($iw-$dw)/2,$iy+($ih-$dh)/2,$dw,$dh)
            $G.DrawImage($Image,$dest)
        } finally { $Image.Dispose() }
        Text $v.Note $Fonts.Caption $Muted ($x+22) ($y+758) ($CardW-44) 61
    }
    # The remaining two cells form a readable review-notes panel, not another image.
    [single]$nx=1228; [single]$ny=3616; [single]$nw=2316
    $G.FillRectangle($CardBrush,$nx,$ny,$nw,$CardH)
    $G.DrawRectangle($Line,$nx,$ny,$nw,$CardH)
    Text 'REVIEW NOTES / NO PRODUCTION CHANGES' $Fonts.Tag $Amber ($nx+32) ($ny+24) ($nw-64) 40
    Text 'What needs a judgment call' $Fonts.NotesHeading $Ink ($nx+32) ($ny+77) ($nw-64) 66
    $bullets=@(
        'Waterfall: source geometry only, not a finished close-up water effect.',
        'Clouds: deliberately chunky and opaque; evaluate at intended viewing distance.',
        'Island: broad open plateau and strongly graphic cliff bands; assess the silhouette.',
        'Small foliage: angular low-cost geometry; no wind, animation or LOD transitions.'
    )
    for ($j=0; $j -lt $bullets.Count; $j++) {
        Text ('- '+$bullets[$j]) $Fonts.Notes $Ink ($nx+32) ($ny+162+$j*83) ($nw-64) 75
    }
    Text 'SCOPE AND PROVENANCE' $Fonts.Tag $Muted ($nx+32) ($ny+526) ($nw-64) 39
    Text '10 existing evidence PNGs copied byte-for-byte. Three new detail renders were made from saved v002 in a separate background Blender process. Images are fitted without cropping, except the explicitly labeled cliff detail.' $Fonts.Subtitle $Muted ($nx+32) ($ny+574) ($nw-64) 117
    Text 'No model edits. No .blend save. No Unity changes. No CP01-D or integration work.' $Fonts.Notes $Ink ($nx+32) ($ny+713) ($nw-64) 78
    Text 'SOURCE: AETHER_CP01_C_AssetLibrary_v002.blend  |  Full-resolution originals and detail images are included beside this contact sheet.' $Fonts.Small $Muted 60 4483 3470 44
    $Bitmap.Save($OutputPath, [System.Drawing.Imaging.ImageFormat]::Png)
    [Console]::WriteLine("CONTACT_SHEET: $OutputPath")
    [Console]::WriteLine('DIMENSIONS: 3600 x 4560 px; 13 labeled image panels; one review-notes panel')
} finally {
    $G.Dispose(); $Bitmap.Dispose(); $Format.Dispose(); $Line.Dispose()
    foreach ($font in $Fonts.Values) { $font.Dispose() }
    foreach ($brush in @($Ink,$Muted,$Amber,$CardBrush,$ImageMat)) { $brush.Dispose() }
}
