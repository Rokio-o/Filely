# Filely

A smart Downloads folder organizer designed for developers.

Filely automatically scans your Downloads folder and organizes files into categorized subfolders based on their file extension.

---

## Features

- Scans your Downloads folder automatically
- Detects file types by extension
- Moves files into organized category folders
- Creates destination folders if they don't exist
- Works on any computer (no hardcoded paths)

---

## Project Structure

```
Filely/
│
├── main.py              # Entry point — runs the organizer
├── config.py            # File category definitions
├── organizer/
│   ├── __init__.py
│   ├── scanner.py       # Reads files from the Downloads folder
│   ├── categorizer.py   # Detects the category of each file
│   └── mover.py         # Creates folders and moves files
│
└── requirements.txt
```

---

## How It Works

1. Scans your `Downloads` folder for all files
2. Reads each file's extension (e.g. `.mp3`, `.pdf`)
3. Matches the extension to a category
4. Creates the category folder inside `Downloads` if it doesn't exist
5. Moves the file into the correct folder

---

## File Categories

| Category   | Extensions |
|------------|------------|
| Images     | `.jpg` `.jpeg` `.png` `.gif` `.bmp` `.tiff` `.svg` `.webp` |
| Documents  | `.pdf` `.doc` `.docx` `.txt` `.rtf` `.odt` `.xls` `.xlsx` `.ppt` `.pptx` `.csv` |
| Audio      | `.mp3` `.wav` `.flac` `.aac` `.ogg` `.m4a` |
| Videos     | `.mp4` `.avi` `.mkv` `.mov` `.wmv` |
| Installers | `.exe` `.msi` `.dmg` `.deb` `.rpm` |
| Code       | `.py` `.js` `.html` `.css` `.ts` `.json` `.java` `.c` `.cpp` `.rb` `.php` |
| Archives   | `.zip` `.tar` `.gz` `.7z` `.rar` `.bz2` |
| Others     | anything that doesn't match the above |

---

## Requirements

- Python 3.6+
- No external libraries — uses Python Standard Library only

---

## Usage

```bash
# Navigate to the project folder
cd path/to/Filely

# Run the organizer
python main.py
```

Your Downloads folder will be organized immediately.

---

## Roadmap

- [x] Phase 1 — Console File Organizer
- [ ] Phase 2 — GUI
- [ ] Phase 3 — Automatic Folder Monitoring
- [ ] Phase 4 — Duplicate Detection
- [ ] Phase 5 — Smart ZIP Extraction
- [ ] Phase 6 — Restore & History
- [ ] Phase 7 — Storage Statistics
- [ ] Phase 8 — Settings
- [ ] Phase 9 — Windows Installer
- [ ] Phase 10 — AI Features
