param([ValidateSet('up', 'down')][string]$Target = 'up')

$ErrorActionPreference = 'Stop'
$sourceRoot = Join-Path $PSScriptRoot 'camofox-browser'
$sourceFile = Join-Path $sourceRoot 'build.ps1'
$baseImageTag = 'camofox-browser:135.0.1-x86_64'
$imageTag = 'manti-camofox:135.0.1-x86_64'

if (-not (docker images -q $imageTag) -and (docker images -q $baseImageTag)) {
    docker build -t $imageTag -f (Join-Path $PSScriptRoot 'camofox-windows.Dockerfile') $PSScriptRoot
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}

# Avoid Windows PowerShell treating `docker stop` for a missing container as a
# terminating NativeCommandError in the upstream launcher.
if ($Target -eq 'up' -and (docker images -q $imageTag)) {
    if (docker ps -a -q -f 'name=^camofox-browser$') {
        docker rm -f camofox-browser | Out-Null
    }
    docker run -d --restart unless-stopped --name camofox-browser -p 9377:9377 $imageTag
    exit $LASTEXITCODE
}

$content = Get-Content -Raw -Encoding UTF8 $sourceFile

# Windows PowerShell 5.1 reads UTF-8-without-BOM scripts as ANSI. Execute the
# upstream launcher from an already decoded string and give it its real root.
$content = $content.Replace([char]0x2014, '-')
$rootAssignment = '$ProjectRoot = ' + "'" + $sourceRoot.Replace("'", "''") + "'"
$content = $content.Replace('$ProjectRoot = Split-Path -Parent $PSCommandPath', $rootAssignment)
& ([scriptblock]::Create($content)) -Target $Target

# The first run builds the upstream base image. Apply the compatibility layer
# and start it in a second, fast pass.
if ($Target -eq 'up' -and $LASTEXITCODE -eq 0) {
    docker build -t $imageTag -f (Join-Path $PSScriptRoot 'camofox-windows.Dockerfile') $PSScriptRoot
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    docker run -d --restart unless-stopped --name camofox-browser -p 9377:9377 $imageTag
}
