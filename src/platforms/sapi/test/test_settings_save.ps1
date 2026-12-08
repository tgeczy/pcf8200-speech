# The SAPI settings dialog's own reading and writing of the two settings files, on files of the test's own.
# A fork of ssi263-speech's sapi/test_settings_save.ps1, for settings kept the way panthera-speech keeps them.
#
# The lesson the sibling's test holds: its Save-Setting once emptied the whole registry key before writing one value,
# so each change erased every other setting, which the engine then read as its default while the dialog still showed
# them.  Here a setting is a line of a file, and the same must hold of the file: a save changes its own line.
#
# This runs the dialog's own functions, taken from settings.ps1 by PowerShell's parser (Read-SettingsFile,
# Get-FileSetting, Load-Setting, Set-SettingsFileValue, Save-Setting), on two files in a folder under %TEMP%, which
# it removes after:
#   default     with no file, each setting reads as its default
#   fresh       the first save makes both files, each with its two lines of comment and the one value
#   both        a save is in the user's file and in the machine's
#   others      a save leaves every other line of a file as it was: comments, a value under another name, nonsense
#   in place    a value named twice becomes one line, where the first stood
#   inherited   a value this person only inherits from the machine's file is not written into theirs by a save
#   user wins   a value in both files reads as the user's
#   machine     with no user file the machine's reads (the Windows sign-in screen's case)
#   falls       a value in the user's file that is not a setting reads as the machine's good one
#   damaged     a quoted word where a number belongs, a number outside the list and a line that cannot be read are
#               the default, and a save over one writes a number
#   unwritable  a machine file that cannot be written: the user's is written, and which one failed is kept
#
#   powershell -NoProfile -ExecutionPolicy Bypass -File src\platforms\sapi\test\test_settings_save.ps1    exit 1 on any failure
#   BRAILAB_SAVE_BREAK=dump       a file written again from what was read of it       -- must fail: others
#   BRAILAB_SAVE_BREAK=user       a save written to the user's file only              -- must fail: both
#   BRAILAB_SAVE_BREAK=effective  a save writing every setting as it now reads        -- must fail: inherited
#   BRAILAB_SAVE_BREAK=machine    the machine's file read before the user's           -- must fail: user wins
#   BRAILAB_SAVE_BREAK=stop       a bad value in the user's file ending the lookup    -- must fail: falls
#   BRAILAB_SAVE_BREAK=loose      whatever number stands in a value taken             -- must fail: damaged
$ErrorActionPreference = 'Stop'
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$script = Join-Path (Split-Path -Parent $here) 'settings.ps1'
$tokens = $null; $errors = $null
$ast = [System.Management.Automation.Language.Parser]::ParseFile($script, [ref]$tokens, [ref]$errors)
$bad = 0
# the three values the functions share, and the functions
foreach ($assignment in ($ast.EndBlock.Statements | Where-Object {
        $_ -is [System.Management.Automation.Language.AssignmentStatementAst] -and
        @('$blank', '$bytewise', '$byteOrderMark') -contains $_.Left.Extent.Text })) {
    . ([ScriptBlock]::Create($assignment.Extent.Text))
}
$functions = $ast.FindAll({ param($n) $n -is [System.Management.Automation.Language.FunctionDefinitionAst] }, $true)
$source = @{}
foreach ($name in 'Read-SettingsFile', 'Get-FileSetting', 'Load-Setting', 'Set-SettingsFileValue', 'Save-Setting') {
    $source[$name] = ($functions | Where-Object { $_.Name -eq $name }).Extent.Text
    if (-not $source[$name]) { Write-Output "FAIL  settings.ps1 has no $name"; exit 1 }
}
if (-not $blank -or -not $bytewise -or -not $byteOrderMark) { Write-Output 'FAIL  settings.ps1 lacks a value the functions share'; exit 1 }
switch ($env:BRAILAB_SAVE_BREAK) {
    'dump' {
        $source['Set-SettingsFileValue'] = @'
function Set-SettingsFileValue([string]$path, [string]$name, [int]$value) {
    $lines = @(); $placed = $false
    try {
    foreach ($entry in (Read-SettingsFile $path)) {
        if ($entry.Name -eq $name) { if (-not $placed) { $lines += ('{0} = {1}' -f $name, $value); $placed = $true } }
        elseif ($null -ne $entry.Number) { $lines += ('{0} = {1}' -f $entry.Name, $entry.Number) }
    }
    if (-not $placed) { $lines += ('{0} = {1}' -f $name, $value) }
    $folder = Split-Path -Parent $path
    if (-not (Test-Path -LiteralPath $folder)) { New-Item -ItemType Directory -Path $folder -Force | Out-Null }
    [IO.File]::WriteAllText($path, (($lines -join "`r`n") + "`r`n"))
    } catch { return $false }
    $true
}
'@
    }
    'user' {
        $source['Save-Setting'] = 'function Save-Setting([string]$name, [int]$value) { ' +
            '$script:userUnsaved = -not (Set-SettingsFileValue $userSettingsFile $name $value); $script:machineUnsaved = $false }'
    }
    'effective' {
        $source['Save-Setting'] = 'function Save-Setting([string]$name, [int]$value) { ' +
            '$now = @{ Furcsa = (Load-Setting Furcsa 1 0); Sound = (Load-Setting Sound 2 0); Intonation = (Load-Setting Intonation 1 1); ' +
            'Diagnostics = (Load-Setting Diagnostics 1 0) }; $now[$name] = $value; ' +
            'foreach ($n in @($now.Keys)) { foreach ($p in @($userSettingsFile, $machineSettingsFile)) { [void](Set-SettingsFileValue $p $n $now[$n]) } } }'
    }
    'machine' {
        $source['Load-Setting'] = 'function Load-Setting([string]$name, [int]$max, [int]$default) { ' +
            'foreach ($path in @($machineSettingsFile, $userSettingsFile)) { $v = Get-FileSetting $path $name $max; if ($null -ne $v) { return $v } }; $default }'
    }
    'stop' {
        $source['Load-Setting'] = 'function Load-Setting([string]$name, [int]$max, [int]$default) { ' +
            'foreach ($path in @($userSettingsFile, $machineSettingsFile)) { $v = Get-FileSetting $path $name $max; if ($null -ne $v) { return $v }; ' +
            'if ((Test-Path -LiteralPath $path) -and ([IO.File]::ReadAllText($path) -match (''(?m)^\s*'' + $name + ''\s*=''))) { return $default } }; $default }'
    }
    'loose' {
        $source['Get-FileSetting'] = 'function Get-FileSetting([string]$path, [string]$name, [int]$max) { ' +
            'if (-not (Test-Path -LiteralPath $path)) { return $null }; $found = $null; ' +
            'foreach ($line in [IO.File]::ReadAllLines($path)) { if ($line -match (''^\s*'' + $name + ''\s*=\D*(\d+)'')) { $found = [int]$matches[1] } }; $found }'
    }
}
foreach ($name in @($source.Keys)) { . ([ScriptBlock]::Create($source[$name])) }

function Check([string]$name, [bool]$ok, [string]$detail) {
    if ($ok) { Write-Output ('ok    {0,-10} {1}' -f $name, $detail) }
    else { Write-Output ('FAIL  {0,-10} {1}' -f $name, $detail); $script:bad++ }
}
function Text([string]$path) { if (Test-Path -LiteralPath $path) { [Text.Encoding]::UTF8.GetString([IO.File]::ReadAllBytes($path)) } else { $null } }
function Put([string]$path, [string]$text) {
    $folder = Split-Path -Parent $path
    if (-not (Test-Path -LiteralPath $folder)) { New-Item -ItemType Directory -Path $folder -Force | Out-Null }
    [IO.File]::WriteAllBytes($path, [Text.Encoding]::UTF8.GetBytes($text))
}
function Fresh {
    if (Test-Path -LiteralPath $root) { Remove-Item -LiteralPath $root -Recurse -Force }
    $script:userUnsaved = $false; $script:machineUnsaved = $false
}
$head = "# BraiLab SAPI settings.  Written by the settings program; safe to edit by hand.`r`n" +
        "# A line is: Name = number.  A line that cannot be read is passed over.`r`n"
$root = Join-Path $env:TEMP ("brailab_settings_save_" + $PID)
$userSettingsFile = Join-Path $root 'user\BraiLab SAPI\settings.toml'
$machineSettingsFile = Join-Path $root 'machine\BraiLab SAPI\settings.toml'

try {
    Fresh
    Check 'default' ((Load-Setting 'Furcsa' 1 0) -eq 0 -and (Load-Setting 'Sound' 2 0) -eq 0 -and (Load-Setting 'Intonation' 1 1) -eq 1) 'with no file, Furcsa reads 0, Sound 0 and Intonation 1'
    Save-Setting 'Sound' 2
    Check 'fresh' ((Text $userSettingsFile) -ceq ($head + "Sound = 2`r`n")) 'the first save makes the file: two lines of comment and the value'
    Check 'both' ((Text $machineSettingsFile) -ceq (Text $userSettingsFile) -and $null -ne (Text $machineSettingsFile)) 'the save is in the machine''s file as in the user''s'

    Fresh
    $mine = "# my notes`r`n`r`nSound = 1   # bright`r`nUnknown = `"word`"`r`nnonsense`r`nFurcsa = 0`r`nfurcsa = 1`r`n"
    Put $userSettingsFile $mine
    Save-Setting 'Intonation' 0
    Check 'others' ((Text $userSettingsFile) -ceq ($mine + "Intonation = 0`r`n")) 'a save adds its line and leaves every other as it was'
    Save-Setting 'Furcsa' 1
    $want = "# my notes`r`n`r`nSound = 1   # bright`r`nUnknown = `"word`"`r`nnonsense`r`nFurcsa = 1`r`nIntonation = 0`r`n"
    Check 'in place' ((Text $userSettingsFile) -ceq $want) 'a value named twice becomes one line, where the first stood'

    Fresh
    Put $machineSettingsFile "Sound = 1`r`nIntonation = 0`r`n"
    $shown = '{0} {1}' -f (Load-Setting 'Sound' 2 0), (Load-Setting 'Intonation' 1 1)
    Save-Setting 'Furcsa' 1
    Check 'machine' ($shown -eq '1 0') ("with no user file the machine's Sound 1 and Intonation 0 read: $shown")
    Check 'inherited' ((Text $userSettingsFile) -ceq ($head + "Furcsa = 1`r`n") -and
                       (Text $machineSettingsFile) -ceq "Sound = 1`r`nIntonation = 0`r`nFurcsa = 1`r`n") 'a save writes its own value, not the ones this person inherits'

    Fresh
    Put $userSettingsFile "Furcsa = 0`r`nSound = `"bright`"`r`nIntonation = 5`r`n"
    Put $machineSettingsFile "Furcsa = 1`r`nSound = 2`r`nIntonation = 0`r`n"
    $furcsa = Load-Setting 'Furcsa' 1 0
    Check 'user wins' ($furcsa -eq 0) ("Furcsa 0 in the user's file and 1 in the machine's reads $furcsa")
    $shown = '{0} {1}' -f (Load-Setting 'Sound' 2 0), (Load-Setting 'Intonation' 1 1)
    Check 'falls' ($shown -eq '2 0') ("a quoted word and a 5 in the user's file read as the machine's 2 and 0: $shown")

    Fresh
    Put $userSettingsFile "Furcsa = `"1`"`r`nSound = 7`r`nIntonation = 0 or 1`r`n"
    $shown = '{0} {1} {2}' -f (Load-Setting 'Furcsa' 1 0), (Load-Setting 'Sound' 2 0), (Load-Setting 'Intonation' 1 1)
    Save-Setting 'Furcsa' 1
    Check 'damaged' ($shown -eq '0 0 1' -and (Text $userSettingsFile) -ceq "Furcsa = 1`r`nSound = 7`r`nIntonation = 0 or 1`r`n" -and (Load-Setting 'Furcsa' 1 0) -eq 1) (
        "a quoted 1, a 7 and words after a number read $shown; saved again, Furcsa's line is a number")

    Fresh
    Put (Join-Path $root 'machine') 'a file where the folder should be'
    Save-Setting 'Furcsa' 1
    Check 'unwritable' ((Text $userSettingsFile) -ceq ($head + "Furcsa = 1`r`n") -and $script:machineUnsaved -and -not $script:userUnsaved) (
        "the machine's file cannot be made: the user's is written, and the machine's is the one marked as not saved")
} finally {
    if (Test-Path -LiteralPath $root) { Remove-Item -LiteralPath $root -Recurse -Force }
}
if ($bad) { Write-Output "settings save: $bad FAILED"; exit 1 }
Write-Output 'settings save: all ok'
exit 0
