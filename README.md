# UpdateLab

A simple, modern update manager for Windows powered by `winget`. View available updates, install them with one click, and browse all programs on your system — in a clean, cross-theme UI.

![Version](https://img.shields.io/badge/version-0.1.4-blue)
![Platform](https://img.shields.io/badge/platform-Windows%2010%2F11-lightgrey)
![Python](https://img.shields.io/badge/python-3.11-blue)

## Features

- **Updates tab** — lists all packages with available updates. Select one, several, or all, and install with a click.
- **All Programs tab** — shows every program `winget` knows about, with an inline indicator when an update is available.
- **Multi-language** — English, Ukrainian, German, Spanish, French. Switched live from **View → Language**.
- **Light & dark themes** — toggle from **View → Theme**. Light is the default.
- **Self-update from GitHub** — the version button at the bottom-right quietly checks GitHub for a new release. If found, it turns into **"⬆ Install vX.Y.Z"** — click to download and install automatically.
- **Remembers window state** — position and size are saved to `%APPDATA%\UpdateLab\settings.json`.
- **Centered on first launch** — no more off-screen windows.

## Requirements

- Windows 10 (1809+) or Windows 11
- `winget` — usually preinstalled. If missing, install **App Installer** from Microsoft Store.

## Installation

### Option A — Installer (recommended)

1. Go to the [Releases](../../releases) page.
2. Download the latest **`UpdateLab_Setup_X.Y.Z.exe`**.
3. Run it. A wizard will guide you — you don't need administrator rights.
4. Launch **UpdateLab** from the Start menu.

### Option B — Portable

1. Download **`UpdateLab.exe`** from the [Releases](../../releases) page.
2. Drop it anywhere (USB stick, folder, Desktop).
3. Double-click to run — no installation required.

> **Note:** On first launch Windows SmartScreen may warn about an unsigned binary. Click **"More info" → "Run anyway"** — this is expected for any `.exe` without a paid code-signing certificate.

## Building from source

```bash
git clone https://github.com/<your-user>/UpdateLab.git
cd UpdateLab
pip install customtkinter pyinstaller
python updater.py
