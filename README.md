# TNAS Copy Tool

A simple tool to copy folders to a TNAS (Network Attached Storage) or any other destination, with visual progress tracking.

## Features
- **GUI**: Easy to use graphical interface.
- **CLI**: Command line interface for automation.
- **Progress Tracking**: Visual progress bar for both file count and data size.
- **Authentication**: Supports network share authentication using Windows `net use`.

## Installation

### Download Executable
For Windows users, you can download the latest standalone executable from the [Releases Page](https://github.com/rohan552/sync-master/releases). No Python installation is required.

### Run from Source
1. Ensure Python 3.x is installed.
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

## Usage

### GUI Mode
Run the graphical interface:
```bash
python gui.py
```
- Enter Source and Destination paths (e.g., `C:\MyFiles` and `\\TNAS\Backup`).
- Optionally provide Username/Password if the destination requires it.
- Click "Start Copy".

### CLI Mode
Run from the command line:
```bash
python cli.py --source "C:\SourcePath" --dest "\\TNAS\SharedFolder" --user "admin" --password "123456"
```

Arguments:
- `--source`: Path to the folder you want to copy.
- `--dest`: Destination path (can be a local folder or network share).
- `--user` (Optional): Username for the network share.
- `--password` (Optional): Password for the network share.

## Notes
- The tool acts as a "one-way sync" or "copy". It will copy all files from source to destination.
- If files already exist at the destination, they will be overwritten if the operating system allows it.
