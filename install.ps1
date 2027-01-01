# Install vg on Windows, in PowerShell:
#   irm https://raw.githubusercontent.com/WickedSoftworks/veingrep/main/install.ps1 | iex
# Optional settings, as environment variables:
#   VG_VERSION      version to install, such as 0.1.0 (default: the newest one)
#   VG_CHANNEL      where to look for the newest one: stable for full releases
#                   (default), rc for release candidates too, dev for all builds
#   VG_INSTALL_DIR  folder to put vg.exe in (default: %LOCALAPPDATA%\Programs\vg)
#   VG_ALIAS_GREP   yes or no: whether `grep` should run vg in this PowerShell
#                   (default: ask, or no if there is nobody to ask)
#   VG_ALIAS_VG     fancy, icons or no: which of vg's options for nicer output it
#                   should use from now on (default: the same)
#   VG_BASE_URL     where to download from; only for testing this script
# `vg --update` runs this too, with its own version in VG_UPDATE.

# Offers --fancy or --icons for the vg in $Dir. They go in a settings file next
# to it: an alias cannot have options, and a function changes some arguments.
function Add-VgLook($Dir) {
    $ErrorActionPreference = 'Continue'
    $look = "$env:VG_ALIAS_VG"
    $file = Join-Path (Convert-Path -LiteralPath $Dir) 'vg.conf'
    $now = if ($env:VG_CONFIG_PATH) { $env:VG_CONFIG_PATH } else { [Environment]::GetEnvironmentVariable('VG_CONFIG_PATH', 'User') }
    # If an earlier vg.conf was deleted, vg would complain about it in every search.
    if ($now -eq $file -and -not (Test-Path -LiteralPath $file)) {
        [Environment]::SetEnvironmentVariable('VG_CONFIG_PATH', [NullString]::Value, 'User')
        $env:VG_CONFIG_PATH = $now = ''
    }
    if ($look -eq 'no') { return }
    # Older versions do not have them, or do not leave them out for other programs.
    if ("$('x' | & "$Dir\vg.exe" --no-config --icons x 2>$null)" -ne '1:x') { return }
    if ($look -notin 'fancy', 'icons') {
        if ($now -or [Console]::IsInputRedirected) { return }
        Write-Host "`nvg can print nicer output. With 'fancy', names are colored by file type and"
        Write-Host "matches are counted. 'icons' also puts an icon before each name. That needs a"
        Write-Host "Nerd Font: if this is not a small page, choose another: $([char]0xF15B)"
        # Fails if nobody can answer, as with -NonInteractive.
        try { $answer = Read-Host 'Should vg use fancy, icons or neither? [f/i/N]' -ErrorAction Stop } catch { return }
        $look = switch -Regex ($answer) { '^\s*f' { 'fancy' } '^\s*i' { 'icons' } }
        if (-not $look) { return }
    }
    if ($now -and $now -ne $file) {
        Write-Host "vg reads its settings from $now. To use --$look, add it there on a line of its own."
        return
    }
    $lines = @(Get-Content -LiteralPath $file -ErrorAction Ignore | Where-Object { $_.Trim() -notin '--fancy', '--icons' }) + "--$look"
    # Not with Set-Content, which can add a mark that vg would read as text.
    try { [IO.File]::WriteAllLines($file, [string[]]$lines) } catch { Write-Host "Cannot write to $file."; return }
    [Environment]::SetEnvironmentVariable('VG_CONFIG_PATH', $file, 'User')
    $env:VG_CONFIG_PATH = $file
    Write-Host "vg now uses --$look in every terminal. To undo that, delete that line from $file"
}

# Offers `grep` as another name for vg, in this PowerShell's profile.
function Add-VgAlias($File = $PROFILE.CurrentUserAllHosts) {
    # The alias turns itself off if vg is deleted.
    $line = "if (Get-Command vg.exe -ErrorAction Ignore) { Set-Alias grep vg.exe } # from vg's install.ps1"
    $answer = "$env:VG_ALIAS_GREP"
    $text = Get-Content -LiteralPath $File -Raw -ErrorAction SilentlyContinue
    if ($answer -eq 'no' -or "$text".Contains($line)) { return }
    if ($answer -ne 'yes') {
        if ([Console]::IsInputRedirected) { return }
        Write-Host "`nvg can also run when you type 'grep'. It takes ripgrep's options, not grep's:"
        Write-Host 'it searches folders without -r, and -r means replace. Scripts that you run from'
        Write-Host "PowerShell see this too, so type 'grep.exe' for another grep."
        # Fails if nobody can answer, as with -NonInteractive.
        try { $answer = Read-Host "Run vg when you type 'grep'? [y/N]" } catch { return }
        if ($answer -notmatch '^\s*y') { return }
    }
    # Where scripts are not allowed, a profile only shows an error in each new window.
    $policy = Get-ExecutionPolicy -List | Where-Object { $_.Scope -ne 'Process' -and $_.ExecutionPolicy -ne 'Undefined' } | Select-Object -First 1
    if ("$($policy.ExecutionPolicy)" -notin 'RemoteSigned', 'Unrestricted', 'Bypass') {
        Write-Host "'grep' was not set up, because this PowerShell is not allowed to read a profile. To allow"
        Write-Host 'that, and scripts made on this computer, run this line and then the installer again:'
        Write-Host '  Set-ExecutionPolicy RemoteSigned -Scope CurrentUser'
        return
    }
    try {
        New-Item -ItemType Directory -Force -Path (Split-Path $File) | Out-Null
        $start = if ($text -and -not $text.EndsWith("`n")) { "`r`n" } else { '' }
        Add-Content -LiteralPath $File "$start$line"
        Set-Alias grep vg.exe -Scope Global
        Write-Host "'grep' runs vg in PowerShell $($PSVersionTable.PSVersion.Major). To undo that, delete the last line of $File"
    } catch { Write-Host "Cannot write to $File. The line to add is:`n  $line" }
}

# In a function, so its settings do not leak into the PowerShell window.
function Install-Vg {
    $ErrorActionPreference = 'Stop'
    $ProgressPreference = 'SilentlyContinue'
    # Windows PowerShell 5.1 may not offer TLS 1.2 by itself.
    [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12
    $repo = 'WickedSoftworks/veingrep'
    if (-not [Environment]::Is64BitOperatingSystem) { throw 'There is no build of vg for 32-bit Windows.' }
    # The process's own variable says AMD64 in an x86-64 PowerShell on ARM.
    $machine = Get-ItemProperty 'HKLM:\SYSTEM\CurrentControlSet\Control\Session Manager\Environment'
    if ($machine.PROCESSOR_ARCHITECTURE -eq 'ARM64') {
        $platform = 'windows-arm64'
        $needs = 'the Microsoft Visual C++ Redistributable (https://aka.ms/vs/17/release/vc_redist.arm64.exe)'
    } else {
        $platform = 'windows-x86_64'
        $needs = 'a processor with AVX2 and the Microsoft Visual C++ Redistributable (https://aka.ms/vs/17/release/vc_redist.x64.exe)'
    }

    $version = "$env:VG_VERSION" -replace '^v', ''
    if (-not $version) {
        $api = if ($env:VG_BASE_URL) { "$env:VG_BASE_URL/releases" } else { "https://api.github.com/repos/$repo/releases" }
        $channel = if ($env:VG_CHANNEL) { $env:VG_CHANNEL } else { 'stable' }
        if ($channel -notin 'stable', 'rc', 'dev') { throw "VG_CHANNEL should be stable, rc or dev, not $channel." }
        # "latest" is the newest full release.
        if ($channel -eq 'stable') { $tag = (Invoke-RestMethod -UseBasicParsing "$api/latest").tag_name }
        else {
            # GitHub does not list them by date: dev.8 comes before dev.20.
            $tag = ((Invoke-RestMethod -UseBasicParsing "${api}?per_page=100") | Where-Object { $channel -eq 'dev' -or $_.tag_name -notlike '*-dev*' } |
                Sort-Object published_at | Select-Object -Last 1).tag_name
        }
        $version = "$tag" -replace '^v', ''
        # Without a channel, do not go back from a build that is newer than the newest release.
        if ($env:VG_UPDATE -and -not $env:VG_CHANNEL -and [version]($env:VG_UPDATE -replace '-.*') -gt [version]($version -replace '-.*')) {
            Write-Host "vg $env:VG_UPDATE is newer than the newest release, $version"
            Write-Host "For newer builds, use 'vg --update dev'. To go back, use 'vg --update stable'."
            return
        }
    }
    if ($version -notmatch '^[0-9A-Za-z.-]+$') { throw 'Cannot tell which version to install; set VG_VERSION.' }

    if ($version -eq $env:VG_UPDATE) { Write-Host "vg $version is the newest version"; return }

    $name = "vg-$version-$platform"
    $url = if ($env:VG_BASE_URL) { $env:VG_BASE_URL } else { "https://github.com/$repo/releases/download/v$version" }
    $work = Join-Path ([IO.Path]::GetTempPath()) "vg-$([guid]::NewGuid())"
    New-Item -ItemType Directory -Path $work | Out-Null
    try {
        Write-Host "Downloading vg $version for $platform"
        Invoke-WebRequest -UseBasicParsing "$url/$name.zip" -OutFile "$work\$name.zip"
        Invoke-WebRequest -UseBasicParsing "$url/SHA256SUMS.txt" -OutFile "$work\sums"
        $want = ''
        foreach ($line in Get-Content "$work\sums") {
            $hash, $file = $line -split '\s+', 2
            if ($file -eq "$name.zip") { $want = $hash }
        }
        if (-not $want -or (Get-FileHash -Algorithm SHA256 "$work\$name.zip").Hash -ne $want) {
            throw 'The download does not match its checksum; nothing was installed.'
        }
        Expand-Archive "$work\$name.zip" $work
        $global:LASTEXITCODE = 1
        & "$work\$name\vg.exe" --version | Out-Null
        if ($LASTEXITCODE -ne 0) {
            throw "vg does not run on this system; nothing was installed. It needs $needs."
        }
        $dir = if ($env:VG_INSTALL_DIR) { $env:VG_INSTALL_DIR } else { "$env:LOCALAPPDATA\Programs\vg" }
        New-Item -ItemType Directory -Force -Path $dir | Out-Null
        # Windows does not let a running program be overwritten, only renamed. After
        # `vg --update`, the old one stays until the next time.
        $old = "$dir\vg.old.exe"
        if (Test-Path -LiteralPath "$dir\vg.exe") { Move-Item -Force -LiteralPath "$dir\vg.exe" $old }
        try { Copy-Item -LiteralPath "$work\$name\vg.exe" "$dir\vg.exe" }
        catch {
            if (Test-Path -LiteralPath $old) { Move-Item -Force -LiteralPath $old "$dir\vg.exe" }
            throw
        }
        Remove-Item -Force -LiteralPath $old -ErrorAction Ignore
        Write-Host "Installed $(& "$dir\vg.exe" --version) to $dir\vg.exe"
    } finally {
        Remove-Item -Recurse -Force $work
    }
    if ($env:VG_UPDATE) { return }

    # Read the user's PATH unexpanded, so entries like %USERPROFILE% survive.
    $path = (Get-Item 'HKCU:\Environment').GetValue('Path', '', 'DoNotExpandEnvironmentNames')
    if (($path -split ';') -notcontains $dir) {
        $new = if ($path) { "$dir;$path" } else { $dir }
        Set-ItemProperty 'HKCU:\Environment' Path $new -Type ExpandString
        # Setting any variable this way tells running programs to look again.
        [Environment]::SetEnvironmentVariable('VG_INSTALLER', '1', 'User')
        [Environment]::SetEnvironmentVariable('VG_INSTALLER', [NullString]::Value, 'User')
        Write-Host 'Added that folder to your PATH. New terminal windows will find vg.'
    }
    if (($env:PATH -split ';') -notcontains $dir) { $env:PATH = "$dir;$env:PATH" }
    Add-VgLook $dir
    Add-VgAlias
}

Install-Vg
