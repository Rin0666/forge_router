$image = "forge-router"

Write-Host "Building Docker image..."
docker build -t $image .

if ($LASTEXITCODE -ne 0) {
    Write-Host "Docker build failed."
    exit 1
}

if (!(Test-Path "input")) {
    New-Item -ItemType Directory -Name input | Out-Null
}

if (!(Test-Path "output")) {
    New-Item -ItemType Directory -Name output | Out-Null
}

Write-Host "Running container..."

docker run --rm `
    -v "${PWD}\input:/app/input" `
    -v "${PWD}\output:/app/output" `
    $image
