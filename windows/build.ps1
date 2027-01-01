param([string]$Python = "python")
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$compiler = Join-Path $env:WINDIR 'Microsoft.NET\Framework64\v4.0.30319\csc.exe'
if (!(Test-Path -LiteralPath $compiler)) {
    $compiler = Join-Path $env:WINDIR 'Microsoft.NET\Framework\v4.0.30319\csc.exe'
}
$zip = Join-Path $root "career-workbench.zip"
$binary = Join-Path $root "CareerWorkbench.exe"
$old = $env:CW_PYTHON
Push-Location $root
try {
    $env:CW_PYTHON = (& $Python -c "import sys; print(sys.executable)")
    if ($LASTEXITCODE -ne 0) { throw "Python unavailable" }
    & $Python -B -X utf8 -m unittest discover -s tests
    if ($LASTEXITCODE -ne 0) { throw "Tests failed" }
    & $Python -B -X utf8 windows/pack.py
    if ($LASTEXITCODE -ne 0) { throw "Package failed" }
    $launcher = Join-Path $PSScriptRoot 'Launcher.cs'
    & $compiler /nologo /target:winexe /platform:anycpu /optimize+ /debug- /codepage:65001 /r:System.Windows.Forms.dll /r:System.IO.Compression.dll /r:System.IO.Compression.FileSystem.dll "/resource:$zip,Skill" "/out:$binary" $launcher
    if ($LASTEXITCODE -ne 0) { throw "C# build failed" }
    $check = Start-Process -FilePath $binary -ArgumentList "--self-test" -Wait -PassThru -WindowStyle Hidden
    if ($check.ExitCode -ne 0) { throw "Packaged self-test failed" }
    Get-FileHash -Algorithm SHA256 -LiteralPath $binary,$zip
} finally {
    $env:CW_PYTHON = $old
    Pop-Location
}
