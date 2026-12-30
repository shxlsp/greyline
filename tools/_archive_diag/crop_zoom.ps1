Add-Type -AssemblyName System.Drawing
$d = 'C:\project\engine\greyline\reports\screenshots\final'
function CropZoom($src, $x, $y, $w, $h, $out) {
  $bmp = New-Object System.Drawing.Bitmap($src)
  Write-Output ("src size: " + $bmp.Width + "x" + $bmp.Height)
  $crop = $bmp.Clone([System.Drawing.Rectangle]::new($x, $y, $w, $h), $bmp.PixelFormat)
  $big = New-Object System.Drawing.Bitmap([int]($w*3), [int]($h*3))
  $g = [System.Drawing.Graphics]::FromImage($big)
  $g.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
  $g.DrawImage($crop, 0, 0, $big.Width, $big.Height)
  $big.Save($out, [System.Drawing.Imaging.ImageFormat]::Png)
}
CropZoom "$d\04_lobby_stash.png" 40 235 440 75 "$d\crop_stash_grid.png"
CropZoom "$d\15_inventory_bag.png" 85 195 150 80 "$d\crop_rig_grid.png"
