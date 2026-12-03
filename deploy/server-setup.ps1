# cheshire.gifts on the web server (Windows + Caddy). Run once in an admin PowerShell. Safe to run again.
# Mirrors public/ of github.com/Cheshirethebot/cheshire-gifts to C:\apps\cheshire-gifts\site every 2 minutes
# and adds a marked "cheshire-gifts" region to the Caddyfile. Same pattern as the Whiskify and Kiwiboxx sites.
$ErrorActionPreference = 'Stop'
$Dir = 'C:\apps\cheshire-gifts'
New-Item -ItemType Directory -Force -Path "$Dir\site" | Out-Null

# 1. Pull script: download main only when the commit changed, mirror public/ to the site folder
@'
$ErrorActionPreference = 'Stop'
$Dir = 'C:\apps\cheshire-gifts'; $Repo = 'Cheshirethebot/cheshire-gifts'
# git smart-HTTP ref list: not subject to the GitHub API's 60 requests/hour limit
$r = Invoke-WebRequest -UseBasicParsing -Headers @{ 'User-Agent' = 'cheshire-gifts-pull' } "https://github.com/$Repo.git/info/refs?service=git-upload-pack"
$c = $r.Content; if ($c -is [byte[]]) { $c = [Text.Encoding]::ASCII.GetString($c) }
$sha = [regex]::Match($c, '([0-9a-f]{40}) refs/heads/main').Groups[1].Value
if (-not $sha) { throw 'could not read the main commit' }
if ((Test-Path "$Dir\last.txt") -and ((Get-Content "$Dir\last.txt") -eq $sha)) { exit 0 }
$zip = "$Dir\main.zip"; $tmp = "$Dir\tmp"
Invoke-WebRequest -UseBasicParsing "https://codeload.github.com/$Repo/zip/$sha" -OutFile $zip
if (Test-Path $tmp) { Remove-Item $tmp -Recurse -Force }
Expand-Archive $zip $tmp -Force
$src = Join-Path (Get-ChildItem $tmp | Select-Object -First 1).FullName 'public'
if (-not (Test-Path "$src\index.html")) { throw 'public/index.html missing, not publishing' }
robocopy $src "$Dir\site" /MIR /NFL /NDL /NJH /NJS /NP | Out-Null
Set-Content "$Dir\site\_deploy.json" ('{"commit":"' + $sha + '","at":"' + (Get-Date).ToUniversalTime().ToString('s') + 'Z"}')
Remove-Item $tmp -Recurse -Force; Remove-Item $zip -Force
Set-Content "$Dir\last.txt" $sha
exit 0
'@ | Set-Content "$Dir\pull.ps1" -Encoding UTF8

# 2. Scheduled task (SYSTEM, every 2 minutes)
$act = New-ScheduledTaskAction -Execute 'powershell.exe' -Argument "-NoProfile -ExecutionPolicy Bypass -File $Dir\pull.ps1"
$trg = New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(1) -RepetitionInterval (New-TimeSpan -Minutes 2)
Register-ScheduledTask -TaskName 'cheshire-gifts-site-pull' -Action $act -Trigger $trg -User 'SYSTEM' -RunLevel Highest -Force | Out-Null
& powershell.exe -NoProfile -ExecutionPolicy Bypass -File "$Dir\pull.ps1"
"site files: " + (Get-ChildItem "$Dir\site" -Recurse -File | Measure-Object).Count

# 3. Caddy region: cheshire.gifts is the main host; www and the old cheshire-gifts.com redirect to it
$cf = 'C:\Caddy\Caddyfile'
$block = @'
# BEGIN cheshire-gifts
cheshire.gifts {
	root * C:\apps\cheshire-gifts\site
	encode zstd gzip
	@dot path */.*
	respond @dot 404
	header /img/* Cache-Control "public, max-age=31536000, immutable"
	header /static/* Cache-Control "public, max-age=31536000, immutable"
	header {
		Strict-Transport-Security "max-age=31536000"
		X-Content-Type-Options nosniff
		Referrer-Policy strict-origin-when-cross-origin
	}
	file_server
	handle_errors {
		rewrite * /404.html
		file_server
	}
}
www.cheshire.gifts, cheshire-gifts.com, www.cheshire-gifts.com {
	redir https://cheshire.gifts{uri} 301
}
# END cheshire-gifts
'@
$txt = Get-Content $cf -Raw
$txt = [regex]::Replace($txt, '(?s)\r?\n?# BEGIN cheshire-gifts.*?# END cheshire-gifts\r?\n?', "`r`n")
Copy-Item $cf "$cf.before-cheshire-gifts" -Force
Set-Content $cf ($txt.TrimEnd() + "`r`n`r`n" + $block) -Encoding UTF8
$caddy = (Get-ChildItem 'C:\Caddy' -Filter caddy*.exe | Select-Object -First 1).FullName
& $caddy validate --config $cf --adapter caddyfile
if ($LASTEXITCODE -ne 0) { Copy-Item "$cf.before-cheshire-gifts" $cf -Force; throw 'Caddyfile invalid, restored the previous one' }
& $caddy reload --config $cf --adapter caddyfile
if ($LASTEXITCODE -ne 0) { Get-Service | Where-Object { $_.Name -match 'caddy' } | Restart-Service }
'DONE: cheshire.gifts site set up'
