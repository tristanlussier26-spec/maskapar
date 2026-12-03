# maskapar : installe ou met a jour le show, copie les fixtures et ouvre QLC+.
# Usage (PowerShell) :  irm https://raw.githubusercontent.com/tristanlussier26-spec/maskapar/main/install.ps1 | iex
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

$dest = Join-Path $HOME 'Documents\maskapar'
$zip  = Join-Path $env:TEMP 'maskapar.zip'
$tmp  = Join-Path $env:TEMP 'maskapar-extract'

Write-Host '> Telechargement de maskapar...' -ForegroundColor Cyan
Invoke-WebRequest 'https://github.com/tristanlussier26-spec/maskapar/archive/refs/heads/main.zip' -OutFile $zip
if (Test-Path $tmp) { Remove-Item $tmp -Recurse -Force }
Expand-Archive $zip -DestinationPath $tmp -Force
New-Item -ItemType Directory -Force $dest | Out-Null
Copy-Item (Join-Path $tmp 'maskapar-main\*') $dest -Recurse -Force
Remove-Item $zip, $tmp -Recurse -Force
Write-Host "  OK : $dest"

Write-Host '> Copie des fixtures dans QLC+...' -ForegroundColor Cyan
$fx = Join-Path $HOME 'QLC+\Fixtures'
New-Item -ItemType Directory -Force $fx | Out-Null
Copy-Item (Join-Path $dest 'fixtures\*.qxf') $fx -Force
Write-Host "  OK : $fx"

Write-Host '> Recherche de QLC+...' -ForegroundColor Cyan
$candidats = @(
  "$env:SystemDrive\QLC+\qlcplus.exe",
  "$env:ProgramFiles\QLC+\qlcplus.exe",
  "${env:ProgramFiles(x86)}\QLC+\qlcplus.exe",
  "$env:SystemDrive\QLC+5\qlcplus-qml.exe"
)
$qlc = $candidats | Where-Object { $_ -and (Test-Path $_) } | Select-Object -First 1
if (-not $qlc) {
  $cmd = Get-Command qlcplus.exe -ErrorAction SilentlyContinue
  if ($cmd) { $qlc = $cmd.Source }
}

$show = Join-Path $dest 'show\Show-PAR.qxw'
if ($qlc) {
  Get-Process qlcplus -ErrorAction SilentlyContinue | Stop-Process -Force
  Write-Host "  OK : $qlc" -ForegroundColor Green
  Start-Sleep 1
  # -w = acces web (WebSocket port 9999, pour le Stream Deck) ; -p = mode Operate (les boutons de la Virtual Console marchent direct)
  Start-Process $qlc -ArgumentList @('-w', '-p', '-o', "`"$show`"")
  Write-Host '> Show ouvert en mode Operate (acces web actif pour le Stream Deck).' -ForegroundColor Green
  Write-Host '  Sortie DMX deja reglee : cable USB-DMX (DMX USB) + Art-Net. Verifie dans l''onglet Inputs/Outputs que ton adaptateur est coche.' -ForegroundColor Green
} else {
  Write-Host '  QLC+ est pas installe sur ce PC.' -ForegroundColor Yellow
  Write-Host '  Installe QLC+ 4 (Windows) a partir de la page qui va s''ouvrir, puis relance la meme commande.' -ForegroundColor Yellow
  Start-Process 'https://www.qlcplus.org/download'
}

Write-Host '> Diagnostic adaptateur USB-DMX...' -ForegroundColor Cyan
$usb = Get-PnpDevice -PresentOnly -ErrorAction SilentlyContinue | Where-Object { $_.InstanceId -like 'USB\VID_0403*' -or $_.FriendlyName -match 'FTDI|USB Serial|DMX' }
if ($usb) {
  $usb | ForEach-Object { Write-Host ("  trouve : {0}  [{1}]" -f $_.FriendlyName, $_.Status) -ForegroundColor Green }
} else {
  Write-Host '  Aucun adaptateur FTDI/USB-DMX detecte par Windows : branche le cable (essaie un autre port USB, sans hub).' -ForegroundColor Yellow
  Write-Host '  Si le cable est branche : Gestionnaire de peripheriques -> verifie qu''il y a pas de point jaune (pilote FTDI manquant).' -ForegroundColor Yellow
}

Write-Host '> Stream Deck...' -ForegroundColor Cyan
$sdExe = "$env:ProgramFiles\Elgato\StreamDeck\StreamDeck.exe"
$sdPlug = Join-Path $env:APPDATA 'Elgato\StreamDeck\Plugins\com.maskapar.qlc.sdPlugin'
if (-not (Test-Path $sdExe)) {
  Write-Host '  Logiciel Stream Deck pas trouve : installe-le, puis relance la commande.' -ForegroundColor Yellow
} elseif (Test-Path $sdPlug) {
  Get-Process StreamDeck -ErrorAction SilentlyContinue | Stop-Process -Force
  Start-Sleep 2
  Copy-Item (Join-Path $dest 'streamdeck\com.maskapar.qlc.sdPlugin\*') $sdPlug -Recurse -Force
  Start-Process $sdExe
  Write-Host '  Plugin mis a jour.' -ForegroundColor Green
} else {
  Start-Process (Join-Path $dest 'streamdeck\maskapar.streamDeckPlugin')
  Write-Host '  Accepte l''installation du plugin dans Stream Deck : le profil maskapar (8 x 4) s''installe avec.' -ForegroundColor Green
  Write-Host "  Si le profil n'apparait pas : double-clic sur $dest\streamdeck\maskapar-XL.streamDeckProfile" -ForegroundColor Yellow
}
