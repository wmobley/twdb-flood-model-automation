# Zips a folder and uploads it to Tapis Files over HTTPS. Prints the uploaded path and byte size as JSON.
# The token is never written to disk or output.
param(
    [Parameter(Mandatory)][string]$BaseUrl,
    [Parameter(Mandatory)][string]$SystemId,
    [Parameter(Mandatory)][string]$Path,
    [Parameter(Mandatory)][string]$Source,
    [Parameter(Mandatory)][string]$Token
)
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
Add-Type -AssemblyName System.Net.Http

$sourcePath = if ([IO.Path]::IsPathRooted($Source)) { $Source } else { Join-Path $HOME $Source }
if (-not (Test-Path -LiteralPath $sourcePath)) { throw "Source folder not found: $sourcePath" }
$segments = ($Path.Trim('/') -split '/') | ForEach-Object { [uri]::EscapeDataString($_) }
$url = '{0}/v3/files/ops/{1}/{2}' -f $BaseUrl.TrimEnd('/'), [uri]::EscapeDataString($SystemId), ($segments -join '/')
$zipPath = Join-Path ([IO.Path]::GetTempPath()) ("tapis-{0}.zip" -f [guid]::NewGuid().ToString('N'))

try {
    Compress-Archive -Path (Join-Path $sourcePath '*') -DestinationPath $zipPath -Force
    $size = (Get-Item -LiteralPath $zipPath).Length
    $attempt = 0
    while ($true) {
        $attempt++
        $client = New-Object System.Net.Http.HttpClient
        $client.Timeout = [TimeSpan]::FromMinutes(60)
        $stream = [IO.File]::OpenRead($zipPath)
        try {
            $client.DefaultRequestHeaders.Add('X-Tapis-Token', $Token)
            $form = New-Object System.Net.Http.MultipartFormDataContent
            $form.Add((New-Object System.Net.Http.StreamContent($stream)), 'file', ($Path -split '/')[-1])
            $response = $client.PostAsync($url, $form).GetAwaiter().GetResult()
            $status = [int]$response.StatusCode
            if ($response.IsSuccessStatusCode) { break }
            if (($status -ge 400 -and $status -lt 500) -or $attempt -ge 4) {
                throw "Upload to $SystemId/$Path failed (HTTP $status)"
            }
        } catch [System.Net.Http.HttpRequestException] {
            if ($attempt -ge 4) { throw "Upload to $SystemId/$Path failed: $($_.Exception.Message)" }
        } finally {
            $stream.Dispose(); $client.Dispose()
        }
        Start-Sleep -Seconds (5 * $attempt)
    }
} finally {
    Remove-Item -LiteralPath $zipPath -Force -ErrorAction SilentlyContinue
}
[pscustomobject]@{ path = $Path; bytes = $size } | ConvertTo-Json -Compress
