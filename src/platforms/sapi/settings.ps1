# BraiLab SAPI settings -- the voices, their registration, and the settings SAPI's own requests cannot carry:
# furcsa, the sound and intonation of the BraiLab PC voice.
#
# A trimmed fork of ssi263-speech's sapi/settings.ps1, with the same layout: the voice list comes from voices.txt
# (what the engine's own loading code listed from this installation when it was built, with what each voice takes
# of the settings: the voice table's own answers), registration goes through register.ps1 elevated, and the settings
# sit below.  Rate, pitch and volume stay SAPI's own.
#
# The settings are kept in two files, never in the registry (bls_native.h says what each value is, and how the
# engine reads the files): this person's, %APPDATA%\BraiLab SAPI\settings.toml, and the machine's,
# %ProgramData%\BraiLab SAPI\settings.toml, which is what an account that chose nothing speaks with -- the Windows
# sign-in screen above all, which speaks as SYSTEM.  A setting is saved the moment it is changed, to both files, as
# its own line and nothing else: every other line of a file stays as it is, and a value this person only inherits
# is never written down as their choice.  The shape is panthera-speech's sapi/settings.ps1.  The engine reads furcsa
# and intonation when a request begins, so a change is heard in the next thing spoken, in every SAPI program at
# once; the sound decides the sample rate, which a program is told once, so a change of sound is heard when a
# program next chooses the voice.
#
# Two languages: English here, in $T; Hungarian in settings.hu.txt beside this script ("key = text" lines, UTF-8),
# taken when Windows shows its own texts in Hungarian, or with -Language hu.  A key the Hungarian file does not have
# stays English.
#
# PowerShell 2.0's dialect, like register.ps1: stock Windows 7 has no newer engine.  And plain ASCII: Windows
# PowerShell reads a script without a byte order mark in the system's code page, so no letter outside ASCII stands
# here (the Hungarian texts and the voices' Hungarian names are read from files, as UTF-8).
#
# -Check: build the dialog and fill it, print what it shows (UTF-8), and exit without showing it (the tests).
# -Language en|hu: the language, whatever Windows shows.
# -Do "furcsa=1;sound=2;intonation=0;diagnostics=1": with -Check's printing, after the controls were set as a
#   person would set them (each control's own handler saves).  For the tests only: it is refused unless this is a
#   development stage (build.ps1 -Dev) and BRAILAB_SAPI_SETTINGS_USER and BRAILAB_SAPI_SETTINGS_MACHINE name the
#   test's own two files, so it can never write anybody's settings.
# -ShowPaths: print where the two settings files are, and exit; nothing is read.
param([switch]$Check, [string]$Language = '', [string]$Do = '', [switch]$ShowPaths)
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing
[Windows.Forms.Application]::EnableVisualStyles()

$stage = Split-Path -Parent $MyInvocation.MyCommand.Path
$registerScript = Join-Path $stage 'register.ps1'
# A development stage has its own class, token names and settings folder (register.ps1 -Dev, brailab_sapi.cpp), and
# takes the two settings files a test names (full paths; with either named, the one that is not is no file at all);
# an installation never does.
$dev = Test-Path (Join-Path $stage 'DEVELOPMENT.txt')
if ($dev) { $settingsFolder = 'BraiLab SAPI (development)'; $tokenPrefix = 'BraiLabSAPIDev_'; $registerMore = ' -Dev' }
else { $settingsFolder = 'BraiLab SAPI'; $tokenPrefix = 'BraiLabSAPI_'; $registerMore = '' }
function Get-SettingsFilePath([string]$base) {
    if ($base) { return (Join-Path (Join-Path $base $settingsFolder) 'settings.toml') }
    ''
}
$userSettingsFile = Get-SettingsFilePath ([Environment]::GetFolderPath('ApplicationData'))
$machineSettingsFile = Get-SettingsFilePath ([Environment]::GetFolderPath('CommonApplicationData'))
$testFiles = $dev -and ($env:BRAILAB_SAPI_SETTINGS_USER -or $env:BRAILAB_SAPI_SETTINGS_MACHINE)
if ($testFiles) {
    $userSettingsFile = [string]$env:BRAILAB_SAPI_SETTINGS_USER
    $machineSettingsFile = [string]$env:BRAILAB_SAPI_SETTINGS_MACHINE
}
if ($ShowPaths) {
    Write-Output ('user: ' + $userSettingsFile)
    Write-Output ('machine: ' + $machineSettingsFile)
    exit 0
}
if ($Do -and -not ($testFiles -and $userSettingsFile -and $machineSettingsFile)) {
    Write-Output 'refused: -Do changes settings and is the tests'' own: a development stage and BRAILAB_SAPI_SETTINGS_USER, _MACHINE'
    exit 2
}
$tokenRoots = @('HKLM:\SOFTWARE\Microsoft\Speech\Voices\Tokens', 'HKLM:\SOFTWARE\Wow6432Node\Microsoft\Speech\Voices\Tokens')

# ---- the texts ------------------------------------------------------------------------------------------------------
# An "&" stands before a control's access key (Alt and that letter); each key is its own in each language
# (test_settings_texts.py).  {0}, {1}: what the line is told of.
$T = @{
    title = 'BraiLab SAPI settings'
    voices = '&Voices:'
    voices_name = 'Voices'
    voices_desc = 'The BraiLab voices this installation carries, and whether each is registered with SAPI'
    voice_line = '{0} - {1}'
    registered = 'registered'
    not_registered = 'not registered'
    status_name = 'Status'
    status_none = 'The voices could not be listed: the installation may be damaged. Reinstall BraiLab SAPI.'
    status_all = 'Every voice ({0}) is registered with SAPI, for 32-bit and 64-bit programs.'
    status_zero = 'No voice is registered with SAPI. Use Register to make them available.'
    status_some = '{0} of {1} voices are registered. Use Register to add the rest.'
    status_user = 'The setting could not be saved to your settings file, {0}.'
    status_machine = 'The setting is saved for you. The copy for every account of this computer, {0}, could not be written, so the Windows sign-in screen speaks with the settings it had.'
    register = '&Register'
    unregister = 'Unre&gister'
    close = '&Close'
    group_none = 'Voice options'
    furcsa = '&Furcsa (weird voice)'
    furcsa_name = 'Furcsa (weird voice)'
    furcsa_desc = 'The BraiLab''s own second voice, as its program makes it. Off by default. Takes effect with the next thing spoken.'
    sound = '&Sound:'
    sound_name = 'Sound'
    sound_0 = 'Original (10 kHz)'
    sound_1 = 'Bright (48 kHz)'
    sound_2 = 'Bright with mirror images (48 kHz, experimental)'
    sound_desc = 'Original is the chip''s own sound, and the default. Bright carries the hiss of the consonants on above 5 kHz; with mirror images, the vowels'' mirror images are heard up there as well. A change is heard the next time a program chooses the voice.'
    intonation = '&Intonation'
    intonation_name = 'Intonation'
    intonation_desc = 'On by default. Off, each clause is held at the pitch it starts on. Takes effect with the next thing spoken.'
    notes_name = 'About these settings'
    note_when = 'Furcsa and intonation take effect with the next thing spoken. A change of sound is heard the next time a program chooses the voice: restart the program, or choose the voice in it again.'
    note_other = '{0}: this voice has no furcsa and no other sound, and the intonation setting does not reach it.'
    note_where = 'The settings are kept in two files, and each change is written to both: yours, {0}, and one for every account of this computer, {1}, which is what the Windows sign-in screen speaks with.'
    note_no_voice = 'This installation has no voice these settings belong to. What was set is kept.'
    diagnostics = 'Write a &diagnostic log'
    diagnostics_name = 'Write a diagnostic log'
    diagnostics_desc = 'Off by default. Records what the engine did, not what was spoken, to a file in your temp folder. Turn it on only if a bug report asks for it.'
    msg_title = 'BraiLab SAPI'
    msg_register_failed = 'Registration failed.'
    msg_registered = 'The BraiLab voices were registered for 32-bit and 64-bit SAPI.'
    msg_unregister_failed = 'Unregistration failed.'
    msg_unregistered = 'The BraiLab voices were unregistered.'
}
# Another language's texts: "key = text" a line, UTF-8; a line that is not one (a comment, an empty line) is passed over.
function Read-Texts([string]$path) {
    $out = @{}
    try {
        $all = [System.IO.File]::ReadAllText($path, [System.Text.Encoding]::UTF8)
        foreach ($line in ($all -split "`r?`n")) {
            if ($line -match '^\s*([A-Za-z0-9_]+)\s*=\s?(.*)$') { $out[$matches[1]] = $matches[2].TrimEnd() }
        }
    } catch {}
    $out
}
$lang = $Language
if (-not $lang) { $lang = [System.Threading.Thread]::CurrentThread.CurrentUICulture.TwoLetterISOLanguageName }
$lang = $lang.ToLower()
if ($lang -eq 'hu') {
    $hu = Read-Texts (Join-Path $stage 'settings.hu.txt')
    foreach ($k in @($T.Keys)) { if ($hu.ContainsKey($k) -and $hu[$k]) { $T[$k] = $hu[$k] } }
} else { $lang = 'en' }

# ---- the settings: two files ------------------------------------------------------------------------------------------
# Flat TOML, UTF-8, as the engine reads it (bls_native.c; the two readers are held to each other by the tests):
# "Name = number" a line, "#" begins a comment, `true` and `false` are 1 and 0.  A line that cannot be read is no
# line at all.  A file is handled byte for byte, as the engine handles it: each byte a character (Latin-1), so
# that a file which is not UTF-8 at all is read as the engine reads it, and written back as it was.
$blank = [char[]]" `t`r"
$bytewise = [Text.Encoding]::GetEncoding(28591)
$byteOrderMark = [string][char]0xEF + [char]0xBB + [char]0xBF
# One file as a list of @{Name; Number}, in the file's order: Number is $null for a quoted word, which is a value
# of the wrong kind.  A file that is not there, or cannot be read, is an empty list.
function Read-SettingsFile([string]$path) {
    $table = New-Object Collections.ArrayList
    if (-not $path) { return ,$table }
    try {
        if (-not (Test-Path -LiteralPath $path)) { return ,$table }
        if ((Get-Item -LiteralPath $path -Force).Length -gt 1MB) { return ,$table }
        $text = $bytewise.GetString([IO.File]::ReadAllBytes($path))
    } catch { return ,$table }
    if ($text.StartsWith($byteOrderMark, [StringComparison]::Ordinal)) { $text = $text.Substring(3) }
    foreach ($raw in $text.Split([char]10)) {
        $line = $raw.Trim($blank)
        if (-not $line -or $line[0] -eq '#') { continue }
        $eq = $line.IndexOf('=')
        if ($eq -lt 0) { continue }
        $name = $line.Substring(0, $eq).Trim($blank)
        $rest = $line.Substring($eq + 1).Trim($blank)
        if ($name -notmatch '^[A-Za-z0-9_-]{1,23}$' -or -not $rest) { continue }
        if ($rest[0] -eq '"') {
            # a quoted word: closed, a backslash taking the next character with it
            $closed = $false; $i = 1
            while ($i -lt $rest.Length) {
                if ($rest[$i] -eq '\' -and $i + 1 -lt $rest.Length) { $i += 2; continue }
                if ($rest[$i] -eq '"') { $closed = $true; break }
                $i++
            }
            if ($closed) { [void]$table.Add(@{ Name = $name; Number = $null }) }
            continue
        }
        $hash = $rest.IndexOf('#')
        if ($hash -ge 0) { $rest = $rest.Substring(0, $hash).Trim($blank) }
        if ($rest -ceq 'true') { [void]$table.Add(@{ Name = $name; Number = 1 }) }
        elseif ($rest -ceq 'false') { [void]$table.Add(@{ Name = $name; Number = 0 }) }
        elseif ($rest -match '^[+-]?[0-9]{1,10}$') {
            $n = [long]$rest
            if ($n -ge -2147483648 -and $n -le 2147483647) { [void]$table.Add(@{ Name = $name; Number = [int]$n }) }
        }
    }
    return ,$table
}
# A value in one file: the last line that names it, when it is a number from 0 to $max; else $null, and the next
# source is asked.
function Get-FileSetting([string]$path, [string]$name, [int]$max) {
    $there = $false; $number = $null
    foreach ($entry in (Read-SettingsFile $path)) {
        if ([string]::Equals([string]$entry.Name, $name, [StringComparison]::OrdinalIgnoreCase)) { $there = $true; $number = $entry.Number }
    }
    if ($there -and $null -ne $number -and $number -ge 0 -and $number -le $max) { return [int]$number }
    $null
}
# A setting as the engine reads it: this person's file, then the machine's, then the default.  A value of the wrong
# kind, or a number outside the list, is not a setting: the dialog shows what is spoken.
function Load-Setting([string]$name, [int]$max, [int]$default) {
    foreach ($path in @($userSettingsFile, $machineSettingsFile)) {
        $v = Get-FileSetting $path $name $max
        if ($null -ne $v) { return $v }
    }
    $default
}
# One value in one file, every other line of it left as it stands -- comments, values this program does not know,
# lines it cannot read, each with its own line end.  The first line that names the value is rewritten in place and
# any other such line dropped; with none, a line is added at the end.  A new file begins with two lines of comment.
# Written whole beside the file and then swapped in, because the engine may be reading it in another process at
# that very moment.  $true when it is on disk.
function Set-SettingsFileValue([string]$path, [string]$name, [int]$value) {
    if (-not $path) { return $false }
    $tmp = $path + '.tmp'
    try {
        $mark = ''
        $exists = Test-Path -LiteralPath $path
        if ($exists) {
            if ((Get-Item -LiteralPath $path -Force).Length -gt 1MB) { return $false }
            $text = $bytewise.GetString([IO.File]::ReadAllBytes($path))
            if ($text.StartsWith($byteOrderMark, [StringComparison]::Ordinal)) { $mark = $byteOrderMark; $text = $text.Substring(3) }
            $pieces = [regex]::Split($text, '(?<=\n)')
        } else {
            $pieces = @("# BraiLab SAPI settings.  Written by the settings program; safe to edit by hand.`r`n",
                        "# A line is: Name = number.  A line that cannot be read is passed over.`r`n")
        }
        $mine = New-Object Text.RegularExpressions.Regex(('^[ \t]*' + [regex]::Escape($name) + '[ \t]*='), 'IgnoreCase, CultureInvariant')
        $line = '{0} = {1}' -f $name, $value
        $kept = New-Object Collections.ArrayList
        $placed = $false
        foreach ($piece in $pieces) {
            if ($piece.Length -eq 0) { continue }
            if (-not $mine.IsMatch($piece)) { [void]$kept.Add($piece); continue }
            if ($placed) { continue }
            $end = ''
            if ($piece -match '(\r?\n)\z') { $end = $matches[1] }
            [void]$kept.Add($line + $end); $placed = $true
        }
        if (-not $placed) {
            $last = $kept.Count - 1
            if ($last -ge 0 -and -not ([string]$kept[$last]).EndsWith("`n")) { $kept[$last] = [string]$kept[$last] + "`r`n" }
            [void]$kept.Add($line + "`r`n")
        }
        $folder = Split-Path -Parent $path
        if ($folder -and -not (Test-Path -LiteralPath $folder)) { New-Item -ItemType Directory -Path $folder -Force -ErrorAction Stop | Out-Null }
        [IO.File]::WriteAllBytes($tmp, $bytewise.GetBytes($mark + ($kept -join '')))
        if ($exists) {
            # with a backup's name, which every .NET takes (no name for it is another matter in Windows PowerShell)
            $old = $path + '.old'
            [IO.File]::Replace($tmp, $path, $old)
            Remove-Item -LiteralPath $old -Force -ErrorAction SilentlyContinue
        } else { [IO.File]::Move($tmp, $path) }
        return $true
    } catch {
        Remove-Item -LiteralPath $tmp -Force -ErrorAction SilentlyContinue
        return $false
    }
}
# One setting, to both files: this person's, and the machine's, which every account that chose nothing speaks with.
# A file that could not be written does not stop the other: which one failed is kept for the status line.
$script:userUnsaved = $false
$script:machineUnsaved = $false
function Save-Setting([string]$name, [int]$value) {
    $script:userUnsaved = -not (Set-SettingsFileValue $userSettingsFile $name $value)
    $script:machineUnsaved = -not (Set-SettingsFileValue $machineSettingsFile $name $value)
}

# The voices this installation offers, as the engine's loading code listed them (voices.txt, made by build.ps1):
# "id<TAB>English name<TAB>language<TAB>Hungarian name<TAB>rate<TAB>takes furcsa<TAB>takes bright<TAB>takes
# intonation", UTF-8.  The names and what a voice takes are the voice table's: this script keeps no copy of either.
function Get-Voices {
    $voices = @()
    try {
        $out = [System.IO.File]::ReadAllText((Join-Path $stage 'voices.txt'), [System.Text.Encoding]::UTF8)
        foreach ($line in ($out -split "`r?`n")) {
            if ($line -match "`t") { $voices += ,($line.Split("`t")) }
        }
    } catch {}
    ,$voices
}
function Voice-Name($v) {
    if ($lang -eq 'hu' -and $v.Count -gt 3 -and $v[3]) { return $v[3] }
    $v[1]
}
# 1 when the voice takes any of furcsa, the sound, intonation
function Voice-Takes($v) {
    for ($i = 5; $i -le 7; $i++) { if ($v.Count -gt $i -and $v[$i] -eq '1') { return $true } }
    $false
}
function Test-Registered([string]$id) {
    $key = $tokenPrefix + ($id -replace '[^A-Za-z0-9]', '_')
    foreach ($root in $tokenRoots) {
        if (Test-Path (Join-Path $root $key)) { return $true }
    }
    $false
}

# A cancelled elevation prompt is not a yes: -1, and the caller says nothing.
function Invoke-Elevated([string]$switches) {
    $arguments = '-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File "{0}" {1}' -f $registerScript, $switches
    $process = $null
    try {
        $process = Start-Process powershell.exe -Verb RunAs -Wait -PassThru -ArgumentList $arguments -ErrorAction Stop
    } catch { return -1 }
    if (-not $process) { return -1 }
    $process.ExitCode
}

# ---- the dialog -----------------------------------------------------------------------------------------------------
$form = New-Object Windows.Forms.Form
$form.Text = $T.title; $form.Size = New-Object Drawing.Size(640, 644)
$form.StartPosition = 'CenterScreen'
$label = New-Object Windows.Forms.Label
$label.Text = $T.voices; $label.AutoSize = $true; $label.Location = New-Object Drawing.Point(12, 14)
$list = New-Object Windows.Forms.ListBox
$list.Name = 'voiceList'; $list.AccessibleName = $T.voices_name
$list.AccessibleDescription = $T.voices_desc
$list.Location = New-Object Drawing.Point(12, 38); $list.Size = New-Object Drawing.Size(600, 60)
$status = New-Object Windows.Forms.Label
$status.Name = 'status'; $status.AccessibleName = $T.status_name
$status.Location = New-Object Drawing.Point(12, 106); $status.Size = New-Object Drawing.Size(600, 84)
# The status line: how the voices are registered, and after a change that could not be written to one of the two
# files, which one and what that means.
$script:voiceStatus = ''
function Show-Status {
    $lines = @($script:voiceStatus)
    if ($script:userUnsaved) { $lines += ($T.status_user -f $userSettingsFile) }
    if ($script:machineUnsaved) { $lines += ($T.status_machine -f $machineSettingsFile) }
    $status.Text = $lines -join "`r`n"
}
# A file that could not be written is also said in a message box, once for each of the two files while the dialog
# is open: a screen reader is not told when the status line changes, and it reads a message box.  With -Check or -Do
# nothing is shown: what would have been said is kept, and printed.
$script:saidUser = $false
$script:saidMachine = $false
$script:said = @()
function Show-Unsaved {
    $texts = @()
    if ($script:userUnsaved -and -not $script:saidUser) { $script:saidUser = $true; $texts += ($T.status_user -f $userSettingsFile) }
    if ($script:machineUnsaved -and -not $script:saidMachine) { $script:saidMachine = $true; $texts += ($T.status_machine -f $machineSettingsFile) }
    if (-not $texts.Count) { return }
    if ($Check -or $Do) { $script:said += $texts; return }
    [Windows.Forms.MessageBox]::Show($form, ($texts -join "`r`n`r`n"), $T.msg_title, 'OK', 'Warning') | Out-Null
}

function Refresh-Voices {
    $list.Items.Clear()
    $voices = Get-Voices
    $registered = 0
    foreach ($v in $voices) {
        $state = $T.not_registered
        if (Test-Registered $v[0]) { $state = $T.registered; $registered++ }
        [void]$list.Items.Add(($T.voice_line -f (Voice-Name $v), $state))
    }
    if ($list.Items.Count) { $list.SelectedIndex = 0 }
    if (-not $voices.Count) { $script:voiceStatus = $T.status_none }
    elseif ($registered -eq $voices.Count) { $script:voiceStatus = $T.status_all -f $voices.Count }
    elseif ($registered -eq 0) { $script:voiceStatus = $T.status_zero }
    else { $script:voiceStatus = $T.status_some -f $registered, $voices.Count }
    Show-Status
}

# The buttons in a row that lays itself out: a text is as long as its language makes it.
$buttons = New-Object Windows.Forms.FlowLayoutPanel
$buttons.Location = New-Object Drawing.Point(8, 194); $buttons.Size = New-Object Drawing.Size(608, 36)
$buttons.WrapContents = $false
$register = New-Object Windows.Forms.Button; $register.Name = 'register'; $register.Text = $T.register; $register.AutoSize = $true
$unregister = New-Object Windows.Forms.Button; $unregister.Name = 'unregister'; $unregister.Text = $T.unregister; $unregister.AutoSize = $true
$close = New-Object Windows.Forms.Button; $close.Name = 'close'; $close.Text = $T.close; $close.AutoSize = $true
$buttons.Controls.AddRange(@($register, $unregister, $close))

# Furcsa, the sound and intonation, under the name of the voice they belong to: the one the table says takes them.
# Any other voice of the installation is named in the notes as having none of them.
$voices = Get-Voices
$own = $null
$others = @()
foreach ($v in $voices) {
    if (Voice-Takes $v) { if (-not $own) { $own = $v } } else { $others += ,$v }
}
$group = New-Object Windows.Forms.GroupBox
$group.Name = 'voiceGroup'
$group.Text = $(if ($own) { Voice-Name $own } else { $T.group_none })
$group.Location = New-Object Drawing.Point(12, 236); $group.Size = New-Object Drawing.Size(600, 290)
$furcsa = New-Object Windows.Forms.CheckBox
$furcsa.Name = 'furcsa'; $furcsa.Text = $T.furcsa
$furcsa.AccessibleName = $T.furcsa_name
$furcsa.AccessibleDescription = $T.furcsa_desc
$furcsa.Location = New-Object Drawing.Point(12, 24); $furcsa.AutoSize = $true
$soundLabel = New-Object Windows.Forms.Label
$soundLabel.Text = $T.sound; $soundLabel.AutoSize = $true
$soundLabel.Location = New-Object Drawing.Point(12, 60)
$sound = New-Object Windows.Forms.ComboBox
$sound.Name = 'sound'; $sound.DropDownStyle = 'DropDownList'; $sound.AccessibleName = $T.sound_name
$sound.AccessibleDescription = $T.sound_desc
$sound.Location = New-Object Drawing.Point(150, 57); $sound.Size = New-Object Drawing.Size(400, 24)
foreach ($item in @($T.sound_0, $T.sound_1, $T.sound_2)) { [void]$sound.Items.Add($item) }
$intonation = New-Object Windows.Forms.CheckBox
$intonation.Name = 'intonation'; $intonation.Text = $T.intonation
$intonation.AccessibleName = $T.intonation_name
$intonation.AccessibleDescription = $T.intonation_desc
$intonation.Location = New-Object Drawing.Point(12, 94); $intonation.AutoSize = $true
# What a label would say, in a box the Tab key reaches and the arrow keys read: when a change is heard, which voice
# has none of these settings, and where the settings are kept.
$notes = New-Object Windows.Forms.TextBox
$notes.Name = 'notes'; $notes.AccessibleName = $T.notes_name
$notes.Multiline = $true; $notes.ReadOnly = $true; $notes.ScrollBars = 'Vertical'
$notes.Location = New-Object Drawing.Point(12, 128); $notes.Size = New-Object Drawing.Size(576, 150)
$noteLines = @()
if ($own) { $noteLines += $T.note_when } else { $noteLines += $T.note_no_voice }
foreach ($v in $others) { $noteLines += ($T.note_other -f (Voice-Name $v)) }
$noteLines += ($T.note_where -f $userSettingsFile, $machineSettingsFile)
$notes.Text = $noteLines -join "`r`n"
$diagnostics = New-Object Windows.Forms.CheckBox
$diagnostics.Name = 'diagnostics'; $diagnostics.Text = $T.diagnostics
$diagnostics.AccessibleName = $T.diagnostics_name
$diagnostics.AccessibleDescription = $T.diagnostics_desc
$diagnostics.Location = New-Object Drawing.Point(12, 538); $diagnostics.AutoSize = $true

# What a voice takes is shown; with no voice that takes a setting it is shown unchecked and switched off, and what
# was set is kept (nothing is saved here: a control saves only when it is changed).
$takesFurcsa = $own -and $own.Count -gt 5 -and $own[5] -eq '1'
$takesSound = $own -and $own.Count -gt 6 -and $own[6] -eq '1'
$takesIntonation = $own -and $own.Count -gt 7 -and $own[7] -eq '1'
if ($takesFurcsa) { $furcsa.Checked = [bool](Load-Setting 'Furcsa' 1 0) } else { $furcsa.Enabled = $false }
if ($takesSound) { $sound.SelectedIndex = Load-Setting 'Sound' 2 0 } else { $sound.Enabled = $false; $soundLabel.Enabled = $false }
if ($takesIntonation) { $intonation.Checked = [bool](Load-Setting 'Intonation' 1 1) } else { $intonation.Enabled = $false }
$diagnostics.Checked = [bool](Load-Setting 'Diagnostics' 1 0)
$furcsa.Add_CheckedChanged({ Save-Setting 'Furcsa' ([int]$furcsa.Checked); Show-Status; Show-Unsaved })
$sound.Add_SelectedIndexChanged({ if ($sound.SelectedIndex -ge 0) { Save-Setting 'Sound' $sound.SelectedIndex; Show-Status; Show-Unsaved } })
$intonation.Add_CheckedChanged({ Save-Setting 'Intonation' ([int]$intonation.Checked); Show-Status; Show-Unsaved })
$diagnostics.Add_CheckedChanged({ Save-Setting 'Diagnostics' ([int]$diagnostics.Checked); Show-Status; Show-Unsaved })

$register.Add_Click({
    $code = Invoke-Elevated ('-Register' + $registerMore)
    if ($code -gt 0) { [Windows.Forms.MessageBox]::Show($form, $T.msg_register_failed, $T.msg_title, 'OK', 'Error') | Out-Null }
    elseif ($code -eq 0) { [Windows.Forms.MessageBox]::Show($form, $T.msg_registered, $T.msg_title) | Out-Null }
    Refresh-Voices
})
$unregister.Add_Click({
    $code = Invoke-Elevated ('-Unregister' + $registerMore)
    if ($code -gt 0) { [Windows.Forms.MessageBox]::Show($form, $T.msg_unregister_failed, $T.msg_title, 'OK', 'Error') | Out-Null }
    elseif ($code -eq 0) { [Windows.Forms.MessageBox]::Show($form, $T.msg_unregistered, $T.msg_title) | Out-Null }
    Refresh-Voices
})
$close.Add_Click({ $form.Close() })
$form.CancelButton = $close
# The Tab key's order is the order here: the list, the three buttons, the voice's settings from top to bottom, the
# notes, the log.  A label stands right before the control it names, so its access key lands there.
$group.Controls.AddRange(@($furcsa, $soundLabel, $sound, $intonation, $notes))
$form.Controls.AddRange(@($label, $list, $status, $buttons, $group, $diagnostics))
$order = 0
foreach ($c in @($label, $list, $status, $buttons, $group, $diagnostics)) { $c.TabIndex = $order; $order++ }
$order = 0
foreach ($c in @($register, $unregister, $close)) { $c.TabIndex = $order; $order++ }
$order = 0
foreach ($c in @($furcsa, $soundLabel, $sound, $intonation, $notes)) { $c.TabIndex = $order; $order++ }
Refresh-Voices

if ($Check -or $Do) {
    # Nothing is shown from here on: no dialog, no message box, no elevation prompt.
    try { [Console]::OutputEncoding = New-Object System.Text.UTF8Encoding($false) } catch {}
    foreach ($step in @($Do.Split(';') | Where-Object { $_ })) {
        $pair = $step.Split('=')
        if ($pair.Count -ne 2) { Write-Output ('refused: ' + $step); exit 2 }
        switch ($pair[0]) {
            'furcsa' { $furcsa.Checked = ($pair[1] -eq '1') }
            'sound' { $sound.SelectedIndex = [int]$pair[1] }
            'intonation' { $intonation.Checked = ($pair[1] -eq '1') }
            'diagnostics' { $diagnostics.Checked = ($pair[1] -eq '1') }
            default { Write-Output ('refused: ' + $step); exit 2 }
        }
    }
    Write-Output ('language: ' + $lang)
    # how many of the window and its controls exist as windows: none, as nothing was shown
    $made = @(@($form, $label, $list, $status, $buttons, $register, $unregister, $close, $group, $furcsa, $soundLabel,
                $sound, $intonation, $notes, $diagnostics) | Where-Object { $_.IsHandleCreated }).Count
    Write-Output ('windows: {0}; visible: {1}' -f $made, $form.Visible)
    Write-Output ('title: ' + $form.Text)
    foreach ($item in $list.Items) { Write-Output ('voice: ' + $item) }
    Write-Output ('status: ' + ($status.Text -replace "`r`n", ' / '))
    foreach ($text in $script:said) { Write-Output ('said: ' + $text) }
    Write-Output ('files: {0} | {1}' -f $userSettingsFile, $machineSettingsFile)
    Write-Output ('group: ' + $group.Text)
    Write-Output ('furcsa: {0}; enabled: {1}' -f $furcsa.Checked, $furcsa.Enabled)
    Write-Output ('sound: {0}; {1}; enabled: {2}' -f $sound.SelectedIndex, $sound.SelectedItem, $sound.Enabled)
    Write-Output ('intonation: {0}; enabled: {1}' -f $intonation.Checked, $intonation.Enabled)
    Write-Output ('diagnostics: {0}' -f $diagnostics.Checked)
    foreach ($line in ($notes.Text -split "`r`n")) { Write-Output ('note: ' + $line) }
    # the Tab key's order as Windows Forms works it out, each stop with the name a screen reader is given
    $c = $form.GetNextControl($null, $true)
    while ($c) {
        if ($c.TabStop -and -not ($c -is [Windows.Forms.Label]) -and -not ($c -is [Windows.Forms.GroupBox]) -and
            -not ($c -is [Windows.Forms.Panel])) {
            $name = $c.AccessibleName
            if (-not $name) { $name = ($c.Text -replace '&', '') }
            Write-Output ('tab: {0} | {1} | {2}' -f $c.Name, $c.GetType().Name, $name)
        }
        $c = $form.GetNextControl($c, $true)
    }
    exit 0
}
$form.Add_Shown({ $list.Focus() })
[void]$form.ShowDialog()
