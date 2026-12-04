# build.ps1 -- bien dich (va nap neu chi dinh cong) ma ESP32-S3 cau noi (esp.ino). NGUOI chay, khong phai AI.
#
#   powershell -ExecutionPolicy Bypass -File firmware\esp\build.ps1 -Setup         # lan dau: tai arduino-cli + loi esp32 + thu vien
#   powershell -ExecutionPolicy Bypass -File firmware\esp\build.ps1 -NewKey        # tao chia khoa: data\esp_key.txt + firmware\esp\bi_mat.h
#   powershell -ExecutionPolicy Bypass -File firmware\esp\build.ps1                # chi bien dich (kiem loi)
#   powershell -ExecutionPolicy Bypass -File firmware\esp\build.ps1 -Port COM7     # bien dich roi NAP xuong ESP o COM7
#
# Tai tu nguon chinh thuc: github.com/arduino/arduino-cli (ban 1.1.1) va espressif.github.io (loi esp32).
# arduino-cli dat o %USERPROFILE%\arduino-cli (ngoai repo). Khong in chia khoa ra man hinh.
#   powershell -ExecutionPolicy Bypass -File firmware\esp\build.ps1 -Certs         # sinh lai firmware\esp\chung_chi.h tu kho chung chi Windows
param(
  [switch]$Certs,
  [switch]$Setup,
  [switch]$NewKey,
  [switch]$Force,
  [string]$Port = ""
)
$ErrorActionPreference = "Stop"

$Here    = $PSScriptRoot
$Root    = Split-Path (Split-Path $Here -Parent) -Parent
$CliDir  = Join-Path $env:USERPROFILE "arduino-cli"
$Cli     = Join-Path $CliDir "arduino-cli.exe"
$CliUrl  = "https://github.com/arduino/arduino-cli/releases/download/v1.1.1/arduino-cli_1.1.1_Windows_64bit.zip"
$CoreUrl = "https://espressif.github.io/arduino-esp32/package_esp32_index.json"
$Core    = "esp32:esp32@3.0.7"
$Libs    = @("WebSockets@2.6.1", "ArduinoJson@7.2.0")
# ESP32-S3 N16R8: PSRAM octal (opi), flash 16 MB, cong USB lam Serial (xem log). Kiem tuy chon: arduino-cli board details -b esp32:esp32:esp32s3
$Fqbn    = "esp32:esp32:esp32s3:PSRAM=opi,FlashSize=16M,CDCOnBoot=cdc,PartitionScheme=app3M_fat9M_16MB"

function Invoke-Cli {
  & $Cli @args
  if ($LASTEXITCODE -ne 0) { throw "arduino-cli $($args -join ' ') failed ($LASTEXITCODE)" }
}

if ($Certs) {
  # Chung chi GOC (cong khai, khong bi mat) ma ESP tin de xac minh may chu Cloudflare.
  # Lay tu kho goc cua Windows (LocalMachine\Root), khong go tay. Cloudflare Universal SSL co the doi giua
  # Let's Encrypt / Google Trust Services / SSL.com: lay ca LE va SSL.com co san trong kho.
  $want = @("CN=ISRG Root X1,", "CN=ISRG Root X2,", "CN=SSL.com Root Certification Authority RSA,", "CN=SSL.com Root Certification Authority ECC,")
  $sb = New-Object System.Text.StringBuilder
  [void]$sb.AppendLine("// chung_chi.h -- SINH TU DONG boi: firmware\esp\build.ps1 -Certs  (khong sua tay)")
  [void]$sb.AppendLine("// Chung chi goc CONG KHAI (khong bi mat) lay tu kho goc Windows ngay " + (Get-Date -Format "yyyy-MM-dd") + ".")
  [void]$sb.AppendLine("// ESP chi noi may chu khi chuoi chung chi cua ten mien dan ve mot trong cac goc nay.")
  [void]$sb.AppendLine("#pragma once")
  [void]$sb.AppendLine("static const char SERVER_CA[] =")
  foreach ($w in $want) {
    $c = Get-ChildItem Cert:\LocalMachine\Root | Where-Object { ($_.Subject + ",") -like ($w + "*") } | Sort-Object NotAfter -Descending | Select-Object -First 1
    if ($null -eq $c) { Write-Host "Not in Windows store, skipped: $w"; continue }
    [void]$sb.AppendLine("// " + $c.Subject.Split(",")[0] + " | het han " + $c.NotAfter.ToString("yyyy-MM-dd") + " | SHA1 " + $c.Thumbprint)
    $b64 = [Convert]::ToBase64String($c.RawData)
    [void]$sb.AppendLine('"-----BEGIN CERTIFICATE-----\n"')
    for ($i = 0; $i -lt $b64.Length; $i += 64) {
      [void]$sb.AppendLine('"' + $b64.Substring($i, [Math]::Min(64, $b64.Length - $i)) + '\n"')
    }
    [void]$sb.AppendLine('"-----END CERTIFICATE-----\n"')
  }
  [void]$sb.AppendLine(";")
  [System.IO.File]::WriteAllText((Join-Path $Here "chung_chi.h"), $sb.ToString(), (New-Object System.Text.UTF8Encoding($false)))
  Write-Host "Wrote firmware\esp\chung_chi.h"
  if (-not $Setup -and -not $NewKey -and $Port -eq "") { return }
}

if ($Setup) {
  if (-not (Test-Path $Cli)) {
    New-Item -ItemType Directory -Force $CliDir | Out-Null
    $zip = Join-Path $CliDir "cli.zip"
    Write-Host "Downloading arduino-cli 1.1.1 ..."
    Invoke-WebRequest -Uri $CliUrl -OutFile $zip -UseBasicParsing
    Expand-Archive -Path $zip -DestinationPath $CliDir -Force
    Remove-Item $zip
  }
  Invoke-Cli config init --overwrite --additional-urls $CoreUrl
  Invoke-Cli core update-index
  Write-Host "Installing $Core (about 1 GB, takes a while) ..."
  Invoke-Cli core install $Core
  foreach ($lib in $Libs) { Invoke-Cli lib install $lib }
  Write-Host "Setup done."
}

if ($NewKey) {
  $keyFile = Join-Path $Root "data\esp_key.txt"
  $hFile   = Join-Path $Here "bi_mat.h"
  if (((Test-Path $keyFile) -or (Test-Path $hFile)) -and -not $Force) {
    throw "data\esp_key.txt or firmware\esp\bi_mat.h already exists. Use -Force to replace BOTH (old ESP must be re-flashed)."
  }
  $chars = "abcdefghijkmnpqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789".ToCharArray()
  $rng = [System.Security.Cryptography.RandomNumberGenerator]::Create()
  $bytes = New-Object byte[] 32
  $rng.GetBytes($bytes)
  $key = -join ($bytes | ForEach-Object { $chars[$_ % $chars.Length] })
  New-Item -ItemType Directory -Force (Split-Path $keyFile) | Out-Null
  [System.IO.File]::WriteAllText($keyFile, $key + "`n", (New-Object System.Text.UTF8Encoding($false)))
  $tmpl = [System.IO.File]::ReadAllText((Join-Path $Here "bi_mat.example.h"))
  $tmpl = $tmpl.Replace('"dan-chia-khoa-o-day"', '"' + $key + '"')
  [System.IO.File]::WriteAllText($hFile, $tmpl, (New-Object System.Text.UTF8Encoding($false)))
  Write-Host "Key written to data\esp_key.txt and firmware\esp\bi_mat.h (not shown). Now edit WIFI_SSID / WIFI_PASS / SERVER_HOST in firmware\esp\bi_mat.h."
  if (-not $Setup -and $Port -eq "") { return }
}

if (-not (Test-Path $Cli)) { throw "arduino-cli not found. Run: firmware\esp\build.ps1 -Setup" }
if (-not (Test-Path (Join-Path $Here "bi_mat.h"))) { throw "firmware\esp\bi_mat.h missing. Run: firmware\esp\build.ps1 -NewKey, then fill Wi-Fi / server." }

$out = Join-Path $Here "build"
Write-Host "Compiling for $Fqbn ..."
Invoke-Cli compile --fqbn $Fqbn --output-dir $out $Here
Write-Host "Compiled: $out"

if ($Port -ne "") {
  Write-Host "Uploading to $Port ... (ESP only; MKS is NOT touched)"
  Invoke-Cli upload -p $Port --fqbn $Fqbn --input-dir $out $Here
  Write-Host "Upload done. Serial log: arduino-cli monitor -p $Port -c baudrate=115200"
}
