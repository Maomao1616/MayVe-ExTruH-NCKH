# VMU PlotterPen - ham dung chung cho duong ham Cloudflare (tach tu start.ps1 ngay 29/11/2026).
# start.ps1 dung de bat lan dau; giam_sat.ps1 dung de bat lai khi cloudflared chet.
# Nap bang dot-source (. tunnel.ps1): chi DINH NGHIA HAM, khong chay gi. Chi ASCII.

# Ten duong ham trong data\mang.txt (dong tunnel=...). Khong co thi $null.
function Get-PlotterTunnelName([string]$root) {
  $netFile = Join-Path $root "data\mang.txt"
  if (-not (Test-Path $netFile)) { return $null }
  foreach ($line in Get-Content $netFile) {
    if ($line -match '^\s*tunnel\s*=\s*([A-Za-z0-9._-]+)\s*$') { return $Matches[1] }
  }
  return $null
}

# Tien trinh cloudflared dang chay DUNG ten duong ham (khong dung tien trinh khac). Khong co thi $null.
function Get-PlotterTunnelProc([string]$tunnel) {
  Get-CimInstance Win32_Process -Filter "Name='cloudflared.exe'" -ErrorAction SilentlyContinue |
    Where-Object { $_.CommandLine -match ('\btunnel\b.*\brun\b.*\b' + [regex]::Escape($tunnel) + '(\s|$)') } |
    Select-Object -First 1
}

# Tim cloudflared.exe + chia khoa, ra lenh can chay (CHUA chay gi). Tra @{ Exe = ...; ArgList = ... } hoac $null.
function Resolve-PlotterTunnelCmd([string]$root, [int]$port, [string]$tunnel) {
  # May mang theo (SSD): launcher\cloudflared.exe + chia khoa data\cloudflared\*.json -> chay thang bang chia khoa, khong can config.yml.
  # May chinh: cloudflared da cai + config.yml o thu muc nguoi dung (cach cu, giu lam du phong).
  $cf = Join-Path $PSScriptRoot "cloudflared.exe"
  if (-not (Test-Path $cf)) { $g = Get-Command cloudflared -ErrorAction SilentlyContinue; $cf = if ($g) { $g.Source } else { $null } }
  $key = Get-ChildItem (Join-Path $root "data\cloudflared") -Filter *.json -File -ErrorAction SilentlyContinue | Select-Object -First 1
  # Ban mang theo (cung thu muc launcher, thuong nam tren SSD USB): chep sang thu muc tam cua may roi chay o do, vi chay thang
  # tu USB ma nguon USB yeu thi tep 55 MB bi doc sai -> cloudflared sap luc khoi dong. Chep hong / dang bi dung thi chay ban goc.
  if ($cf -eq (Join-Path $PSScriptRoot "cloudflared.exe")) {
    try {
      $tmpDir = Join-Path $env:TEMP "vmu-plotterpen"
      New-Item -ItemType Directory -Force -Path $tmpDir | Out-Null
      $local = Join-Path $tmpDir "cloudflared.exe"
      $src = Get-Item $cf
      $same = (Test-Path $local) -and ((Get-Item $local).Length -eq $src.Length) -and ((Get-Item $local).LastWriteTimeUtc -eq $src.LastWriteTimeUtc)
      if (-not $same) { Copy-Item $cf $local -Force }
      $dst = Get-Item $local
      if (($dst.Length -eq $src.Length) -and ($dst.LastWriteTimeUtc -eq $src.LastWriteTimeUtc)) { $cf = $local }
    } catch {}
  }
  if (-not $cf) { return $null }
  $cfArgs = if ($key) { @("tunnel","--no-autoupdate","run","--cred-file",$key.FullName,"--url","http://localhost:$port",$tunnel) } else { @("tunnel","run",$tunnel) }
  return @{ Exe = $cf; ArgList = $cfArgs }
}

# Giu ban ghi loi LAN TRUOC (tunnel-loi.txt -> tunnel-loi.truoc.txt) de khong mat nguyen nhan khi bat lai.
function Save-OldLog([string]$path) {
  try {
    if ((Test-Path $path) -and ((Get-Item $path).Length -gt 0)) {
      Move-Item $path ($path -replace '\.txt$', '.truoc.txt') -Force
    }
  } catch {}
}

# Bat cloudflared an, ghi loi vao data\tunnel-loi.txt. Tra tien trinh, hoac $null neu khong tim thay cloudflared.exe.
function Start-PlotterTunnel([string]$root, [int]$port, [string]$tunnel) {
  $cmd = Resolve-PlotterTunnelCmd $root $port $tunnel
  if (-not $cmd) { return $null }
  $log = Join-Path $root "data\tunnel-loi.txt"
  Save-OldLog $log
  return Start-Process $cmd.Exe -PassThru -WindowStyle Hidden -ArgumentList $cmd.ArgList -RedirectStandardError $log
}
