# HERESY 2649 (the native Windows port): Ruach Studio's Python on Windows, from nothing. Brings uv (Astral's, pinned) into tmp\uv, Python 3.12 and
# the Studio's .venv with it (nothing installed for the whole machine, nothing outside the Studio's folder), then launcher\setup_win.py: the lab's
# packages and the models a song needs. RuachStudio.exe runs it the first time; by hand:
#     powershell -NoProfile -ExecutionPolicy Bypass -File launcher\install.ps1 [-Cpu] [-Yes]
# HERESY 3539: -Set song (what a song needs) or -Set all (the whole of YuE2); RuachStudio.exe hands its button's choice over in RUACH_SET
param([switch]$Cpu, [switch]$Yes, [switch]$NoModels, [ValidateSet("", "song", "all")][string]$Set = "")
$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"
# HERESY 2935 (a tester's console showed Cyrillic as gibberish, code page 866): this console in UTF-8, so what uv, nvidia-smi and the
# Studio's Python print in UTF-8 reads right in it; with no console (the output redirected) it is left as it is
try { [Console]::OutputEncoding = New-Object System.Text.UTF8Encoding $false } catch { }
# HERESY 2998: and what it pipes to a program it starts in UTF-8 too; the file itself is UTF-8 with a BOM, which Windows PowerShell 5.1
# needs to read a script as UTF-8 at all (without one it reads the ANSI code page)
$OutputEncoding = New-Object System.Text.UTF8Encoding $false
$Root = Split-Path -Parent $PSScriptRoot
$UvVersion = "0.6.14"
$UvDir = Join-Path $Root "tmp\uv"
$Uv = Join-Path $UvDir "uv.exe"

# HERESY 3301 (the 2.1.2 Windows VM round 3, 07.12.2026: the install stopped on uv's timeout, and launcher.log said only "install: exit 1", the
# Tester's report nothing): what this console showed is kept in logs\install.log, each run's text after a line with its time and exit code, the
# newest at the end (past 2 MB the file goes to install.1.log). uv, pip and the Studio's Python print straight into the console, past
# PowerShell (a transcript would miss them), so the console's own text is read back at the end: all of it in a console window of its own, its
# last screen under Windows Terminal, where the reason for a stop stands. RuachStudio.exe puts its last lines in its box and the file in the
# Tester's report. Nothing here can stop the install: a console that cannot be read is said in the file.
function Save-InstallLog([int]$Code) {
    try {
        $raw = $Host.UI.RawUI
        $w = $raw.BufferSize.Width
        $n = $raw.CursorPosition.Y
        $cells = $raw.GetBufferContents((New-Object System.Management.Automation.Host.Rectangle 0, 0, ($w - 1), $n))
        $lines = New-Object System.Collections.Generic.List[string]
        for ($y = 0; $y -le $n; $y++) {
            $sb = New-Object System.Text.StringBuilder
            for ($x = 0; $x -lt $w; $x++) {
                $c = $cells[$y, $x]
                if ($c.BufferCellType -ne [System.Management.Automation.Host.BufferCellType]::Trailing) { [void]$sb.Append($c.Character) }
            }
            $lines.Add($sb.ToString().TrimEnd())
        }
        $text = ($lines -join "`r`n").TrimEnd()
    } catch { $text = "(the console's text could not be read here: $($_.Exception.Message))" }
    try {
        $dir = Join-Path $Root "logs"
        New-Item -ItemType Directory -Force $dir | Out-Null
        $log = Join-Path $dir "install.log"
        if ((Test-Path $log) -and ((Get-Item $log).Length -gt 2MB)) { Move-Item -Force $log (Join-Path $dir "install.1.log") }
        $head = "==== " + (Get-Date -Format "yyyy-MM-dd HH:mm:ss") + " install.ps1 ended, exit $Code"
        [IO.File]::AppendAllText($log, "$head`r`n$text`r`n`r`n", (New-Object System.Text.UTF8Encoding $false))
    } catch { }
}

$code = 1
try {
    Write-Host "Ruach Studio $(Get-Content (Join-Path $Root 'VERSION') -ErrorAction SilentlyContinue) - $Root"
    # HERESY 3352: a uv cut while it was unpacked (the window closed at that moment) would stop every start after it, so the one in tmp\uv is taken
    # only when it runs, else fetched again
    $uvRuns = $false
    if (Test-Path $Uv) {
        try { & $Uv --version | Out-Null; $uvRuns = ($LASTEXITCODE -eq 0) } catch { $uvRuns = $false }
        if (-not $uvRuns) { Write-Host "-- the uv in tmp\uv does not run (cut before its end?): it is fetched again" }
    }
    if (-not $uvRuns) {
        # HERESY 3300 (the VM round 3: three minutes and more with no word on a slow line): what comes, from where and how big, then curl's own
        # progress (Windows' curl.exe, since Windows 10 1803), tried again on a broken line; Invoke-WebRequest, silent, where there is no curl
        $url = "https://github.com/astral-sh/uv/releases/download/$UvVersion/uv-x86_64-pc-windows-msvc.zip"
        Write-Host "-- uv $UvVersion (the Python manager, 17 MB from github.com), into tmp\uv: on a slow line this takes minutes"
        New-Item -ItemType Directory -Force $UvDir | Out-Null
        $zip = Join-Path $UvDir "uv.zip"
        $curl = Join-Path $env:SystemRoot "System32\curl.exe"
        if (Test-Path $curl) {
            & $curl -fL --retry 5 --retry-delay 5 --connect-timeout 30 -o $zip $url
            if ($LASTEXITCODE) { throw "uv did not download (curl exit $LASTEXITCODE): check the internet and start again" }
        } else {
            Invoke-WebRequest $url -OutFile $zip -UseBasicParsing
        }
        Expand-Archive -Force $zip $UvDir
        Remove-Item $zip
    }
    $env:UV_PYTHON_INSTALL_DIR = Join-Path $Root "tmp\python"
    $env:UV_CACHE_DIR = Join-Path $Root "tmp\uv-cache"
    $env:PYTHONUTF8 = "1"
    # HERESY 3300 (the VM round 3: "Failed to fetch https://download.pytorch.org/whl/cpu/torch/ ... operation timed out" on a line of 50-80 KB/s,
    # uv's own 30 s for a read): 300 s and five retries for every uv here and in setup_win.py (uv 0.6.14 reads the timeout; the retries from
    # 0.7.21, and setup_win.py tries its packages again whole); what the user set stays. HERESY 3350 (GitHub issue #31, a 5 Mb/s line: "Failed to
    # fetch https://pypi.org/simple/pretty-midi/ ... operation timed out", through with UV_CONCURRENT_DOWNLOADS=4 set by hand): four downloads at
    # a time, not uv's own 50
    if (-not $env:UV_HTTP_TIMEOUT) { $env:UV_HTTP_TIMEOUT = "300" }
    if (-not $env:UV_HTTP_RETRIES) { $env:UV_HTTP_RETRIES = "5" }
    if (-not $env:UV_CONCURRENT_DOWNLOADS) { $env:UV_CONCURRENT_DOWNLOADS = "4" }
    $Py = Join-Path $Root ".venv\Scripts\python.exe"
    # HERESY 3352: a .venv cut while uv made it (the window closed then) has no pyvenv.cfg yet, and no Python starts from it: put away, made again
    $Venv = Join-Path $Root ".venv"
    if ((Test-Path $Venv) -and -not (Test-Path (Join-Path $Venv "pyvenv.cfg"))) {
        Write-Host "-- the Studio's .venv was cut before its end (it has no pyvenv.cfg): it is made again"
        Remove-Item -Recurse -Force $Venv
    }
    if (-not (Test-Path $Py)) {
        Write-Host "-- Python 3.12 (about 20 MB from github.com, uv shows how far) and the Studio's .venv"
        & $Uv venv --python 3.12 --seed (Join-Path $Root ".venv")
        if ($LASTEXITCODE) { throw "uv could not make .venv" }
    }
    $TorchCpu = $false
    if (-not $Cpu) {
        $smi = Join-Path $env:SystemRoot "System32\nvidia-smi.exe"
        if (-not (Test-Path $smi)) { Write-Host "no NVIDIA card answers: the CPU packages (an AMD or Intel card still sings, on the Vulkan engine; with no such card the processor does, slowly)"; $Cpu = $true }
        else {
            # HERESY 2686: PyTorch's CUDA 12.8 wheels carry kernels for compute 7.5 and up (sm_75 to sm_120); on an older card (Pascal, Volta) the
            # lab's torch would see the card and fail at its first kernel. Such a card gets the lab's PyTorch for the processor, and the models and
            # the engine for the card (engine\cuda has kernels from compute 6.1)
            # HERESY 3351: only nvidia-smi's lines that are a compute capability (8.6, 12.0) count. One that fails (a driver left after its card went,
            # a card switched off) or whose driver cannot say a compute capability names no card, and such a machine gets the processor's packages,
            # as one with no nvidia-smi (its CUDA wheels, some GB, would only wait unused); a warning line beside the card's no longer hides it
            $caps = @()
            try { $caps = @(& $smi --query-gpu=compute_cap --format=csv,noheader | ForEach-Object { "$_".Trim() } | Where-Object { $_ -match '^\d+\.\d+$' } | ForEach-Object { [double]::Parse($_, [Globalization.CultureInfo]::InvariantCulture) }) } catch { $caps = @() }
            if (-not $caps.Count) {
                Write-Host "nvidia-smi is here but names no NVIDIA card (none in this computer now, or a driver too old to say its compute capability): the CPU packages (an AMD or Intel card still sings, on the Vulkan engine; with no such card the processor does, slowly)"
                $Cpu = $true
            } elseif (-not ($caps | Where-Object { $_ -ge 7.5 })) {
                Write-Host "the card (compute $($caps -join ', ')) is older than PyTorch's CUDA 12.8 (7.5 and up): the lab's PyTorch for the processor; the engine sings on the card"
                $TorchCpu = $true
            }
        }
    }
    $a = @()
    if ($Cpu) { $a += "--cpu" }
    if ($TorchCpu) { $a += "--torch-cpu" }
    if ($Yes) { $a += "--yes" }
    if ($NoModels) { $a += "--no-models" }
    if ($env:RUACH_NO_MODELS -eq "1" -and -not $NoModels) { $a += "--no-models" }   # HERESY 3599: RuachStudio.exe asks for the packages alone
    if (-not $Set -and @("song", "all") -contains $env:RUACH_SET) { $Set = $env:RUACH_SET }
    if ($Set) { $a += @("--set", $Set) }
    & $Py (Join-Path $Root "launcher\setup_win.py") @a
    $code = $LASTEXITCODE
} catch {
    Write-Host "ruach install stopped: $($_.Exception.Message)"
    $code = 1
} finally {
    Save-InstallLog $code
}
exit $code
