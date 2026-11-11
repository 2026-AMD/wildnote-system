# Moi tunnel ngrok voi STATIC domain den gateway :8000.
# Hostname khong doi qua moi lan restart -> redirect_uri da dang ky o Google/
# Facebook Console van dung. Thay doi DOMAIN neu ban claim domain khac.
param(
    [string]$Domain = "unexcessive-previsible-susie.ngrok-free.dev",
    [int]$Port = 8000
)

$ErrorActionPreference = "Stop"

if (-not (Get-Command ngrok -ErrorAction SilentlyContinue)) {
    Write-Error "ngrok khong tim thay trong PATH. Cai tu https://ngrok.com/download"
    exit 1
}

Write-Host "Tunnel: https://$Domain  ->  http://localhost:$Port" -ForegroundColor Cyan
Write-Host "Google callback can dang ky (neu chua): https://$Domain/auth/oauth/google/callback" -ForegroundColor Yellow
Write-Host "Nhan Ctrl+C de dung tunnel." -ForegroundColor DarkGray

# Cua so rieng, giu chay sau khi script ket thuc.
Start-Process ngrok -ArgumentList @("http", "$Port", "--domain=$Domain")
