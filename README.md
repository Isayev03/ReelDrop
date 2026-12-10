<div align="center">

<img src="assets/logo/reeldrop.svg" width="120" alt="ReelDrop Logo">

# ReelDrop

### YOUR MEDIA. YOUR CONTROL.

A modern Windows desktop application for Instagram media downloading, conversion, playback, and management.

![Version](https://img.shields.io/badge/version-1.0.0--rc.1-8B5CF6?style=for-the-badge)
![Platform](https://img.shields.io/badge/platform-Windows_11-0078D4?style=for-the-badge&logo=windows)
![Python](https://img.shields.io/badge/Python-3.12-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Qt](https://img.shields.io/badge/PySide6-Qt-41CD52?style=for-the-badge&logo=qt&logoColor=white)
![Tests](https://img.shields.io/badge/tests-50_passed-22C55E?style=for-the-badge)
![Status](https://img.shields.io/badge/status-release_candidate-F59E0B?style=for-the-badge)

[Overview](#overview) ·
[Features](#features) ·
[Installation](#installation) ·
[Architecture](#architecture) ·
[Testing](#testing)

</div>

---

## Overview

**ReelDrop** is a modern desktop application designed to simplify Instagram media downloading and management on Windows.

Built with Python and PySide6, ReelDrop combines media extraction, audio conversion, download management, local playback, and customizable settings in a unified desktop experience.

The application operates locally without requiring a paid API, dedicated server, mandatory registration, or subscription.

## Features

### Media Downloading

- Instagram Reels and video posts
- Photo and carousel support, subject to public availability
- Automatic URL validation and normalization
- Media preview and metadata extraction
- Source-dependent video quality selection
- MP4 video downloading
- MP3 audio conversion
- Safe filename generation
- Duplicate file protection

### Audio Conversion

Convert supported video content to MP3 using FFmpeg.

Available bitrate options:

| Bitrate | Output |
|---------|--------|
| 128 kbps | Compact |
| 192 kbps | Standard |
| 256 kbps | High bitrate |
| 320 kbps | Maximum selectable bitrate |

Audio conversion does not improve the original source quality.

### Download Management

- Multiple URL submissions
- Sequential download queue
- Download progress tracking
- Download speed monitoring
- Estimated remaining time
- Cancellation and retry
- Pause and resume when supported
- Download destination selection
- File verification using FFprobe

### Built-in Media Player

- MP4 video playback
- MP3 audio playback
- Image viewing
- Play and pause controls
- Playback timeline
- Volume control
- Mute functionality
- Fullscreen playback
- Forward and backward seeking
- Keyboard shortcuts

| Shortcut | Action |
|----------|--------|
| Space | Play / Pause |
| Left Arrow | Seek backward 10 seconds |
| Right Arrow | Seek forward 10 seconds |
| Escape | Exit fullscreen |

### Download History

ReelDrop uses SQLite to manage download records locally.

- Download timestamps
- Original media URLs
- File locations
- File sizes and formats
- Download status
- Search and filtering
- Record management
- Media reopening
- Redownloading

Clearing download history does not automatically delete downloaded files.

### User Interface

ReelDrop features a modern desktop interface inspired by premium dashboard applications.

Available themes:

- **Dark** — Modern dark interface
- **Light** — Clean and bright interface
- **OLED** — Minimal true-black interface

The interface includes animated progress indicators, page transitions, notifications, and a dedicated sidebar.

The current application interface is available in Azerbaijani.

### Smart Features

- Instagram URL detection from the clipboard
- Optional automatic media analysis
- Windows system notifications
- In-app notifications
- Persistent user settings
- Configurable default download preferences
- Download engine updates
- Previous engine version restoration

## Technology Stack

| Technology | Purpose |
|------------|---------|
| Python | Application logic |
| PySide6 | Desktop interface |
| Qt Multimedia | Media playback |
| yt-dlp | Media extraction and downloading |
| Instaloader | Photo and carousel extraction |
| FFmpeg | Media conversion |
| FFprobe | Media verification and metadata |
| SQLite | Local data storage |
| Requests | HTTP communication |
| QSS | Interface styling |
| pytest | Automated testing |
| PyInstaller | Windows executable packaging |
| PowerShell | Build automation |

## System Requirements

### Recommended Environment

- Windows 11 (64-bit)
- Python 3.12 for source development
- FFmpeg and FFprobe
- Internet connection
- Sufficient storage for downloaded media

A dedicated GPU is not required.

## Installation

### Option 1: Windows Executable

ReelDrop can be packaged as a standalone Windows desktop application using PyInstaller.

Check the repository's Releases section for available builds.

Prebuilt downloads are not guaranteed to be available during release candidate development.

### Option 2: Run from Source

Clone the repository:

```powershell
git clone https://github.com/Isayev03/ReelDrop.git
cd ReelDrop
```

Access to the repository is required while it remains private.

Create a virtual environment:

```powershell
py -3.12 -m venv .venv
```

Upgrade pip:

```powershell
.\.venv\Scripts\python.exe -m pip install --upgrade pip
```

Install dependencies:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
```

Install the download engine:

```powershell
.\.venv\Scripts\python.exe -m reeldrop.services.updater
```

Verify dependencies:

```powershell
.\.venv\Scripts\python.exe -m pip check
```

Launch ReelDrop:

```powershell
.\.venv\Scripts\python.exe main.py
```

Ensure FFmpeg and FFprobe are installed and available through the system PATH.

## Build from Source

ReelDrop includes a PowerShell build script.

Run:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\build.ps1
```

The build process:

1. Verifies required tools.
2. Executes automated tests.
3. Generates the Windows application icon.
4. Packages the application using PyInstaller.
5. Includes the download engine and media tools.

The executable is generated at:

```text
dist/ReelDrop/ReelDrop.exe
```

Launch the executable:

```powershell
.\dist\ReelDrop\ReelDrop.exe
```

The packaged executable must remain with its accompanying internal dependencies.

## Architecture

ReelDrop follows a modular architecture that separates the application interface, core logic, media services, and local storage.

```text
ReelDrop/
│
├── assets/
│   └── logo/
│       ├── reeldrop.svg
│       └── reeldrop.ico
│
├── reeldrop/
│   ├── config.py
│   │
│   ├── core/
│   │   ├── files.py
│   │   └── urls.py
│   │
│   ├── services/
│   │   ├── engine.py
│   │   ├── updater.py
│   │   └── worker.py
│   │
│   ├── storage/
│   │   └── database.py
│   │
│   └── ui/
│       ├── player.py
│       ├── theme.py
│       └── window.py
│
├── tests/
│   ├── test_core.py
│   ├── test_gui.py
│   ├── test_integration.py
│   └── test_urls.py
│
├── main.py
├── build.ps1
├── requirements.txt
├── requirements-dev.txt
├── .gitignore
└── README.md
```

### Architecture Layers

| Layer | Responsibility |
|-------|----------------|
| Presentation | Interface, themes, and media player |
| Core | URL validation, filenames, and format selection |
| Services | Media extraction, processing, and updates |
| Storage | SQLite history and persistent settings |
| Infrastructure | External processes and Windows integration |
| Testing | Automated functional and integration checks |

Network operations and media processing are separated from the main GUI thread to improve application responsiveness.

## Testing

ReelDrop includes automated tests covering:

- URL validation and normalization
- Unsafe URL detection
- Filename safety
- Duplicate file protection
- Video quality selection
- SQLite history
- Persistent settings
- External process execution
- FFmpeg and FFprobe integration
- Application startup
- Interface navigation
- Theme switching
- Queue status management

Run all tests:

```powershell
.\.venv\Scripts\python.exe -m pytest -v
```

### Recorded Test Results

| Result | Count |
|--------|------:|
| Passed | 50 |
| Failed | 0 |
| Skipped | 1 |
| Total | 51 |

These results represent a successful local test run of the release candidate.

They do not guarantee compatibility with every Instagram post or Windows environment.

### Real Instagram Integration Test

Use a public media URL that you own or have permission to download:

```powershell
$env:REELDROP_TEST_URL = "YOUR_AUTHORIZED_INSTAGRAM_URL"
```

```powershell
.\.venv\Scripts\python.exe -m pytest tests/test_integration.py -v
```

Remove the temporary environment variable:

```powershell
Remove-Item Env:REELDROP_TEST_URL
```

## Security and Privacy

ReelDrop is designed around local processing and responsible media access.

- No mandatory account registration
- No dedicated backend server
- No paid API dependency
- Local SQLite storage
- Strict Instagram URL validation
- Safe filename handling
- Duplicate file protection
- External process execution without shell invocation
- Standard SSL certificate verification
- SHA-256 verification of download engine updates
- User confirmation before file deletion
- User approval before engine updates

Application settings, history, logs, and the local download engine are stored under:

```text
%LOCALAPPDATA%\ReelDrop\
```

The application communicates with external media servers and official update sources when required.

## Known Limitations

- Instagram may restrict unauthenticated media access.
- Private and login-restricted content is not supported.
- Photo and carousel extraction depends on Instagram availability.
- Video quality options depend on the original media source.
- Pause and resume support depends on the download backend.
- Download queue persistence across application restarts is not yet implemented.
- The media library currently depends on download history records.
- Full application updates require a new application build.
- Additional Windows compatibility and security testing is required before the stable release.

## Development Roadmap

### Release Candidate

- [x] Modular application architecture
- [x] Modern desktop interface
- [x] Media extraction and downloading
- [x] MP3 conversion
- [x] Download queue
- [x] SQLite history
- [x] Built-in media player
- [x] Multiple themes
- [x] Smart clipboard
- [x] Notifications
- [x] Download engine update mechanism
- [x] Automated tests
- [x] Windows executable packaging

### Planned Improvements

- [ ] GitHub Actions CI/CD
- [ ] GitHub Releases distribution
- [ ] Windows installer
- [ ] Persistent download queue
- [ ] Independent media library index
- [ ] Improved error diagnostics
- [ ] English interface localization
- [ ] Comprehensive security audit
- [ ] Clean Windows installation testing
- [ ] Stable v1.0 release

## Version History

| Version | Status |
|---------|--------|
| v0.1.0-dev | Initial development |
| v1.0.0-rc.1 | Release candidate |
| v1.0.0 | Planned stable release |

## Responsible Use

ReelDrop is intended exclusively for downloading media that users own or have explicit permission to download.

Users are responsible for complying with applicable copyright laws, platform terms, and content ownership rights.

ReelDrop does not attempt to bypass Instagram authentication or privacy restrictions.

ReelDrop is an independent project and is not affiliated with, endorsed by, or sponsored by Instagram or Meta Platforms, Inc.

## License

No open-source license has been assigned to ReelDrop at this time.

Third-party dependencies remain subject to their respective licenses.

## Author

**Isayev03**

GitHub: [@Isayev03](https://github.com/Isayev03)

---

<div align="center">

<img src="assets/logo/reeldrop.svg" width="48" alt="ReelDrop">

**ReelDrop**

YOUR MEDIA. YOUR CONTROL.

Built with Python and Qt.

</div>