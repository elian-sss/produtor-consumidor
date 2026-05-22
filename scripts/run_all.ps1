# Sobe as 8 instâncias do sistema em janelas separadas do PowerShell.
# Uso: .\scripts\run_all.ps1

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

function Start-Node {
    param(
        [string]$Title,
        [string]$Module,
        [string[]]$Arguments # Usando $Arguments para evitar conflito
    )

    $safeTitle = $Title -replace "'", "''"
    $safeModule = $Module -replace "'", "''"

    $argsEscaped = ""
    if ($Arguments -ne $null -and $Arguments.Count -gt 0) {
        # Adiciona aspas apenas se o argumento contiver espaços (ex: caminhos de pastas)
        $argsEscaped = ($Arguments | ForEach-Object {
            if ($_ -match '\s') { "`"$_`"" } else { $_ }
        }) -join ' '
    }

    $cmdForCmd = "title $safeTitle & python -m $safeModule $argsEscaped"
    Start-Process -FilePath "cmd.exe" -ArgumentList @("/k", $cmdForCmd) | Out-Null
}

Write-Host "== Subindo Servidor Consumidor =="
Start-Node "CONS-SRV" "src.consumer_server"
Start-Sleep -Seconds 1

Write-Host "== Subindo Servidor Produtor =="
Start-Node "PROD-SRV" "src.producer_server"
Start-Sleep -Seconds 1

Write-Host "== Subindo 3 Nos Consumidores =="
Start-Node "CONS#1" "src.consumer_node" @("--id", "1")
Start-Node "CONS#2" "src.consumer_node" @("--id", "2")
Start-Node "CONS#3" "src.consumer_node" @("--id", "3")
Start-Sleep -Milliseconds 500

Write-Host "== Subindo 3 Nos Produtores (A, B, C) =="
Start-Node "PROD-A#1" "src.producer_node" @("--product", "A", "--id", "1")
Start-Node "PROD-B#2" "src.producer_node" @("--product", "B", "--id", "2")
Start-Node "PROD-C#3" "src.producer_node" @("--product", "C", "--id", "3")

Write-Host "== Sistema iniciado. 8 janelas devem estar abertas. =="
