# End to end through Windows' own speech layers, for registered voices: each BraiLab voice speaks one sentence into
# wave files -- never to a device -- and says what came of it.  Run from 64-bit PowerShell for the x64 DLL, from
# %windir%\SysWOW64\WindowsPowerShell\v1.0\powershell.exe for the x86 one.  A fork of ssi263-speech's
# sapi/test_sapi.ps1; measure_sapi_format.py runs it on the development build and reads the files.
#
#   powershell -NoProfile -ExecutionPolicy Bypass -File test_sapi.ps1 -Stage <the registered stage> -OutDir <folder> [-Dev]
#
# Two layers, because they are two programs' worth of code around the same engine:
#   sapi   SAPI itself (sapi.dll: the SAPI.SpVoice object, as JAWS, Balabolka and every native program use it),
#          with its own engine site and its own format converter;
#   net    System.Speech (.NET), which drives the engine through an engine site of its own and converts formats
#          itself -- it never passes through sapi.dll's.
# For each voice and layer, into files named <bits>_<voice>_<layer>_...:
#   default.wav   the sentence into the layer's own wave format (22,050 Hz: the layer converts the engine's audio)
#   native.wav    the same into a wave file at the engine's own rate (nothing to convert)
#   marks.wav     the sentence with a bookmark in the middle.  System.Speech must report it (BookmarkReached); of
#                 SAPI's own object PowerShell can only see that the request was spoken (its Status.LastBookmark
#                 is empty after a request into a file, for Microsoft's own voices too)
# and a line: "voice <id> bits <n> names <..> sapi-default <ok|error:...> sapi-native <..> sapi-marks <..>
# net-default <..> net-native <..> net-marks <how many events>".  names: the token read back through SAPI -- its
# Hungarian name (asked for by LCID 40E), its English one (409), its vendor and its language are what was registered.
# Exit 1 when a voice failed or none is registered.  Plain ASCII, as register.ps1.
param([Parameter(Mandatory = $true)][string]$Stage, [string]$OutDir = $env:TEMP, [switch]$Dev)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Speech
$bits = if ([IntPtr]::Size -eq 8) { 64 } else { 32 }
$text = 'Ez egy hosszabb mondat a BraiLab hangjan, hogy legyen mit merni.'
$half1 = 'Ez egy hosszabb mondat,'
$half2 = 'hogy legyen mit merni.'
# the voices.txt of the stage: id, English name, language, Hungarian name, the rate the voice speaks at
$rates = @{}; $english = @{}; $hungarian = @{}
foreach ($line in [System.IO.File]::ReadAllLines((Join-Path $Stage 'voices.txt'), [System.Text.Encoding]::UTF8)) {
    $f = $line.Split("`t")
    if ($f.Count -ge 5) { $rates[$f[0]] = [int]$f[4]; $english[$f[0]] = $f[1]; $hungarian[$f[0]] = $f[3] }
}
# what register.ps1 writes beside the names: its mark on a development token, and the vendor
$mark = if ($Dev) { ' (development)' } else { '' }
$vendor = 'BraiLab' + $mark

# The token as SAPI reads it back: its name asked for in Hungarian (LCID 40E) and in English (409), and its vendor.
# 'ok' when each is what voices.txt and register.ps1 say, the names' accents and all.
function Token-Names($key, $id) {
    try {
        $v = New-Object -ComObject SAPI.SpVoice
        $t = @($v.GetVoices() | Where-Object { $_.Id -like ('*\' + $key) })[0]
        if (-not $t) { return 'error:no_token' }
        if ($t.GetDescription(0x40E) -cne ($hungarian[$id] + $mark)) { return 'error:the_Hungarian_name' }
        if ($t.GetDescription(0x409) -cne ($english[$id] + $mark)) { return 'error:the_English_name' }
        if ($t.GetAttribute('Vendor') -cne $vendor) { return 'error:the_vendor' }
        if ($t.GetAttribute('Language') -ne '40E') { return 'error:the_language' }
        return 'ok'
    } catch {
        return ('error:' + ($_.Exception.Message -replace '\s+', '_'))
    }
}
$list = New-Object System.Speech.Synthesis.SpeechSynthesizer
$ours = @($list.GetInstalledVoices() | Where-Object {
    $_.VoiceInfo.AdditionalInfo['Vendor'] -ceq $vendor })
$list.Dispose()
if ($ours.Count -eq 0) { Write-Output "FAIL bits $bits no BraiLab voices registered"; exit 1 }

# SAPI itself: one request into one wave file.  The file is the voice's output before anything is spoken.
# $rate 0: the file stream's own format (22,050 Hz 16-bit mono); else a WAVEFORMATEX at that rate.
function Speak-Sapi($key, $wav, $rate, $what, $flags) {
    try {
        $v = New-Object -ComObject SAPI.SpVoice
        $t = @($v.GetVoices() | Where-Object { $_.Id -like ('*\' + $key) })[0]
        if (-not $t) { return @('error:no_token', '') }
        $f = New-Object -ComObject SAPI.SpFileStream
        if ($rate) {
            $w = New-Object -ComObject SAPI.SpWaveFormatEx
            $w.FormatTag = 1; $w.Channels = 1; $w.SamplesPerSec = $rate; $w.BitsPerSample = 16
            $w.BlockAlign = 2; $w.AvgBytesPerSec = 2 * $rate
            $fmt = New-Object -ComObject SAPI.SpAudioFormat
            $fmt.SetWaveFormatEx($w)
            $f.Format = $fmt
        }
        $f.Open($wav, 3, $false)                 # SSFMCreateForWrite
        $v.AudioOutputStream = $f
        $v.Voice = $t
        [void]$v.Speak($what, $flags)            # synchronous
        $f.Close()
        return @('ok', '')
    } catch {
        return @(('error:' + ($_.Exception.Message -replace '\s+', '_')), '')
    }
}

# System.Speech: one request into one wave file.  The file is the output before anything is spoken.
function Speak-Net($name, $wav, $format, $prompt) {
    $s = New-Object System.Speech.Synthesis.SpeechSynthesizer
    $marks = 0
    $sid = 'bm_' + [guid]::NewGuid().ToString('N')
    try {
        if ($format) { $s.SetOutputToWaveFile($wav, $format) } else { $s.SetOutputToWaveFile($wav) }
        $s.SelectVoice($name)
        Register-ObjectEvent -InputObject $s -EventName BookmarkReached -SourceIdentifier $sid | Out-Null
        $t0 = Get-Date
        $p = $s.SpeakAsync($prompt)
        while (-not $p.IsCompleted) {
            if (((Get-Date) - $t0).TotalSeconds -gt 15) { $s.SpeakAsyncCancelAll(); throw 'no end after 15 s' }
            Start-Sleep -Milliseconds 20
        }
        Start-Sleep -Milliseconds 200
        $marks = @(Get-Event -SourceIdentifier $sid -ErrorAction SilentlyContinue).Count
        $state = 'ok'
    } catch {
        $state = 'error:' + ($_.Exception.Message -replace '\s+', '_')
    } finally {
        Unregister-Event -SourceIdentifier $sid -ErrorAction SilentlyContinue
        Get-Event -SourceIdentifier $sid -ErrorAction SilentlyContinue | Remove-Event
        try { $s.SetOutputToNull() } catch {}
        $s.Dispose()
    }
    return @($state, $marks)
}

$bad = 0
foreach ($v in $ours) {
    $name = $v.VoiceInfo.Name
    # System.Speech gives the token's key name; this PowerShell's own registry view is the one its SAPI reads
    $key = $v.VoiceInfo.Id
    $id = [string](Get-ItemProperty -Path ('HKLM:\SOFTWARE\Microsoft\Speech\Voices\Tokens\' + $key)).VoiceId
    $rate = if ($rates.ContainsKey($id)) { $rates[$id] } else { 0 }
    $file = Join-Path $OutDir ("{0}_{1}" -f $bits, ($id -replace '[^A-Za-z0-9]', '_'))

    $sd = Speak-Sapi $key ($file + '_sapi_default.wav') 0 $text 0
    $sn = if ($rate) { Speak-Sapi $key ($file + '_sapi_native.wav') $rate $text 0 } else { @('error:no_rate', '') }
    $sm = Speak-Sapi $key ($file + '_sapi_marks.wav') 0 ($half1 + ' <bookmark mark="7"/> ' + $half2) 8     # SVSFIsXML

    # The prompt in the voice's own language.  A PromptBuilder made without one is in this user's language, and
    # System.Speech then speaks it with another installed voice of that language, whatever SelectVoice chose
    # (measured: an English Windows gave these requests to some English voice, and this engine was never called).
    $plain = New-Object System.Speech.Synthesis.PromptBuilder -ArgumentList $v.VoiceInfo.Culture
    $plain.AppendText($text)
    $nd = Speak-Net $name ($file + '_net_default.wav') $null $plain
    $nn = @('error:no_rate', 0)
    if ($rate) {
        $fmt = New-Object System.Speech.AudioFormat.SpeechAudioFormatInfo($rate,
            [System.Speech.AudioFormat.AudioBitsPerSample]::Sixteen, [System.Speech.AudioFormat.AudioChannel]::Mono)
        $nn = Speak-Net $name ($file + '_net_native.wav') $fmt $plain
    }
    $marked = New-Object System.Speech.Synthesis.PromptBuilder -ArgumentList $v.VoiceInfo.Culture
    $marked.AppendText($half1); $marked.AppendBookmark('7'); $marked.AppendText($half2)
    $nm = Speak-Net $name ($file + '_net_marks.wav') $null $marked

    $names = Token-Names $key $id
    $ok = $sd[0] -eq 'ok' -and $sn[0] -eq 'ok' -and $sm[0] -eq 'ok' -and $names -eq 'ok' -and
          $nd[0] -eq 'ok' -and $nn[0] -eq 'ok' -and $nm[0] -eq 'ok' -and $nm[1] -ge 1
    if (-not $ok) { $bad++ }
    Write-Output ("voice {0} bits {1} names {8} sapi-default {2} sapi-native {3} sapi-marks {4} net-default {5} net-native {6} net-marks {7}" -f `
        $id, $bits, $sd[0], $sn[0], $sm[0], $nd[0], $nn[0],
        $(if ($nm[0] -eq 'ok') { $nm[1] } else { $nm[0] }), $names)
}
if ($bad) { exit 1 } else { exit 0 }
