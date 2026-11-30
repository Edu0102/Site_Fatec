# Gera os três PDFs dos manuais com o Microsoft Edge (modo headless).
# Como executar (de qualquer pasta):
#   powershell -NoProfile -ExecutionPolicy Bypass -File "C:\...\docs\manuais\gerar-pdfs.ps1"
# Saída: docs\manuais\pdf\ (a pasta é criada se não existir).

$ErrorActionPreference = 'Stop'
$Manuais = $PSScriptRoot
$Saida = Join-Path $Manuais 'pdf'

$Edge = @(
    (Join-Path ${env:ProgramFiles(x86)} 'Microsoft\Edge\Application\msedge.exe'),
    (Join-Path $env:ProgramFiles 'Microsoft\Edge\Application\msedge.exe')
) | Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
if (-not $Edge) {
    Write-Host "Microsoft Edge não encontrado. Instale ou atualize o Edge e rode de novo." -ForegroundColor Red
    exit 1
}

New-Item -ItemType Directory -Force -Path $Saida | Out-Null

$Lista = @(
    @{ Html = 'tecnico.html';      Pdf = 'Manual Técnico.pdf' },
    @{ Html = 'demonstracao.html'; Pdf = 'Apresentação F.R.Cont WorkFlow.pdf' },
    @{ Html = 'equipe.html';       Pdf = 'Guia da Equipe.pdf' }
)

$falhas = 0
foreach ($item in $Lista) {
    $html = Join-Path $Manuais $item.Html
    $pdf = Join-Path $Saida $item.Pdf
    if (-not (Test-Path -LiteralPath $html)) {
        Write-Host "Fonte não encontrada: $html" -ForegroundColor Red
        $falhas++
        continue
    }
    if (Test-Path -LiteralPath $pdf) { Remove-Item -LiteralPath $pdf -Force }

    # file:/// com barras normais e espaços como %20
    $url = 'file:///' + ($html -replace '\\', '/').Replace(' ', '%20')
    # Perfil temporário próprio: não briga com um Edge já aberto pelo usuário
    $perfil = Join-Path $env:TEMP "frcont-manuais-$PID-$($item.Html)"
    $argumentos = '--headless --disable-gpu --no-first-run --no-pdf-header-footer ' +
        "--user-data-dir=`"$perfil`" " +
        "--print-to-pdf=`"$pdf`" `"$url`""

    Write-Host "Gerando $($item.Pdf) ..."
    Start-Process -FilePath $Edge -ArgumentList $argumentos -Wait -WindowStyle Hidden | Out-Null
    Remove-Item -LiteralPath $perfil -Recurse -Force -ErrorAction SilentlyContinue

    if (-not (Test-Path -LiteralPath $pdf)) {
        Write-Host "  FALHOU: o PDF não foi criado." -ForegroundColor Red
        $falhas++
        continue
    }
    $tamanho = (Get-Item -LiteralPath $pdf).Length
    if ($tamanho -le 10KB) {
        Write-Host "  FALHOU: PDF muito pequeno ($tamanho bytes)." -ForegroundColor Red
        $falhas++
        continue
    }
    Write-Host "  OK: $pdf ($([math]::Round($tamanho / 1KB)) KB)" -ForegroundColor Green
}

if ($falhas -gt 0) {
    Write-Host "$falhas arquivo(s) com problema." -ForegroundColor Red
    exit 1
}
Write-Host "Os três PDFs estão em: $Saida" -ForegroundColor Green
