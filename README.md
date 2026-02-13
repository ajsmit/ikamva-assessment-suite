# iKamva Assessment Suite

iKamva Assessment Suite is a desktop application for lecturers and tutors who need to:

- process iKamva bulk ZIP submissions,
- standardize student file names,
- attach feedback files, and
- send feedback emails in batches.

The app is built with Python + PyQt5 and ships as an installable package.

## Quick Start

For full beginner instructions, read `INSTALLATION.md`.

Preferred Python distribution for novice users: **Miniconda**.

### Option A (recommended): install directly from GitHub

1) Create and activate a Conda environment

```bash
conda create -n ikamva python=3.12 pip
conda activate ikamva
```

2) Install from GitHub

```bash
pip install "git+https://github.com/ajsmit/ikamva-assessment-suite.git"
```

3) Launch

```bash
ikamva
```

### Option B: install from a local clone (developer / offline)

1) Clone the repo

```bash
git clone https://github.com/ajsmit/ikamva-assessment-suite.git
cd ikamva-assessment-suite
```

2) Install

```bash
pip install .
```

3) Launch

```bash
ikamva
```

### Option C: use `venv` instead of Conda

1) Create and activate a virtual environment

macOS / Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Windows (PowerShell):

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
```

2) Install from GitHub

```bash
pip install "git+https://github.com/ajsmit/ikamva-assessment-suite.git"
```

3) Launch

```bash
ikamva
```

If the `ikamva` command is not found, use:

```bash
python -m ikamva
```

## What Gets Stored on Your Computer

The app stores user data under `~/.ikamva`:

- `~/.ikamva/settings.json`: saved app settings (including email settings)
- `~/.ikamva/logs/`: runtime logs

## Email Setup

From inside the app:

1. Open `Settings`.
2. Configure SMTP details.
3. Use `Help -> Email Setup Guide` for UWC Gmail + app password instructions.

The same guide is also available in `src/ikamva/docs/email_setup_guide.md`.

## Build Installation Artifacts

To produce installable distribution files (`.whl` and source tarball):

```bash
python -m pip install --upgrade build
python -m build
```

Artifacts are created in `dist/`.

## Development Install

```bash
pip install -e .
```

## Project Layout

```text
iKamva_app/
├── pyproject.toml
├── setup.py
├── README.md
├── INSTALLATION.md
├── src/
│   └── ikamva/
│       ├── app.py
│       ├── assets/
│       └── docs/
└── archive/
```
