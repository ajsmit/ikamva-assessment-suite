# Installation Guide (Beginner-Friendly)

This guide walks you through installing and launching iKamva Assessment Suite on macOS, Windows, and Linux.

## Before You Start

You need:

- internet access,
- Python 3.9 or newer,
- access to a Terminal (macOS/Linux) or PowerShell (Windows).

### Recommended Python distribution: Miniconda (preferred)

For novice users, **Miniconda** is the preferred way to install Python because it:

- keeps this app isolated from your system Python,
- makes it easy to remove/update later,
- tends to reduce "dependency" problems on Windows.

Download Miniconda here:
- <https://docs.conda.io/en/latest/miniconda.html>

**Notes by operating system**
- **Windows:** install Miniconda, then use **“Miniconda Prompt”** from the Start Menu.
- **macOS:** choose the correct installer for your Mac (**Apple Silicon / arm64** vs Intel / x86_64).
- **Linux:** use the installer script for your architecture, then follow the on-screen instructions.

## Step 1: Check Python

### macOS / Linux

```bash
python3 --version
```

### Windows (PowerShell)

```powershell
py --version
```

If Python is not installed yet, you can either:
- install **Miniconda** (preferred): <https://docs.conda.io/en/latest/miniconda.html>, or
- install Python from: <https://www.python.org/downloads/>

## Step 2: Get the App (clone from GitHub)

If you do not already have the project folder, download it from GitHub.

### macOS / Linux

```bash
git clone https://github.com/ajsmit/ikamva-assessment-suite.git
cd ikamva-assessment-suite
```

### Windows (PowerShell)

```powershell
git clone https://github.com/ajsmit/ikamva-assessment-suite.git
cd ikamva-assessment-suite
```

If you already have the folder on your computer, just `cd` into it.

## Step 3 (Preferred): Create a Miniconda environment

Open **Miniconda Prompt** (Windows) or a Terminal (macOS/Linux), then run:

```bash
conda create -n ikamva python=3.12 pip
conda activate ikamva
```

(Any Python version **>= 3.9** is fine; 3.11/3.12 are good defaults.)

## Step 4 (Alternative): Create a Virtual Environment (venv)

If you are *not* using Miniconda, you can use `venv` instead.

### macOS / Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### Windows (PowerShell)

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
```

If PowerShell blocks activation, run this once:

```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

Then run the activation command again.

## Step 5: Upgrade pip

### macOS / Linux

```bash
python -m pip install --upgrade pip
```

### Windows (PowerShell)

```powershell
py -m pip install --upgrade pip
```

## Step 6: Install iKamva Assessment Suite

### Option A: Install from GitHub (no download needed)

```bash
pip install "git+https://github.com/ajsmit/ikamva-assessment-suite.git"
```

### Option B: Install from a local folder (after cloning/downloading)

```bash
pip install .
```

This installs the app and creates command-line launchers.

### If you received a single `.whl` file instead

If someone sent you a wheel file (for example: `ikamva_assessment_suite-1.0.0-py3-none-any.whl`), install it like this:

```bash
pip install /path/to/ikamva_assessment_suite-1.0.0-py3-none-any.whl
```

## Step 7: Launch the App

```bash
ikamva
```

Alternative (works even if the `ikamva` command is not found):

```bash
python -m ikamva
```

Alternative command (same app):

```bash
ikamva-assessment-suite
```

## First-Run Notes

The app creates a user folder at `~/.ikamva` (Windows equivalent is in your user profile).

Inside it:

- `settings.json` stores your app preferences,
- `logs/` stores app log files.

## Email Configuration (UWC Gmail)

In the app:

1. Open `Settings`.
2. Enter SMTP server settings.
3. Use `Help -> Email Setup Guide` for step-by-step app password setup.

## Build a Redistributable Package (Optional)

If you want wheel/source package files for installation elsewhere:

```bash
python -m pip install --upgrade build
python -m build
```

Output files are placed in `dist/`.

## Updating After Code Changes

If you re-install after pulling new changes:

```bash
pip install --upgrade .
```

For active development, use:

```bash
pip install -e .
```

## Troubleshooting

### `pip` command not found

Use:

```bash
python -m pip install .
```

### PyQt installation errors

- confirm Python is 3.9+,
- update pip first,
- retry the install while your virtual environment is active.

### App command not found after install

- make sure the virtual environment is activated,
- reinstall with `pip install .`,
- test with: `python -m ikamva`

## Uninstall

```bash
pip uninstall ikamva-assessment-suite
```
