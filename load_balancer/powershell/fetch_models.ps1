# Downloads a model zip from Tapis Files over HTTPS and expands it into a fresh scratch folder.
# Prints the same JSON as stage_models.ps1 (root, fileCount). The token is never written to disk or output.
param(
    [Parameter(Mandatory)][string]$BaseUrl,
    [Parameter(Mandatory)][string]$SystemId,
    [Parameter(Mandatory)][string]$Path,
    [Parameter(Mandatory)][string]$Dest,
    [Parameter(Mandatory)][string]$Token,
    [string]$Sha256 = ''
)
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'  # the progress bar makes Invoke-WebRequest very slow on 5.1
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

$segments = ($Path.Trim('/') -split '/') | ForEach-Object { [uri]::EscapeDataString($_) }
$url = '{0}/v3/files/content/{1}/{2}' -f $BaseUrl.TrimEnd('/'), [uri]::EscapeDataString($SystemId), ($segments -join '/')
$destPath = if ([IO.Path]::IsPathRooted($Dest)) { $Dest } else { Join-Path $HOME $Dest }
$zipPath = Join-Path ([IO.Path]::GetTempPath()) ("tapis-{0}.zip" -f [guid]::NewGuid().ToString('N'))

$attempt = 0
while ($true) {
    $attempt++
    try {
        Invoke-WebRequest -Uri $url -Headers @{ 'X-Tapis-Token' = $Token } -OutFile $zipPath -UseBasicParsing
        break
    } catch {
        $status = if ($_.Exception.Response) { [int]$_.Exception.Response.StatusCode } else { 0 }
        # 4xx (bad token, missing file) will not fix itself; only connection errors and 5xx are retried.
        if (($status -ge 400 -and $status -lt 500) -or $attempt -ge 4) {
            throw "Download of $SystemId/$Path failed (HTTP $status): $($_.Exception.Message)"
        }
        Start-Sleep -Seconds (5 * $attempt)
    }
}
try {
    if ($Sha256) {
        $actual = (Get-FileHash -LiteralPath $zipPath -Algorithm SHA256).Hash
        if ($actual -ne $Sha256.ToUpper()) { throw "Checksum mismatch for $SystemId/${Path}: expected $Sha256, got $actual" }
    }
    if (Test-Path -LiteralPath $destPath) { Remove-Item -LiteralPath $destPath -Recurse -Force }
    Expand-Archive -LiteralPath $zipPath -DestinationPath $destPath -Force
} finally {
    Remove-Item -LiteralPath $zipPath -Force -ErrorAction SilentlyContinue
}
[pscustomobject]@{
    root = $destPath
    fileCount = (Get-ChildItem -LiteralPath $destPath -Recurse -File | Measure-Object).Count
} | ConvertTo-Json -Compress
