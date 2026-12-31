# Install vg on Windows, in PowerShell:
#   irm https://raw.githubusercontent.com/WickedSoftworks/veingrep/main/install.ps1 | iex
# Optional settings, as environment variables:
#   VG_VERSION      version to install, such as 0.1.0 (default: the newest full
#                   release, or the newest prerelease if there is none)
#   VG_INSTALL_DIR  folder to put vg.exe in (default: %LOCALAPPDATA%\Programs\vg)
#   VG_BASE_URL     where to download from; only for testing this script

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
        $api = "https://api.github.com/repos/$repo/releases"
        # "latest" is the newest full release, and an error if there is none.
        try { $tag = (Invoke-RestMethod -UseBasicParsing "$api/latest").tag_name }
        catch { $tag = @(Invoke-RestMethod -UseBasicParsing "${api}?per_page=1")[0].tag_name }
        $version = "$tag" -replace '^v', ''
    }
    if ($version -notmatch '^[0-9A-Za-z.-]+$') { throw 'Cannot tell which version to install; set VG_VERSION.' }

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
        Copy-Item -Force "$work\$name\vg.exe" "$dir\vg.exe"
        Write-Host "Installed $(& "$dir\vg.exe" --version) to $dir\vg.exe"
    } finally {
        Remove-Item -Recurse -Force $work
    }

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
}

Install-Vg
