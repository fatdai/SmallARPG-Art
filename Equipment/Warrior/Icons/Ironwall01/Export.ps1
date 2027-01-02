# 在新的输出目录中导出 Unity 使用的透明小图。保留原图，FFmpeg 等比缩放并统一留白。
param([Parameter(Mandatory=$true)][string]$Destination)
$ErrorActionPreference = 'Stop'
$source = Join-Path $PSScriptRoot 'Source'
$targets = Get-ChildItem -LiteralPath $source -File -Filter 'item.set.warrior.ironwall.*.png'
if ($targets.Count -ne 8) { throw 'Expected eight source icons.' }
if (!(Test-Path -LiteralPath $Destination)) { New-Item -ItemType Directory -Path $Destination | Out-Null }
foreach ($item in $targets) {
    # 从源图读出半透明边缘内侧的外接矩形。较淡的像素跟随主体保留。
    $bounds = & python -B -c "from PIL import Image; import sys; im=Image.open(sys.argv[1]); assert im.mode=='RGBA' and im.width==im.height>=1024; print(*im.getchannel('A').point(lambda a: 255 if a>=128 else 0).getbbox())" $item.FullName
    if ($LASTEXITCODE) { throw "Invalid source $($item.Name)" }
    $left,$top,$right,$bottom = [int[]]($bounds -split ' ')
    $side = [int][Math]::Ceiling([Math]::Max(($right-$left),($bottom-$top)) / 0.88)
    $x = [int](($left+$right-$side) / 2) + 128
    $y = [int](($top+$bottom-$side) / 2) + 128
    $output = Join-Path $Destination $item.Name
    # 预乘透明度后再缩放，避免透明区域的底色渗到边缘。
    $filter = "format=rgba,pad=iw+256:ih+256:128:128:color=black@0,crop=${side}:${side}:${x}:${y},format=gbrap,premultiply=inplace=1,scale=256:256:flags=lanczos+accurate_rnd,format=gbrap,unpremultiply=inplace=1,format=rgba"
    & ffmpeg -nostdin -v error -n -i $item.FullName -vf $filter -frames:v 1 -update 1 $output
    if ($LASTEXITCODE) { throw "Export failed $output" }
    Write-Output $item.Name
}
