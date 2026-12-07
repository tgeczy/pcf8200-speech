param([switch]$Register, [switch]$Unregister, [switch]$Dev)
# Voice tokens for the BraiLab SAPI engine: the COM class (both DLL bitnesses) and one token per voice in voices.txt
# (the plain voices this stage can make, listed by the engine's own loading code at build time; furcsa and the bright
# sound are settings of a voice, kept by settings.ps1, and get no token), in both registry views.
# A trimmed fork of ssi263-speech's sapi/register.ps1.
#
# PowerShell 2.0's dialect on purpose (stock Windows 7): no $PSScriptRoot, the 32-bit view written directly.  And
# plain ASCII: Windows PowerShell reads a script without a byte order mark in the system's code page, so every
# letter outside ASCII is spelled by its number below, and the Hungarian names come from voices.txt (UTF-8).
# Run elevated:
#   -Register        the COM class and every token
#   -Unregister      both taken away
#   -Dev             with either: the development stage (build.ps1 -Dev), under its own class and its own token
#                    names, marked "(development)".  Only the tests register it, and they take it away again.
$ErrorActionPreference = 'Stop'
$stage = Split-Path -Parent $MyInvocation.MyCommand.Path
# a development stage is registered only as one, and an installation never as one: the DLL serves one class
if ((Test-Path (Join-Path $stage 'DEVELOPMENT.txt')) -ne [bool]$Dev) {
    Write-Host '-Dev goes with a development stage (build.ps1 -Dev), and only with one.'
    exit 2
}
if ($Dev) { $clsid = '{03d5069c-7e7f-4c7a-8b8c-d1e4150efbce}'; $prefix = 'BraiLabSAPIDev_'; $mark = ' (development)' }
else { $clsid = '{eae261d2-e743-4b70-a4d8-8ae5a7f51419}'; $prefix = 'BraiLabSAPI_'; $mark = '' }
# The vendor names the package, not a person: whose work each voice is stands in licenses\DISTRIBUTION.txt.
$vendor = 'BraiLab' + $mark
$views = @('HKLM:\SOFTWARE\Microsoft\Speech\Voices\Tokens')
if ([IntPtr]::Size -eq 8 -or $env:PROCESSOR_ARCHITEW6432) {
    $views += 'HKLM:\SOFTWARE\Wow6432Node\Microsoft\Speech\Voices\Tokens'
}
$windir = $env:SystemRoot
# The 64-bit regsvr32 lives in System32 -- from a 32-bit PowerShell that name is redirected, Sysnative is the way in.
$sys64 = Join-Path $windir 'Sysnative\regsvr32.exe'
if (!(Test-Path $sys64)) { $sys64 = Join-Path $windir 'System32\regsvr32.exe' }
$sys32 = Join-Path $windir 'SysWOW64\regsvr32.exe'
$x64dll = Join-Path $stage 'x64\brailab_sapi.dll'
$x86dll = Join-Path $stage 'x86\brailab_sapi.dll'

# What Unregister runs: (regsvr32, DLL) for each DLL this Windows has registered, as -Register registers them below.
# A 64-bit Windows (SysWOW64 there): the x64 DLL by the 64-bit regsvr32, the x86 one by SysWOW64's; a 32-bit Windows:
# the x86 DLL by its only regsvr32 (the case the sibling once missed: test_unregister.ps1).
function Unregister-Plan {
    $plan = @()
    if (Test-Path $sys32) {
        if (Test-Path $x64dll) { $plan += ,@($sys64, $x64dll) }
        if (Test-Path $x86dll) { $plan += ,@($sys32, $x86dll) }
    } elseif (Test-Path $x86dll) {
        $plan += ,@($sys64, $x86dll)
    }
    return ,$plan
}

# Every token of this engine, by its prefix and not by today's voice list: a token an earlier build registered for a
# voice this one no longer lists goes too (test_unregister.ps1).
function Remove-Voices {
    foreach ($view in $views) {
        if (!(Test-Path $view)) { continue }
        Get-ChildItem $view | Where-Object { $_.PSChildName -like "$prefix*" } | ForEach-Object {
            Remove-Item -Recurse -Force $_.PSPath
        }
    }
}

# The token's Language: the Windows LCID (hex) of the voice's language.  Every voice of the table is Hungarian
# today; a language this does not know is registered as Hungarian too, the BraiLab's own.
function Language-Code([string]$lang) {
    switch ($lang.Replace('_', '-').ToLower().Split('-')[0]) {
        'hu' { return '40E' }
        'en' { return '409' }
        'de' { return '407' }
        default { return '40E' }
    }
}

function Run-Regsvr32([string]$exe, [string[]]$arguments, [string]$what) {
    $p = Start-Process -FilePath $exe -ArgumentList $arguments -Wait -PassThru
    if ($p.ExitCode) { throw "regsvr32 ($what) failed: $($p.ExitCode)" }
}

if ($Unregister) {
    Remove-Voices
    foreach ($step in (Unregister-Plan)) { Run-Regsvr32 $step[0] @('/s', '/u', "`"$($step[1])`"") 'unregister' }
    Write-Host "BraiLab SAPI voices$mark removed."
    exit 0
}
if (!$Register) { Write-Host 'Use -Register or -Unregister (elevated).'; exit 2 }

# The COM class, in each view: the x64 DLL for 64-bit programs, the x86 DLL for 32-bit ones.  A 32-bit Windows has
# only the x86 DLL (no SysWOW64 there: its own regsvr32 is the 32-bit one).
if (Test-Path $sys32) {
    if (Test-Path $x64dll) { Run-Regsvr32 $sys64 @('/s', "`"$x64dll`"") 'x64' }
    Run-Regsvr32 $sys32 @('/s', "`"$x86dll`"") 'x86'
} else {
    Run-Regsvr32 $sys64 @('/s', "`"$x86dll`"") 'x86'
}

# The voices, as the engine's loading code listed them from this stage when it was built (build.ps1, voices.txt):
# "id<TAB>English name<TAB>language<TAB>Hungarian name<TAB>sample rate", UTF-8, and after those what the voice takes
# of the settings, which is settings.ps1's to read.  Only what the stage can make is in the list, so a voice whose
# plug-in is not installed gets no token.
$listing = [System.IO.File]::ReadAllText((Join-Path $stage 'voices.txt'), [System.Text.Encoding]::UTF8)
$voices = @($listing -split "`r?`n" | Where-Object { $_ -match "`t" })
if ($voices.Count -eq 0) { throw 'voices.txt lists no voices' }

Remove-Voices
foreach ($line in $voices) {
    $f = $line.Split("`t")
    $id, $name, $lang, $nameHu = $f[0], ($f[1] + $mark), $f[2], ($f[3] + $mark)
    $key = $prefix + ($id -replace '[^A-Za-z0-9]', '_')
    foreach ($view in $views) {
        if (!(Test-Path $view)) { New-Item -Path $view -Force | Out-Null }
        $tok = Join-Path $view $key
        New-Item -Path $tok -Force | Out-Null
        # the name a program shows: the default, and the one SAPI picks by the user's language (a value named by
        # the language's LCID, as Microsoft's own tokens carry "409"): Hungarian for a Hungarian Windows
        Set-ItemProperty -Path $tok -Name '(default)' -Value $name
        Set-ItemProperty -Path $tok -Name '409' -Value $name
        Set-ItemProperty -Path $tok -Name '40E' -Value $nameHu
        Set-ItemProperty -Path $tok -Name 'CLSID' -Value $clsid
        Set-ItemProperty -Path $tok -Name 'VoiceId' -Value $id
        $attr = Join-Path $tok 'Attributes'
        New-Item -Path $attr -Force | Out-Null
        Set-ItemProperty -Path $attr -Name 'Name' -Value $name
        Set-ItemProperty -Path $attr -Name 'Gender' -Value 'Male'
        Set-ItemProperty -Path $attr -Name 'Age' -Value 'Adult'
        Set-ItemProperty -Path $attr -Name 'Language' -Value (Language-Code $lang)
        Set-ItemProperty -Path $attr -Name 'Vendor' -Value $vendor
    }
    Write-Host "registered $name ($id)"
}
