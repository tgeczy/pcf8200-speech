# The SAPI settings dialog keeps every setting when one is changed, and reads a setting as the engine reads it.
# A fork of ssi263-speech's sapi/test_settings_save.ps1.
#
# The sibling's Save-Setting once ran New-Item -Path $prefKey -Force before writing the value, and on an existing
# registry key that replaces the key with an empty one: each change erased every other setting, which the engine
# then read as its default at the next thing spoken, while the dialog still showed them.
#
# This runs the dialog's own Save-Setting and Load-Setting, taken from settings.ps1 by PowerShell's parser, on a
# throwaway key (never the person's: HKCU\Software\BraiLab SAPI tests\save-<pid>), which it removes after:
#   fresh       on no key at all, the first save makes it
#   two         a setting saved, then another: both are there
#   all four    the dialog's four settings saved one after another: every one keeps its value
#   default     a value that is not there reads as its default
#   damaged     a string where a number belongs, and a number outside the list, read as the default (the engine's
#               rule, bls_native.c), and a save over one writes a number
#
#   powershell -NoProfile -ExecutionPolicy Bypass -File src\platforms\sapi\test\test_settings_save.ps1    exit 1 on any failure
#   BRAILAB_SAVE_BREAK=force   Save-Setting's key made with -Force every time, as it once was   -- must fail: two, all four
#   BRAILAB_SAVE_BREAK=loose   Load-Setting taking whatever is there, as the sibling's does    -- must fail: damaged
$ErrorActionPreference = 'Stop'
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$script = Join-Path (Split-Path -Parent $here) 'settings.ps1'
$tokens = $null; $errors = $null
$ast = [System.Management.Automation.Language.Parser]::ParseFile($script, [ref]$tokens, [ref]$errors)
$functions = $ast.FindAll({ param($n) $n -is [System.Management.Automation.Language.FunctionDefinitionAst] }, $true)
$save = ($functions | Where-Object { $_.Name -eq 'Save-Setting' }).Extent.Text
$load = ($functions | Where-Object { $_.Name -eq 'Load-Setting' }).Extent.Text
$bad = 0
if (-not $save -or -not $load) { Write-Output 'FAIL  settings.ps1 has no Save-Setting or Load-Setting'; exit 1 }
if ($env:BRAILAB_SAVE_BREAK -eq 'force') {
    $save = "function Save-Setting([string]`$name, [int]`$value) {`n    New-Item -Path `$prefKey -Force | Out-Null`n" +
            "    New-ItemProperty -Path `$prefKey -Name `$name -Value `$value -PropertyType DWord -Force | Out-Null`n}"
}
if ($env:BRAILAB_SAVE_BREAK -eq 'loose') {
    $load = "function Load-Setting([string]`$name, [int]`$max, [int]`$default) {`n" +
            "    try { [int](Get-ItemProperty -Path `$prefKey -Name `$name -ErrorAction Stop).`$name } catch { `$default }`n}"
}
$parent = 'HKCU:\Software\BraiLab SAPI tests'
$prefPath = "Software\BraiLab SAPI tests\save-$PID"
$prefKey = 'HKCU:\' + $prefPath
. ([ScriptBlock]::Create($save))
. ([ScriptBlock]::Create($load))

function Check([string]$name, [bool]$ok, [string]$detail) {
    if ($ok) { Write-Output ('ok    {0,-10} {1}' -f $name, $detail) }
    else { Write-Output ('FAIL  {0,-10} {1}' -f $name, $detail); $script:bad++ }
}

try {
    if (Test-Path $prefKey) { Remove-Item $prefKey -Recurse }
    Check 'default' ((Load-Setting 'Intonation' 1 1) -eq 1 -and (Load-Setting 'Sound' 2 0) -eq 0) 'with no key, Intonation reads 1 and Sound 0'
    Save-Setting 'Sound' 2
    Check 'fresh' (Test-Path $prefKey) 'the first save on no key makes it'
    Save-Setting 'Furcsa' 1
    $sound = Load-Setting 'Sound' 2 0
    Check 'two' ($sound -eq 2 -and (Load-Setting 'Furcsa' 1 0) -eq 1) ("Sound 2 saved, then Furcsa: Sound reads $sound")
    $want = @{ Furcsa = 0; Sound = 1; Intonation = 0; Diagnostics = 1 }
    foreach ($n in @('Furcsa', 'Sound', 'Intonation', 'Diagnostics')) { Save-Setting $n $want[$n] }
    $lost = @(@('Furcsa', 'Sound', 'Intonation', 'Diagnostics') | Where-Object { (Load-Setting $_ 2 -12345) -ne $want[$_] })
    Check 'all four' ($lost.Count -eq 0) ("the dialog's four settings saved one after another: " +
                                           $(if ($lost.Count) { 'lost ' + ($lost -join ', ') } else { 'all kept' }))
    New-ItemProperty -Path $prefKey -Name 'Furcsa' -Value '1' -PropertyType String -Force | Out-Null
    New-ItemProperty -Path $prefKey -Name 'Sound' -Value 7 -PropertyType DWord -Force | Out-Null
    $furcsa = Load-Setting 'Furcsa' 1 0; $sound = Load-Setting 'Sound' 2 0
    Save-Setting 'Furcsa' 1
    $kind = (Get-Item $prefKey).GetValueKind('Furcsa')
    Check 'damaged' ($furcsa -eq 0 -and $sound -eq 0 -and $kind -eq 'DWord' -and (Load-Setting 'Furcsa' 1 0) -eq 1) (
        "Furcsa as the string 1 reads $furcsa, Sound 7 reads $sound; saved again, Furcsa is a $kind")
} finally {
    if (Test-Path $prefKey) { Remove-Item $prefKey -Recurse }
    # the tests' parent key, when this left it empty
    if ((Test-Path $parent) -and -not @(Get-ChildItem $parent).Count) { Remove-Item $parent }
}
if ($bad) { Write-Output "settings save: $bad FAILED"; exit 1 }
Write-Output 'settings save: all ok'
exit 0
