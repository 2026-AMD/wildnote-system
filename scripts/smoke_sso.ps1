# Smoke test cho Social Sign-In (SSO) — Google/Facebook OAuth + PKCE.
# Chạy SÂU khi hệ thống đang lên (Docker + Gateway :8000 + service_auth :8010).
#
#   .\scripts\smoke_sso.ps1
#   .\scripts\smoke_sso.ps1 -Gateway http://127.0.0.1:8000
#
# 5 kiem tra:
#   1. GET  /auth/oauth/providers          -> 200, google/facebook = true (key da set)
#   2. GET  .../google/authorize hop le    -> 302 den accounts.google.com (PKCE + nonce)
#                                            + Set-Cookie anti-CSRF di qua Gateway
#   3. redirect_uri ngoai whitelist        -> 400 (chan open redirect)
#   4. callback voi state gia              -> 400 SSO_INVALID_STATE
#   5. callback state that + cookie + code gia
#                                          -> 302 ve app voi error=SSO_INVALID_IDENTITY
#
# LUU Y ve cau hinh Google Cloud Console:
#   Authorized redirect URI phai chua:  http://localhost:8000/auth/oauth/google/callback
#   (xac minh qua header Location cua kiem tra 2)
param(
    [string]$Gateway = "http://127.0.0.1:8000"
)

$ErrorActionPreference = "Stop"
$tmp = Join-Path $env:TEMP "wildnote_sso_smoke"
New-Item -ItemType Directory -Force -Path $tmp | Out-Null

$CHALLENGE = "Aa1Bb2Cc3Dd4Ee5Ff6Gg7Hh8Ii9Jj0Kk1Ll2Mm3Nn4O"   # 43 ky tu (S256)
$STATE = "abcdefghijklmnopqrstuvwxyz123456"                  # >= 16 ky tu
$REDIRECT = [uri]::EscapeDataString("wildnote://oauth/callback")
$pass = 0; $fail = 0

function Report($name, $ok, $detail) {
    if ($ok) { $script:pass++; Write-Output "[PASS] $name  $detail" }
    else     { $script:fail++; Write-Output "[FAIL] $name  $detail" }
}

# --- 1. providers -----------------------------------------------------------
try {
    $r = Invoke-WebRequest "$Gateway/auth/oauth/providers" -TimeoutSec 8 -UseBasicParsing
    $j = $r.Content | ConvertFrom-Json
    Report "providers" ($r.StatusCode -eq 200 -and $j.google -and $j.facebook) "-> $($r.Content)"
} catch { Report "providers" $false "-> loi: $($_.Exception.Message)" }

# --- 2. authorize hop le ----------------------------------------------------
$h1 = "$tmp\h1.txt"; $ck = "$tmp\cookies.txt"
$url = "$Gateway/auth/oauth/google/authorize?redirect_uri=$REDIRECT" +
       "&state=$STATE&code_challenge=$CHALLENGE&code_challenge_method=S256&response_type=code"
$loc = curl.exe -s -D $h1 -c $ck -o NUL -w "%{redirect_url}" --max-redirs 0 $url
$code = ""
$headers = Get-Content $h1 -ErrorAction SilentlyContinue
if ($headers -match "^HTTP/") { $code = ($headers | Where-Object { $_ -match "^HTTP/" } | Select-Object -Last 1) -replace "HTTP/\d\.\d (\d+).*", '$1' }
$toGoogle = $loc -match "accounts\.(google|facebook)\.com" -or $loc -match "facebook\.com"
$hasCookie = [bool]($headers | Select-String "Set-Cookie" -SimpleMatch)
$pkceOk = $loc -match "code_challenge=" -and $loc -match "code_challenge_method=S256"
$cbUri = ""
if ($loc -match "redirect_uri=([^&]+)") { $cbUri = [uri]::UnescapeDataString($Matches[1]) }
Report "authorize -> provider" ($code -eq "302" -and $toGoogle -and $hasCookie -and $pkceOk) `
    "-> 302 den provider=$toGoogle, cookie qua gateway=$hasCookie, PKCE=$pkceOk"
Report "Google callback URI (dang ky Console)" ($cbUri -match "auth/oauth/google/callback") "-> $cbUri"

# --- 3. redirect_uri ngoai whitelist ---------------------------------------
$evil = [uri]::EscapeDataString("https://evil.com/steal")
$url3 = "$Gateway/auth/oauth/google/authorize?redirect_uri=$evil" +
        "&state=$STATE&code_challenge=$CHALLENGE&code_challenge_method=S256&response_type=code"
$c3 = curl.exe -s -o NUL -w "%{http_code}" --max-redirs 0 $url3
Report "chan redirect tai ngoai" ($c3 -eq "400") "-> $c3 (ky vong 400)"

# --- 4. callback state gia --------------------------------------------------
$c4 = curl.exe -s -o NUL -w "%{http_code}" --max-redirs 0 `
    "$Gateway/auth/oauth/google/callback?state=fakestatefakestatefakestate12&code=xyz"
Report "callback state gia" ($c4 -eq "400") "-> $c4 (ky vong 400)"

# --- 5. callback state that + cookie + code gia ----------------------------
$state2 = ""
if ($loc -match "state=([A-Za-z0-9_\-]+)") { $state2 = $Matches[1] }
if ($state2 -and (Test-Path $ck)) {
    $c5 = curl.exe -s -b $ck -o NUL -w "%{http_code} %{redirect_url}" --max-redirs 0 `
        "$Gateway/auth/oauth/google/callback?state=$state2&code=ma_gia_khong_hop_le_12345678901234567890"
    $ok5 = $c5 -match "^302" -and $c5 -match "error=SSO_INVALID_IDENTITY"
    Report "callback that (chan replay, loi duoc sanitize)" $ok5 "-> $c5"
} else { Report "callback that" $false "-> khong lay duoc state/cookie tu buoc 2" }

Write-Output ""
Write-Output "KET QUA: $pass PASS, $fail FAIL"
if ($fail -gt 0) { exit 1 } else { exit 0 }
