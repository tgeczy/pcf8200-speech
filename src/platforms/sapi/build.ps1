param([string]$Stage = "", [switch]$Dev, [string[]]$Plugin = @(),
      [Parameter(ValueFromRemainingArguments = $true)][string[]]$MorePlugins = @())
# Stage the BraiLab SAPI engine: both DLL bitnesses, each beside the native voices of its width (talkhun.dll), the
# BraiLab PC's program those voices run (data\TALKHUN0.COM), the licences, the voice list register.ps1 registers
# (the table's plain voices), and the settings dialog with its launchers.
# No Python at run time and no helper process: the voices run in the caller's process (brailab_sapi.cpp).
# Template: ssi263-speech's sapi/build.ps1.
#
# First: python src\talkhun_emu\csrc\build_native.py   (src\talkhun_emu\_bin\{x86,x64}\talkhun.dll; W64DEVKIT and
# W64DEVKIT_X86 name the two compilers).  This script stops when a talkhun.dll is older than its sources.
#
#   build.ps1                              the stage, build\sapi (git-ignored: it carries TALKHUN0.COM)
#   build.ps1 -Dev                         the development engine instead -- its own COM class and settings folder, the
#                                          tests' hooks -- into build\sapi-dev; it is never installed
#   build.ps1 [-Dev] -Plugin DIR [DIR...]  with plug-in folders (a folder with a brailab-plugin.conf;
#                                          tools\plugins.py says what it may name): the library each ships for
#                                          Windows goes beside the engine DLL of its width with its data files, its
#                                          notice among the licences.  A plain build is given none and carries none
#                                          (check_stage.py says so of a stage).
#
# The test and build tool, sapi_harness.exe, goes to build\sapi-tools\<arch> (beside the stage, never in it).
# PYTHON names the Python that runs the repository's tools (default: python).
$ErrorActionPreference = "Stop"
$repo = Split-Path -Parent (Split-Path -Parent (Split-Path -Parent $PSScriptRoot))
if (!$Stage) { $Stage = Join-Path $repo $(if ($Dev) { "build\sapi-dev" } else { "build\sapi" }) }
$Stage = [System.IO.Path]::GetFullPath($Stage)
$tools = Join-Path (Split-Path -Parent $Stage) "sapi-tools"
$py = if ($env:PYTHON) { $env:PYTHON } else { "python" }
$Plugin = @($Plugin) + @($MorePlugins) | Where-Object { $_ }
$pf86 = ${env:ProgramFiles(x86)}
$msvc = Get-ChildItem (Join-Path $pf86 "Microsoft Visual Studio\2022\BuildTools\VC\Tools\MSVC") -Directory | Sort-Object Name | Select-Object -Last 1
$sdk = Get-ChildItem (Join-Path $pf86 "Windows Kits\10\Include") -Directory | Sort-Object Name | Select-Object -Last 1
if (!$msvc -or !$sdk) { throw "MSVC Build Tools and the Windows SDK are required" }

# One "<name>`t<value>" line per value of a plug-in manifest key (tools\plugins.py), as [name, value] pairs.
function Plugin-List([string]$key) {
  $lines = @(& $py (Join-Path $repo "tools\plugins.py") list $key @Plugin)
  if ($LASTEXITCODE) { throw "tools\plugins.py list $key failed" }
  foreach ($line in $lines) { if ($line -match "`t") { ,@($line.Split("`t")[0], $line.Split("`t")[1].Trim()) } }
}
if ($Plugin) {
  & $py (Join-Path $repo "tools\plugins.py") check @Plugin
  if ($LASTEXITCODE) { throw "not every -Plugin folder is a plug-in folder" }
  # a plug-in's own sources (voices compiled into the voice table) would have to be built into talkhun.dll, which
  # src\talkhun_emu\csrc\build_native.py builds without them: say so rather than stage a voice that is not there
  if (@(Plugin-List "sources").Count) { throw "a plug-in with sources of its own is not built by this script yet (only a library shipped beside the engine)" }
}

# Fresh every time: a stage that is only ever added to keeps whatever an earlier build left in it -- a plug-in above all.
if (Test-Path $Stage) { Get-ChildItem $Stage -Exclude "out" | Remove-Item -Recurse -Force }
New-Item -ItemType Directory -Force $Stage,(Join-Path $Stage "x86"),(Join-Path $Stage "x64"),(Join-Path $Stage "data"),(Join-Path $Stage "licenses") | Out-Null
$defs = @("/DUNICODE", "/D_UNICODE", "/D_CRT_SECURE_NO_WARNINGS")
if ($Dev) { $defs += "/DBRAILAB_SAPI_DEV" }
foreach ($arch in "x86","x64") {
  $cl = Join-Path $msvc.FullName "bin\Hostx64\$arch\cl.exe"
  $out = Join-Path $Stage $arch
  $obj = Join-Path $tools "$arch\obj$(if ($Dev) { '-dev' })"
  New-Item -ItemType Directory -Force $obj | Out-Null
  $inc = @("/I$($msvc.FullName)\include", "/I$($sdk.FullName)\um", "/I$($sdk.FullName)\shared", "/I$($sdk.FullName)\ucrt")
  $lib = @("/LIBPATH:$($msvc.FullName)\lib\$arch", "/LIBPATH:$($sdk.Parent.Parent.FullName)\Lib\$($sdk.Name)\um\$arch", "/LIBPATH:$($sdk.Parent.Parent.FullName)\Lib\$($sdk.Name)\ucrt\$arch")
  # /MT: the static CRT, so the DLL needs no VC++ redistributable (dumpbin below)
  & $cl /nologo /EHsc /O2 /MT /W3 /LD $defs $inc (Join-Path $PSScriptRoot "brailab_sapi.cpp") (Join-Path $PSScriptRoot "bls_native.c") "/Fe$out\brailab_sapi.dll" "/Fo$obj\" /link "/DEF:$PSScriptRoot\brailab_sapi.def" "/IMPLIB:$obj\brailab_sapi.lib" $lib ole32.lib advapi32.lib shell32.lib
  if ($LASTEXITCODE) { throw "$arch SAPI DLL build failed ($LASTEXITCODE)" }
  # the engine driven as SAPI drives it, and the voice table listed with the engine's loading code (sapi_harness.cpp)
  & $cl /nologo /EHsc /O2 /MT /W3 $defs $inc (Join-Path $PSScriptRoot "sapi_harness.cpp") (Join-Path $PSScriptRoot "bls_native.c") "/Fe$tools\$arch\sapi_harness.exe" "/Fo$obj\" /link $lib ole32.lib advapi32.lib shell32.lib
  if ($LASTEXITCODE) { throw "$arch SAPI harness build failed ($LASTEXITCODE)" }
  # The console-free way into the settings dialog: a GUI-subsystem launcher, so no console flashes and steals focus
  # (settings_launcher.c).  One of each width, so each Windows runs its native PowerShell: the x86 launcher on a
  # 64-bit Windows would start the 32-bit one.  The installer puts the right one in place under one name.
  $launcher = if ($arch -eq "x86") { "brailab_settings_x86.exe" } else { "brailab_settings.exe" }
  & $cl /nologo /O2 /MT /W3 $inc (Join-Path $PSScriptRoot "settings_launcher.c") "/Fe$Stage\$launcher" "/Fo$obj\" /link /SUBSYSTEM:WINDOWS $lib user32.lib kernel32.lib
  if ($LASTEXITCODE) { throw "$arch settings launcher build failed ($LASTEXITCODE)" }
  $bytes = [IO.File]::ReadAllBytes((Join-Path $Stage $launcher))
  $machine = [BitConverter]::ToUInt16($bytes, [BitConverter]::ToInt32($bytes, 0x3c) + 4)
  if ($machine -ne $(if ($arch -eq "x86") { 0x14c } else { 0x8664 })) { throw "$launcher is not an $arch program" }
  if ($Dev) {
    # A stand-in for the reconstruction's plug-in, for the tests only (test\tts_stand_in.c: tones, no voice): beside
    # the test tool, never in a stage.  test_sapi_plugin.py puts it beside a copy of the engine.
    $standIn = Join-Path $tools "$arch\stand-in"
    New-Item -ItemType Directory -Force $standIn | Out-Null
    & $cl /nologo /O2 /MT /W3 /LD $inc "/I$repo\src\voices\csrc" (Join-Path $PSScriptRoot "test\tts_stand_in.c") "/Fe$standIn\brailab_tts.dll" "/Fo$obj\" /link "/DEF:$PSScriptRoot\test\tts_stand_in.def" "/IMPLIB:$obj\tts_stand_in.lib" $lib
    if ($LASTEXITCODE) { throw "$arch stand-in plug-in build failed ($LASTEXITCODE)" }
  }
  # the voices of this width, never older than their sources (build_native.py's own list of them)
  $voices = Join-Path $repo "src\talkhun_emu\_bin\$arch\talkhun.dll"
  if (!(Test-Path $voices)) { throw "$voices is missing: run python src\talkhun_emu\csrc\build_native.py first" }
  $stale = @(& $py -c "import sys; sys.path.insert(0, sys.argv[1]); import build_native; print('\n'.join(build_native.stale(sys.argv[2])))" (Join-Path $repo "src\talkhun_emu\csrc") $voices | Where-Object { $_ })
  if ($LASTEXITCODE) { throw "could not ask build_native.py whether $voices is current" }
  if ($stale.Count) { throw "$voices is older than $($stale[0]): run python src\talkhun_emu\csrc\build_native.py first" }
  Copy-Item $voices $out
}
# The BraiLab PC's own program, unmodified (NOTICE.md gives its hash): the voices get its bytes from here.
$talkhun = Join-Path $repo "third_party\brailab\TALKHUN0.COM"
$sha = [System.Security.Cryptography.SHA256]::Create()
$hex = -join ($sha.ComputeHash([System.IO.File]::ReadAllBytes($talkhun)) | ForEach-Object { $_.ToString("x2") })
if ($hex -ne "f31442ad78d795c8d691775d53d8716375256dabda8bc26094290a80b9bb6fe1") { throw "$talkhun is not the file NOTICE.md describes" }
Copy-Item $talkhun (Join-Path $Stage "data")
# The licences: ours (MIT), MAME's 8086 (BSD-3-Clause, with its provenance), and what the package says of the
# program it carries, with the repository's notice in full.
$lic = Join-Path $Stage "licenses"
Copy-Item (Join-Path $repo "LICENSE") (Join-Path $lic "LICENSE-MIT.txt")
Copy-Item (Join-Path $repo "src\talkhun_emu\csrc\cpu\mame_i86\LICENSE-BSD-3-Clause.txt") (Join-Path $lic "MAME-8086-core-BSD-3-Clause.txt")
Copy-Item (Join-Path $repo "src\talkhun_emu\csrc\cpu\mame_i86\PINNED.txt") (Join-Path $lic "MAME-8086-core-provenance.txt")
Copy-Item (Join-Path $PSScriptRoot "licenses\DISTRIBUTION.txt") $lic
Copy-Item (Join-Path $repo "NOTICE.md") $lic
# The plug-ins: each one's Windows library beside the engine DLL of its width, its data files beside that (the
# plug-in looks for them in its own folder), its notice among the licences.  Both widths or neither: the two
# registry views must offer the same voices.
if ($Plugin) {
  foreach ($arch in "x86","x64") {
    $libs = @(Plugin-List "lib.windows-$arch")
    if (!$libs.Count) { throw "no plug-in ships a library for windows-$arch" }
    foreach ($p in $libs) { Copy-Item $p[1] (Join-Path $Stage $arch); Write-Host "   + $arch\$(Split-Path -Leaf $p[1]) (plug-in $($p[0]))" }
    foreach ($p in @(Plugin-List "data")) { Copy-Item $p[1] (Join-Path $Stage $arch) }
  }
  foreach ($p in @(Plugin-List "notice")) { Copy-Item $p[1] (Join-Path $lic "plugin-$($p[0])-$(Split-Path -Leaf $p[1])") }
}
# Static CRT for every native DLL: nothing but the system's own libraries (no VCRUNTIME, MSVCP, UCRT forwarders,
# libstdc++ or libgcc DLLs).
$dumpbin = Join-Path $msvc.FullName "bin\Hostx64\x64\dumpbin.exe"
# (SHELL32: where Windows keeps a user's and the machine's application data, for the two settings files)
$allowed = @("KERNEL32.dll", "msvcrt.dll", "ADVAPI32.dll", "ole32.dll", "OLEAUT32.dll", "USER32.dll", "SHELL32.dll")
foreach ($dll in Get-ChildItem -Recurse $Stage -Filter *.dll) {
  $deps = @(& $dumpbin /nologo /dependents $dll.FullName | Where-Object { $_ -match '^\s+\S+\.dll\s*$' } | ForEach-Object { $_.Trim() })
  $bad = @($deps | Where-Object { $allowed -notcontains $_ })
  if ($bad.Count) { throw "$($dll.FullName) imports $($bad -join ', '): not a static-CRT build" }
  Write-Host "   $($dll.FullName.Substring($Stage.Length + 1)) imports $($deps -join ', ')"
}
# The voices this stage offers, as the engine's own loading code finds them (sapi_harness.exe list): the table's
# plain voices it can make, each with what it takes of the settings, on both widths.  register.ps1 registers a token
# for each, and for no other; settings.ps1 names its settings after the one that takes them.
function Voice-List([string]$arch) {
  $psi = New-Object System.Diagnostics.ProcessStartInfo
  $psi.FileName = Join-Path $tools "$arch\sapi_harness.exe"
  $psi.Arguments = "list `"$(Join-Path $Stage $arch)`" `"$(Join-Path $Stage 'data')`""
  $psi.UseShellExecute = $false
  $psi.RedirectStandardOutput = $true
  $psi.RedirectStandardError = $true
  $psi.StandardOutputEncoding = [System.Text.Encoding]::UTF8
  $proc = [System.Diagnostics.Process]::Start($psi)
  $text = $proc.StandardOutput.ReadToEnd()
  $said = $proc.StandardError.ReadToEnd()          # a voice the stage cannot make, and why: a few short lines
  $proc.WaitForExit()
  foreach ($line in @($said -split "`r?`n" | Where-Object { $_ })) { Write-Host "   $arch $line" }
  if ($proc.ExitCode -or $text -notmatch "`t") { throw "the $arch voices listed nothing from the stage" }
  (@($text -split "`r?`n" | Where-Object { $_ }) -join "`n") + "`n"
}
$listing = Voice-List "x64"
if ((Voice-List "x86") -ne $listing) { throw "the x86 and the x64 voices list different voices from the stage" }
[System.IO.File]::WriteAllText((Join-Path $Stage "voices.txt"), $listing, (New-Object System.Text.UTF8Encoding($false)))
Copy-Item (Join-Path $PSScriptRoot "register.ps1") $Stage
# The settings dialog: the script, its Hungarian texts, and the batch file for anyone at a command line (the
# launchers were built above).
Copy-Item (Join-Path $PSScriptRoot "settings.ps1") $Stage
Copy-Item (Join-Path $PSScriptRoot "settings.hu.txt") $Stage
Set-Content -Encoding ASCII (Join-Path $Stage "settings.cmd") '@echo off
powershell.exe -NoProfile -ExecutionPolicy Bypass -STA -File "%~dp0settings.ps1"'
if ($Dev) {
  # what register.ps1 looks for before it registers a development stage (its -Dev), and never an installer's
  Set-Content -Encoding ASCII (Join-Path $Stage "DEVELOPMENT.txt") "The development build of the BraiLab SAPI engine: its own COM class, for the tests. Never installed."
}
Write-Host "BraiLab SAPI stage$(if ($Dev) { ' (development)' }): $Stage"
Write-Host ("voices: " + (($listing -split "`n" | Where-Object { $_ -match "`t" } | ForEach-Object { $_.Split("`t")[0] }) -join ', '))
