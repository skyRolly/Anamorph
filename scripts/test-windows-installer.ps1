[CmdletBinding()]
param(
    [switch]$SelfTest,
    [string]$Installer,
    [string]$StagingDir,
    [string]$Report = 'build/windows-installer-behavior.json'
)
$ErrorActionPreference = 'Stop'
$ApprovedHash = '17C2F958E07DE4D0E1BCFD8D6E67F1E254368B7EA11764E12ECA8DA2742FBDF1'
$AppId = '{D1E3D8F8-C9CE-415C-AC73-A6AA842987BD}_is1'

function Assert-InstalledSnapshot($Snapshot, [string[]]$Components) {
    if (-not $Snapshot.Registered) { throw 'missing uninstall registration' }
    if (-not $Snapshot.IconExists -or $Snapshot.IconHash -ne $ApprovedHash) { throw 'missing or altered unconditional installed icon' }
    if (-not $Snapshot.DisplayIconCorrect) { throw 'uninstall DisplayIcon does not resolve to installed ICO' }
    if (-not $Snapshot.UninstallerExists) { throw 'registered uninstaller missing' }
    $app = $Components -contains 'standalone'
    $vst = $Components -contains 'vst3'
    if ($Snapshot.AppExists -ne $app -or $Snapshot.AppShortcut -ne $app) { throw 'Standalone payload/shortcut does not match component selection' }
    if ($Snapshot.VstExists -ne $vst) { throw 'VST3 payload does not match component selection' }
    if (-not $Snapshot.UninstallShortcut) { throw 'uninstall shortcut missing or incorrect' }
    if (-not $Snapshot.NativeCopiesMatch) { throw 'installed native payload/resource bytes differ from staging' }
    if ($vst -and -not $Snapshot.VstSystemAttribute) { throw 'VST3 System attribute missing' }
}

function Registered-UninstallerPath([string]$Command, [string]$AppDirectory) {
    # Inno AddQuotes quotes only paths containing spaces.
    if ($Command -match '^"([^"\r\n]+\.exe)"(?:\s.*)?$') { $path = $Matches[1] }
    elseif ($Command -match '^([^"\r\n]+?\.exe)(?:\s.*)?$') { $path = $Matches[1] }
    else { throw 'unexpected uninstall command syntax' }
    if ([IO.Path]::GetDirectoryName($path) -ne $AppDirectory -or [IO.Path]::GetFileName($path) -notmatch '^unins[0-9]+\.exe$') {
        throw 'uninstaller is outside the isolated app directory or has an unexpected name'
    }
    return $path
}

function Installer-GroupName([string]$ScriptText) {
    # Inno 6.7.1 Setup.WizardForm ignores /GROUP when this page is disabled.
    if ($ScriptText -notmatch '(?im)^DisableProgramGroupPage=yes\r?$' -or
        $ScriptText -notmatch '(?im)^DefaultGroupName=(Anamorph)\r?$') {
        throw 'installer menu configuration changed; review native shortcut test selection'
    }
    return $Matches[1]
}

function Test-SnapshotLiveness {
    $fixtureApp = Join-Path ([IO.Path]::GetTempPath()) 'Anamorph-parser-fixture'
    $fixtureExe = Join-Path $fixtureApp 'unins000.exe'
    foreach ($command in @($fixtureExe, ('"' + $fixtureExe + '"'), ('"' + $fixtureExe + '" /SILENT'))) {
        if ((Registered-UninstallerPath $command $fixtureApp) -ne $fixtureExe) { throw 'registered uninstaller parser rejected valid path' }
    }
    foreach ($command in @('malformed', (Join-Path ([IO.Path]::GetTempPath()) 'unins000.exe'), (Join-Path $fixtureApp 'unrelated.exe'))) {
        $rejected = $false
        try { Registered-UninstallerPath $command $fixtureApp | Out-Null } catch { $rejected = $true }
        if (-not $rejected) { throw 'registered uninstaller parser accepted unsafe path' }
    }
    $menuFixture = "[Setup]`nDefaultGroupName=Anamorph`nDisableProgramGroupPage=yes`n"
    if ((Installer-GroupName $menuFixture) -ne 'Anamorph') { throw 'menu selector rejected the disabled-page default' }
    foreach ($badMenu in @($menuFixture.Replace('DefaultGroupName=Anamorph', 'DefaultGroupName=OtherProduct'),
                           $menuFixture.Replace('DisableProgramGroupPage=yes', 'DisableProgramGroupPage=no'))) {
        $rejected = $false
        try { Installer-GroupName $badMenu | Out-Null } catch { $rejected = $true }
        if (-not $rejected) { throw 'menu selector accepted changed installer configuration' }
    }
    $count = 0
    foreach ($components in @(@('vst3'), @('standalone'), @('vst3', 'standalone'))) {
        $valid = @{
            Registered = $true; IconExists = $true; IconHash = $ApprovedHash
            DisplayIconCorrect = $true; UninstallerExists = $true
            AppExists = ($components -contains 'standalone'); AppShortcut = ($components -contains 'standalone')
            VstExists = ($components -contains 'vst3'); UninstallShortcut = $true
            NativeCopiesMatch = $true; VstSystemAttribute = $true
        }
        Assert-InstalledSnapshot $valid $components
        $fields = @('Registered', 'IconExists', 'IconHash', 'DisplayIconCorrect', 'UninstallerExists', 'AppExists', 'AppShortcut', 'VstExists', 'UninstallShortcut', 'NativeCopiesMatch')
        if ($components -contains 'vst3') { $fields += 'VstSystemAttribute' }
        foreach ($field in $fields) {
            $bad = $valid.Clone()
            if ($field -eq 'IconHash') { $bad[$field] = 'altered' } else { $bad[$field] = -not $bad[$field] }
            $rejected = $false
            try { Assert-InstalledSnapshot $bad $components } catch { $rejected = $true }
            if (-not $rejected) { throw "installer snapshot gate accepted mutant $field ($components)" }
            $count++
        }
    }
    Write-Host "Windows installer snapshot self-test: 3 valid component choices, $count seeded failures rejected; menu source fixtures passed"
}

function Get-InstalledPayload([string]$Stage, [string]$AppExe, [string]$VstDir, [string[]]$Components) {
    $paths = [ordered]@{}
    if ($Components -contains 'standalone') { $paths['Anamorph.exe'] = $AppExe }
    if ($Components -contains 'vst3') {
        foreach ($member in @('Plugin.ico', 'desktop.ini', 'Contents/x86_64-win/Anamorph.vst3',
                              'Contents/Resources/moduleinfo.json')) {
            $paths["Anamorph.vst3/$member"] = Join-Path $VstDir $member
        }
    }
    $valid = $paths.Count -gt 0
    $files = [ordered]@{}
    foreach ($key in $paths.Keys) {
        $source = Join-Path $Stage $key
        $dest = $paths[$key]
        $expected = if (Test-Path -LiteralPath $source -PathType Leaf) { (Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash }
        $actual = if (Test-Path -LiteralPath $dest -PathType Leaf) { (Get-FileHash -LiteralPath $dest -Algorithm SHA256).Hash }
        $files[$key] = @{ staged_sha256 = $expected; installed_sha256 = $actual }
        if (-not $expected -or $expected -ne $actual) { $valid = $false }
    }
    return @{ Valid = $valid; Files = $files }
}

function Test-InstalledPayload {
    $root = Join-Path ([IO.Path]::GetTempPath()) ('Anamorph-payload-' + [Guid]::NewGuid().ToString('N'))
    New-Item -ItemType Directory -Path $root | Out-Null
    try {
        $stage = Join-Path $root 'stage'
        $app = Join-Path $root 'app'
        $vst = Join-Path $app 'Anamorph.vst3'
        $exe = Join-Path $app 'Anamorph.exe'
        $info = 'Anamorph.vst3/Contents/Resources/moduleinfo.json'
        foreach ($member in @('Anamorph.exe', 'Anamorph.vst3/Plugin.ico', 'Anamorph.vst3/desktop.ini',
                              'Anamorph.vst3/Contents/x86_64-win/Anamorph.vst3', $info)) {
            foreach ($parent in @($stage, $app)) {
                $file = Join-Path $parent $member
                [IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($file)) | Out-Null
                [IO.File]::WriteAllText($file, $member)
            }
        }
        foreach ($mode in @('intact', 'stale', 'missing', 'missing-both')) {
            if ($mode -eq 'stale') { [IO.File]::WriteAllText((Join-Path $app $info), 'obsolete') }
            if ($mode -eq 'missing') { Remove-Item -LiteralPath (Join-Path $app $info) }
            if ($mode -eq 'missing-both') { Remove-Item -LiteralPath (Join-Path $stage $info) }
            foreach ($components in @(@('vst3'), @('standalone'), @('vst3', 'standalone'))) {
                $probe = Get-InstalledPayload $stage $exe $vst $components
                $selected = $components -contains 'vst3'
                $count = if ($selected) { 4 } else { 0 }
                if ($components -contains 'standalone') { $count++ }
                if ($probe.Valid -ne ($mode -eq 'intact' -or -not $selected) -or
                    $probe.Files.Count -ne $count -or $probe.Files.Contains($info) -ne $selected) {
                    throw "incorrect moduleinfo evidence for $mode ($components)"
                }
            }
        }
    } finally {
        Remove-Item -LiteralPath $root -Recurse -Force
    }
    Write-Host 'Windows installer metadata self-test: 4 file states across 3 component selections'
}

Test-SnapshotLiveness
if ($SelfTest) { Test-InstalledPayload; return }
# Native installation is allowed only on a disposable GitHub-hosted Windows VM.
# A developer machine/self-hosted runner must never be used as the test target.
if ($env:GITHUB_ACTIONS -ne 'true' -or $env:RUNNER_ENVIRONMENT -ne 'github-hosted' -or $env:RUNNER_OS -ne 'Windows') {
    throw 'native installer tests require a disposable GitHub-hosted Windows runner'
}
if (-not $Installer -or -not $StagingDir) { throw '-Installer and -StagingDir are required' }
$Installer = (Resolve-Path -LiteralPath $Installer).Path
$setupHash = (Get-FileHash -LiteralPath $Installer -Algorithm SHA256).Hash
$StagingDir = (Resolve-Path -LiteralPath $StagingDir).Path
$repo = Split-Path -Parent $PSScriptRoot
$groupName = Installer-GroupName (Get-Content -LiteralPath (Join-Path $repo 'packaging/windows/Anamorph.iss') -Raw)
$group = Join-Path ([Environment]::GetFolderPath('CommonPrograms')) $groupName
$reg = "HKLM:\Software\Microsoft\Windows\CurrentVersion\Uninstall\$AppId"
$reg32 = "HKLM:\Software\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall\$AppId"
$vstParent = Join-Path ${env:CommonProgramW6432} 'VST3'
$vst = Join-Path $vstParent 'Anamorph.vst3'
if ((Test-Path -LiteralPath $group) -or (Test-Path -LiteralPath $reg) -or (Test-Path -LiteralPath $reg32) -or (Test-Path -LiteralPath $vst) -or (Test-Path -LiteralPath (Join-Path $env:ProgramW6432 'Anamorph'))) {
    throw 'existing Anamorph registration/payload/menu detected; refusing to modify an existing installation'
}
& python (Join-Path $repo 'scripts/check-installer-icon.py') --self-test
if ($LASTEXITCODE -ne 0) { throw 'installer icon self-test failed' }
& python (Join-Path $repo 'scripts/check-installer-icon.py') --setup-exe $Installer
if ($LASTEXITCODE -ne 0) { throw 'Setup MAINICON validation failed' }
$runId = [Guid]::NewGuid().ToString('N')
$testRoot = Join-Path $env:RUNNER_TEMP "Anamorph-installer-$runId"
New-Item -ItemType Directory -Path $testRoot | Out-Null
$outside = Join-Path $testRoot 'outside-owned-paths.keep'
Set-Content -LiteralPath $outside -Value 'unrelated resource'
$otherVst = Join-Path $vstParent "OtherProduct-$runId.vst3"
New-Item -ItemType Directory -Path $otherVst | Out-Null
$otherFile = Join-Path $otherVst 'unmanaged.keep'
Set-Content -LiteralPath $otherFile -Value 'other product sentinel'
$results = [System.Collections.Generic.List[object]]::new()
$failure = $null

function Invoke-CheckedProcess([string]$Executable, [string[]]$Arguments) {
    $process = Start-Process -FilePath $Executable -ArgumentList $Arguments -Wait -PassThru
    if ($process.ExitCode -ne 0) { throw "process failed ($($process.ExitCode)): $Executable" }
}

function Shortcut-Target([string]$Path) {
    if (-not (Test-Path -LiteralPath $Path -PathType Leaf)) { return $null }
    $shell = New-Object -ComObject WScript.Shell
    return $shell.CreateShortcut($Path).TargetPath
}

try {
    foreach ($components in @(@('vst3'), @('standalone'), @('vst3', 'standalone'))) {
        $label = $components -join '-'
        $app = Join-Path $testRoot $label
        $icon = Join-Path $app 'resources\Anamorph.ico'
        $exe = Join-Path $app 'Anamorph.exe'
        if (Test-Path -LiteralPath $group) { throw 'test menu group already exists' }
        $arguments = @('/VERYSILENT', '/SUPPRESSMSGBOXES', '/NORESTART', '/SP-', '/TYPE=custom',
                       "/COMPONENTS=`"$($components -join ',')`"", "/DIR=`"$app`"")
        for ($lap = 1; $lap -le 2; $lap++) {
            if ($lap -eq 2) {
                # Prove ignoreversion replaces the icon and the installed VST3 manifest.
                Set-Content -LiteralPath $icon -Value 'obsolete development icon'
                if ($components -contains 'vst3') {
                    Set-Content -LiteralPath (Join-Path $vst 'Contents/Resources/moduleinfo.json') -Value 'obsolete metadata'
                }
            }
            $log = Join-Path $testRoot "$label-install-$lap.log"
            Invoke-CheckedProcess $Installer ($arguments + "/LOG=`"$log`"")
            $registration = Get-ItemProperty -LiteralPath $reg
            $uninstaller = Registered-UninstallerPath $registration.UninstallString $app
            $displayIcon = ($registration.DisplayIcon -replace ',0$', '').Trim('"')
            $payload = Get-InstalledPayload $StagingDir $exe $vst $components
            $snapshot = @{
                Registered = (Test-Path -LiteralPath $reg); IconExists = (Test-Path -LiteralPath $icon -PathType Leaf)
                IconHash = (Get-FileHash -LiteralPath $icon -Algorithm SHA256).Hash
                DisplayIconCorrect = ($displayIcon -eq $icon); UninstallerExists = (Test-Path -LiteralPath $uninstaller -PathType Leaf)
                AppExists = (Test-Path -LiteralPath $exe -PathType Leaf)
                AppShortcut = ((Shortcut-Target (Join-Path $group 'Anamorph.lnk')) -eq $exe)
                VstExists = (Test-Path -LiteralPath (Join-Path $vst 'Contents\x86_64-win\Anamorph.vst3') -PathType Leaf)
                UninstallShortcut = ((Shortcut-Target (Join-Path $group 'Uninstall Anamorph.lnk')) -eq $uninstaller)
                NativeCopiesMatch = $payload.Valid
                NativeFiles = $payload.Files
                VstSystemAttribute = ((Test-Path -LiteralPath $vst) -and (((Get-Item -LiteralPath $vst -Force).Attributes -band [IO.FileAttributes]::System) -ne 0))
            }
            $snapshot.MenuGroup = $group
            $snapshot.ExpectedUninstaller = $uninstaller
            $snapshot.AppShortcutTarget = Shortcut-Target (Join-Path $group 'Anamorph.lnk')
            $snapshot.UninstallShortcutTarget = Shortcut-Target (Join-Path $group 'Uninstall Anamorph.lnk')
            $snapshot.MenuEntries = @(Get-ChildItem -LiteralPath $group -Force -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Name)
            Write-Host ($snapshot | ConvertTo-Json -Depth 4)
            Assert-InstalledSnapshot $snapshot $components
            & python (Join-Path $repo 'scripts/check-installer-icon.py') --uninstall-exe $uninstaller
            if ($LASTEXITCODE -ne 0) { throw 'installed uninstaller MAINICON differs from approved B0' }
            $results.Add(@{ components = $components; phase = $(if ($lap -eq 1) { 'install' } else { 'reinstall-over-obsolete-icon' }); snapshot = $snapshot })
        }
        # Uninstall must remove owned resources while preserving unmanaged files.
        $unmanaged = Join-Path $app 'resources\unmanaged.keep'
        Set-Content -LiteralPath $unmanaged -Value 'unmanaged resource must survive'
        Invoke-CheckedProcess $uninstaller @('/VERYSILENT', '/SUPPRESSMSGBOXES', '/NORESTART', "/LOG=`"$(Join-Path $testRoot "$label-uninstall.log")`"")
        $deadline = [DateTime]::UtcNow.AddSeconds(30)
        while ((Test-Path -LiteralPath $uninstaller) -and [DateTime]::UtcNow -lt $deadline) { Start-Sleep -Milliseconds 100 }
        if ((Test-Path -LiteralPath $reg) -or (Test-Path -LiteralPath $reg32) -or (Test-Path -LiteralPath $icon) -or (Test-Path -LiteralPath $exe) -or (Test-Path -LiteralPath $vst) -or (Test-Path -LiteralPath $group)) { throw "owned registration/payload/menu remains after $label uninstall" }
        foreach ($sentinel in @($outside, $otherFile, $unmanaged)) {
            if (-not (Test-Path -LiteralPath $sentinel -PathType Leaf)) { throw "uninstall removed an unmanaged resource: $sentinel" }
        }
        $residual = @(Get-ChildItem -LiteralPath $app -Recurse -Force -File)
        if ($residual.Count -ne 1 -or $residual[0].FullName -ne $unmanaged) { throw 'unexpected residual product files after uninstall' }
        $results.Add(@{ components = $components; phase = 'uninstall'; remaining_owned_files = @(); unmanaged_resources_preserved = $true; expected_residual = $unmanaged })
        # Exact files/directories created by this test only; no recursive/global cleanup.
        Remove-Item -LiteralPath $unmanaged
        Remove-Item -LiteralPath (Join-Path $app 'resources')
        Remove-Item -LiteralPath $app
    }
} catch {
    $failure = $_.Exception.Message
    if ($log -and (Test-Path -LiteralPath $log -PathType Leaf)) {
        Write-Host 'Installer log (last 100 lines):'
        Get-Content -LiteralPath $log -Tail 100 | ForEach-Object { Write-Host $_ }
    }
    throw
} finally {
    $reportPath = [IO.Path]::GetFullPath($Report)
    New-Item -ItemType Directory -Path (Split-Path -Parent $reportPath) -Force | Out-Null
    @{
        installer = $Installer; installer_sha256 = $setupHash; AppId = $AppId
        source_ICO_sha256 = $ApprovedHash; menu_group = $group
        tests = @($results.ToArray()); failure = $failure; last_snapshot = $snapshot; isolated_logs = $testRoot
    } |
        ConvertTo-Json -Depth 10 | Set-Content -LiteralPath $reportPath -Encoding utf8
    if (Test-Path -LiteralPath $otherFile -PathType Leaf) { Remove-Item -LiteralPath $otherFile }
    if ((Test-Path -LiteralPath $otherVst) -and @(Get-ChildItem -LiteralPath $otherVst -Force).Count -eq 0) { Remove-Item -LiteralPath $otherVst }
}
Write-Host 'Windows installer: all 3 component choices, reinstall, icons/shortcuts/registration and safe uninstall verified'
