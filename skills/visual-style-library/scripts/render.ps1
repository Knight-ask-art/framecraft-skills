param([string]$Catalog = "$PSScriptRoot/../assets/cards.json", [string]$Destination = "$PSScriptRoot/../assets")
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
$cards = Get-Content -LiteralPath $Catalog -Raw -Encoding UTF8 | ConvertFrom-Json
$seen = @{}
foreach ($card in $cards) {
    $id = $card.id
    if ($id -cnotmatch '^[a-z][a-z0-9-]{0,47}$' -or $seen.ContainsKey($id) -or $id.EndsWith('-tone')) { throw "Invalid id $id" }
    $seen[$id] = $true
    if ($card.colors.Count -ne $card.weights.Count -or $card.colors.Count -lt 2 -or
        ($card.weights | Measure-Object -Sum).Sum -ne 100) { throw "Invalid proportions $id" }
    foreach ($w in $card.weights) { if ("$w" -notmatch '^[1-9][0-9]?$') { throw "Invalid weight $id" } }
    foreach ($c in $card.colors) { if ($c -notmatch '^#[a-f0-9]{6}$') { throw "Invalid color $id" } }
    foreach ($suffix in '', '-tone') {
        $path = Join-Path $Destination "$id$suffix.png"
        if (Test-Path -LiteralPath $path) { throw "Already exists $path" }
    }
}
[IO.Directory]::CreateDirectory($ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($Destination)) | Out-Null
foreach ($card in $cards) {
    $colors = @($card.colors | ForEach-Object { [Drawing.ColorTranslator]::FromHtml($_) })
    foreach ($suffix in '', '-tone') {
        $bmp = [Drawing.Bitmap]::new(1000,400)
        $g = [Drawing.Graphics]::FromImage($bmp)
        try {
            $x = 0
            for ($i=0; $i -lt $colors.Count; $i++) {
                $width = 10 * $card.weights[$i]
                $rect = [Drawing.Rectangle]::new($x,0,$width,400)
                if ($suffix) {
                    $next = $colors[[Math]::Min(($i+1),($colors.Count-1))]
                    $brush = [Drawing.Drawing2D.LinearGradientBrush]::new([Drawing.Point]::new($x,0),[Drawing.Point]::new(($x+$width),0),$colors[$i],$next)
                    $brush.WrapMode = [Drawing.Drawing2D.WrapMode]::TileFlipX
                } else { $brush = [Drawing.SolidBrush]::new($colors[$i]) }
                try { $g.FillRectangle($brush,$rect) } finally { $brush.Dispose() }
                $x += $width
            }
            $file = Join-Path (Resolve-Path -LiteralPath $Destination).Path "$($card.id)$suffix.png"
            $bmp.Save($file,[Drawing.Imaging.ImageFormat]::Png)
        } finally { $g.Dispose(); $bmp.Dispose() }
    }
}
