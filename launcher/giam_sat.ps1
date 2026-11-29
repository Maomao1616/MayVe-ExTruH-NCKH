# VMU PlotterPen - giam sat duong ham Cloudflare (them 29/11/2026, chu du an yeu cau).
# Vi sao: start.ps1 chi bat cloudflared MOT LAN. Chet giua chung thi ESP chi thay HTTP 502 va khong ai mo lai (PC treo o nha).
# Viec lam: moi 30 giay kiem cloudflared (dung ten duong ham trong data\mang.txt) con chay khong; chet thi bat lai.
# start.ps1 goi script nay chay an. stop.ps1 tat no TRUOC khi tat cloudflared (neu khong no bat lai ngay).
# Ghi data\tunnel-giam-sat.txt (moi lan bat lai); loi cloudflared lan truoc giu o data\tunnel-loi.truoc.txt.
# Chi ASCII. Chay thu khong dong gi:  powershell -File launcher\giam_sat.ps1 -DryRun
param([switch]$DryRun)

$root = Split-Path $PSScriptRoot -Parent
$port = 8000
. (Join-Path $PSScriptRoot "tunnel.ps1")

$CHECK_S = 30          # kiem moi chung nay giay
$FIRST_WAIT_S = 20     # cho start.ps1 bat xong cloudflared lan dau
$FAST_S = 120          # bat lai ma chet trong chung nay giay = "chet nhanh"
$FAST_MAX = 5          # chet nhanh chung nay lan lien tiep thi nghi lau, khong bat lai lien tuc
$REST_S = 600          # nghi bao lau

$logFile = Join-Path $root "data\tunnel-giam-sat.txt"
function Write-Sup([string]$msg) {
  $line = (Get-Date -Format "yyyy-MM-dd HH:mm:ss") + " " + $msg
  if ($DryRun) { Write-Host $line; return }
  try {
    Add-Content -Path $logFile -Value $line -Encoding ASCII
    if ((Get-Item $logFile).Length -gt 200KB) { Set-Content -Path $logFile -Value (Get-Content $logFile -Tail 200) -Encoding ASCII }
  } catch {}
}

$tunnel = Get-PlotterTunnelName $root
if (-not $tunnel) {
  if ($DryRun) { Write-Host "Khong co dong tunnel= trong data\mang.txt: khong co gi de giam sat." }
  exit 0
}

if (-not $DryRun) {
  # Chi mot ban giam sat chay: ban thu hai (bam icon lan nua) thoat ngay.
  $mutex = New-Object System.Threading.Mutex($false, "VMU-PlotterPen-giam-sat")
  if (-not $mutex.WaitOne(0)) { exit 0 }
  Write-Sup "giam sat bat dau (PID $PID)"
  Start-Sleep -Seconds $FIRST_WAIT_S
}

$lastRestart = $null
$fast = 0
while ($true) {
  $p = Get-PlotterTunnelProc $tunnel
  if ($p) {
    if ($DryRun) { Write-Host "cloudflared dang chay (PID $($p.ProcessId)): khong can lam gi." }
  } else {
    if ($DryRun) {
      Write-Host "cloudflared KHONG chay: ban that se bat lai bang Start-PlotterTunnel."
      $cmd = Resolve-PlotterTunnelCmd $root $port $tunnel
      if ($cmd) { Write-Host ("Tim thay cloudflared.exe: " + (Test-Path $cmd.Exe) + "; so doi so: " + $cmd.ArgList.Count) } else { Write-Host "KHONG tim thay cloudflared.exe." }
    } else {
      $now = Get-Date
      if ($lastRestart -and (($now - $lastRestart).TotalSeconds -lt $FAST_S)) { $fast++ } else { $fast = 1 }
      if ($fast -ge $FAST_MAX) {
        Write-Sup "cloudflared chet nhanh $fast lan lien tiep: nghi $REST_S giay roi thu lai (xem data\tunnel-loi.truoc.txt)"
        $fast = 0
        $lastRestart = Get-Date
        Start-Sleep -Seconds $REST_S
        continue
      }
      Write-Sup "cloudflared khong chay -> bat lai (lan $fast)"
      $np = Start-PlotterTunnel $root $port $tunnel
      $lastRestart = Get-Date
      if (-not $np) {
        Write-Sup "KHONG tim thay cloudflared.exe: khong bat lai duoc"
      } else {
        Start-Sleep -Seconds 5
        if ($np.HasExited) { Write-Sup "cloudflared thoat ngay sau khi bat (ma $($np.ExitCode)); xem data\tunnel-loi.txt" }
        else { Write-Sup "da bat lai (PID $($np.Id))" }
      }
    }
  }
  if ($DryRun) { break }
  Start-Sleep -Seconds $CHECK_S
}
