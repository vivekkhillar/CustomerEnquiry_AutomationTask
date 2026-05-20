# Start Ollama in Docker and pull llama3 model (one-time download, ~4GB)
# Run from project root:  .\scripts\setup_ollama_docker.ps1

$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot\..

Write-Host "Starting Ollama container..."
docker compose up -d ollama

Write-Host "Waiting for Ollama API..."
Start-Sleep -Seconds 5

$tags = Invoke-RestMethod -Uri "http://localhost:11434/api/tags" -Method Get -ErrorAction SilentlyContinue
if (-not $tags) {
    Write-Host "Ollama API not ready yet. Wait 10s and retry: http://localhost:11434"
    Start-Sleep -Seconds 10
}

Write-Host "Pulling model llama3 (first time may take several minutes)..."
docker exec banking_ollama ollama pull llama3

Write-Host ""
Write-Host "Done. Test with:"
Write-Host "  python check_llm.py"
Write-Host ""
Write-Host "Ollama UI/API: http://localhost:11434"
