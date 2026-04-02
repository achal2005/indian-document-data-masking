# PowerShell script to add Tesseract and Poppler to system PATH
# Run this script as Administrator

Write-Host "🔧 Adding Tesseract and Poppler to System PATH" -ForegroundColor Green
Write-Host "================================================" -ForegroundColor Green
Write-Host ""

# Define paths
$tesseractPath = "C:\Program Files\Tesseract-OCR"
$popplerPath = "C:\poppler-24.08.0\poppler-24.08.0\Library\bin"

# Check if paths exist
if (Test-Path $tesseractPath) {
    Write-Host "✅ Tesseract found at: $tesseractPath" -ForegroundColor Green
} else {
    Write-Host "❌ Tesseract not found at: $tesseractPath" -ForegroundColor Red
    Write-Host "Please install Tesseract first" -ForegroundColor Yellow
    exit 1
}

if (Test-Path $popplerPath) {
    Write-Host "✅ Poppler found at: $popplerPath" -ForegroundColor Green
} else {
    Write-Host "❌ Poppler not found at: $popplerPath" -ForegroundColor Red
    Write-Host "Please extract Poppler first" -ForegroundColor Yellow
    exit 1
}

# Get current PATH
$currentPath = [Environment]::GetEnvironmentVariable("PATH", "Machine")

# Check if paths are already in PATH
$tesseractInPath = $currentPath -split ';' | Where-Object { $_ -eq $tesseractPath }
$popplerInPath = $currentPath -split ';' | Where-Object { $_ -eq $popplerPath }

if ($tesseractInPath) {
    Write-Host "ℹ️ Tesseract is already in PATH" -ForegroundColor Yellow
} else {
    Write-Host "➕ Adding Tesseract to PATH..." -ForegroundColor Cyan
    $newPath = $currentPath + ";" + $tesseractPath
    [Environment]::SetEnvironmentVariable("PATH", $newPath, "Machine")
    Write-Host "✅ Tesseract added to PATH" -ForegroundColor Green
}

if ($popplerInPath) {
    Write-Host "ℹ️ Poppler is already in PATH" -ForegroundColor Yellow
} else {
    Write-Host "➕ Adding Poppler to PATH..." -ForegroundColor Cyan
    $newPath = [Environment]::GetEnvironmentVariable("PATH", "Machine") + ";" + $popplerPath
    [Environment]::SetEnvironmentVariable("PATH", $newPath, "Machine")
    Write-Host "✅ Poppler added to PATH" -ForegroundColor Green
}

Write-Host ""
Write-Host "🎉 PATH setup complete!" -ForegroundColor Green
Write-Host ""
Write-Host "📋 Next steps:" -ForegroundColor Cyan
Write-Host "1. Restart any open Command Prompt or PowerShell windows"
Write-Host "2. Test the installation:"
Write-Host "   tesseract --version"
Write-Host "   pdftoppm -h"
Write-Host "3. Run the application:"
Write-Host "   streamlit run app.py"
Write-Host ""
Write-Host "Press any key to continue..."
$null = $Host.UI.RawUI.ReadKey("NoEcho,IncludeKeyDown") 