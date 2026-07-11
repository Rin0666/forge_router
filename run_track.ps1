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

if (Test-Path ".env") {
    docker run --rm `
        --env-file .env `
        -v "${PWD}\input:/app/input" `
        -v "${PWD}\output:/app/output" `
        $image
} else {
docker run --rm `
    -v "${PWD}\input:/app/input" `
    -v "${PWD}\output:/app/output" `
    $image
}
