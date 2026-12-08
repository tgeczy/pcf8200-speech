# Unregister takes off every DLL the install registered, on 64-bit and 32-bit Windows alike, and every voice token
# of the engine, whatever voices the build that registered them offered.
#
# register.ps1 registers the x86 DLL with SysWOW64's regsvr32 on a 64-bit Windows and with System32's on a 32-bit one.
# The sibling this was forked from once unregistered it only when SysWOW64's existed: on a 32-bit Windows (stock
# Windows 7 is one target) an uninstall removed the voices and left the engine's COM class registered, pointing at a
# DLL the uninstaller had deleted.  This holds the fix.
#
# It runs register.ps1's own Unregister-Plan (taken by PowerShell's parser; nothing is registered or unregistered)
# on two made-up Windows folders in a scratch folder:
#   64-bit      SysWOW64 there, both DLLs: the x64 DLL by System32's regsvr32, the x86 one by SysWOW64's
#   32-bit      no SysWOW64, the x86 DLL only: the x86 DLL by System32's regsvr32
#
# And register.ps1's own Remove-Voices on two made-up token folders (a throwaway key under HKEY_CURRENT_USER, taken
# away after), holding what an earlier build registered -- a token for the furcsa and the bright forms too, which
# are settings now -- beside a token of another engine and one of the development build:
#   tokens      every token with the engine's prefix is gone from both, the forms' too; the others are still there
#
#   powershell -NoProfile -ExecutionPolicy Bypass -File src\platforms\sapi\test\test_unregister.ps1     exit 1 on any failure
#   BRAILAB_UNREG_BREAK=1        the plan as it once was (the x86 DLL only with SysWOW64)   -- must fail: 32-bit
#   BRAILAB_UNREG_BREAK=tokens   only the tokens of the voices listed now are taken off     -- must fail: tokens
$ErrorActionPreference = 'Stop'
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$tokens = $null; $errors = $null
$ast = [System.Management.Automation.Language.Parser]::ParseFile((Join-Path (Split-Path -Parent $here) 'register.ps1'), [ref]$tokens, [ref]$errors)
$fn = ($ast.FindAll({ param($n) $n -is [System.Management.Automation.Language.FunctionDefinitionAst] }, $true) |
       Where-Object { $_.Name -eq 'Unregister-Plan' }).Extent.Text
$functions = $ast.FindAll({ param($n) $n -is [System.Management.Automation.Language.FunctionDefinitionAst] }, $true)
$remove = ($functions | Where-Object { $_.Name -eq 'Remove-Voices' }).Extent.Text
if (-not $remove) { Write-Output 'FAIL  register.ps1 has no Remove-Voices'; exit 1 }
if ($env:BRAILAB_UNREG_BREAK -eq 'tokens') {
    $remove = "function Remove-Voices { foreach (`$view in `$views) { foreach (`$id in 'brailab_pc', 'brailab_tts') { " +
              "`$t = Join-Path `$view (`$prefix + `$id); if (Test-Path `$t) { Remove-Item -Recurse -Force `$t } } } }"
}
. ([ScriptBlock]::Create($remove))
if ($env:BRAILAB_UNREG_BREAK -and $env:BRAILAB_UNREG_BREAK -ne 'tokens') {
    $fn = "function Unregister-Plan { `$plan = @(); if (Test-Path `$x64dll) { `$plan += ,@(`$sys64, `$x64dll) }; " +
          "if ((Test-Path `$sys32) -and (Test-Path `$x86dll)) { `$plan += ,@(`$sys32, `$x86dll) }; return ,`$plan }"
}
if (-not $fn) { Write-Output 'FAIL  register.ps1 has no Unregister-Plan'; exit 1 }
. ([ScriptBlock]::Create($fn))

$bad = 0
$tmp = Join-Path $env:TEMP ("brailab_unreg_" + $PID)
$parent = 'HKCU:\Software\BraiLab test tokens'
$scratch = "$parent\unreg-$PID"
function Layout([bool]$wow, [bool]$x64) {
    if (Test-Path $tmp) { Remove-Item $tmp -Recurse -Force }
    $win = Join-Path $tmp 'Windows'; $stage = Join-Path $tmp 'stage'
    New-Item -ItemType Directory -Force (Join-Path $win 'System32'), (Join-Path $stage 'x86') | Out-Null
    'x' | Set-Content (Join-Path $win 'System32\regsvr32.exe')
    if ($wow) { New-Item -ItemType Directory -Force (Join-Path $win 'SysWOW64') | Out-Null; 'x' | Set-Content (Join-Path $win 'SysWOW64\regsvr32.exe') }
    'x' | Set-Content (Join-Path $stage 'x86\brailab_sapi.dll')
    if ($x64) { New-Item -ItemType Directory -Force (Join-Path $stage 'x64') | Out-Null; 'x' | Set-Content (Join-Path $stage 'x64\brailab_sapi.dll') }
    $script:sys64 = Join-Path $win 'System32\regsvr32.exe'
    $script:sys32 = Join-Path $win 'SysWOW64\regsvr32.exe'
    $script:x64dll = Join-Path $stage 'x64\brailab_sapi.dll'
    $script:x86dll = Join-Path $stage 'x86\brailab_sapi.dll'
}
function Show($plan) { ($plan | ForEach-Object { (Split-Path -Leaf (Split-Path -Parent $_[0])) + ' ' + (Split-Path -Leaf (Split-Path -Parent $_[1])) }) -join ', ' }
function Check([string]$name, [bool]$ok, [string]$detail) {
    if ($ok) { Write-Output ('ok    {0,-7} {1}' -f $name, $detail) } else { Write-Output ('FAIL  {0,-7} {1}' -f $name, $detail); $script:bad++ }
}
try {
    Layout $true $true
    $plan = Unregister-Plan
    Check '64-bit' ((Show $plan) -eq 'System32 x64, SysWOW64 x86') ("SysWOW64 there, both DLLs: " + $(if ($plan.Count) { Show $plan } else { 'nothing' }))
    Layout $false $false
    $plan = Unregister-Plan
    Check '32-bit' ((Show $plan) -eq 'System32 x86') ("no SysWOW64, the x86 DLL: " + $(if ($plan.Count) { Show $plan } else { 'nothing unregistered' }))
    # the tokens: two views, as the two registry views of a 64-bit Windows
    $prefix = 'BraiLabSAPI_'
    $views = @("$scratch\view64", "$scratch\view32")
    $ours = @('brailab_pc', 'brailab_pc_furcsa', 'brailab_pc_bright', 'brailab_pc_bright_furcsa', 'brailab_tts')
    $theirs = @('Other_voice', 'BraiLabSAPIDev_brailab_pc')
    foreach ($view in $views) {
        foreach ($name in ($ours | ForEach-Object { $prefix + $_ }) + $theirs) {
            New-Item -Path (Join-Path $view $name) -Force | Out-Null
            New-Item -Path (Join-Path (Join-Path $view $name) 'Attributes') -Force | Out-Null
        }
    }
    Remove-Voices
    $left = @($views | ForEach-Object { $view = $_; Get-ChildItem $view | ForEach-Object { (Split-Path -Leaf $view) + '\' + $_.PSChildName } })
    $want = @($views | ForEach-Object { $view = $_; $theirs | Sort-Object | ForEach-Object { (Split-Path -Leaf $view) + '\' + $_ } })
    Check 'tokens' ((($left | Sort-Object) -join ', ') -eq (($want | Sort-Object) -join ', ')) ("left after Remove-Voices: " + ($left -join ', '))
} finally {
    if (Test-Path $tmp) { Remove-Item $tmp -Recurse -Force }
    if (Test-Path $scratch) { Remove-Item $scratch -Recurse -Force }
    if ((Test-Path $parent) -and -not @(Get-ChildItem $parent).Count) { Remove-Item $parent }
}
if ($bad) { Write-Output "sapi unregister: $bad FAILED"; exit 1 }
Write-Output 'sapi unregister: every registered DLL and every token of the engine taken off'
exit 0
