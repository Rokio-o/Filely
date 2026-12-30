from pathlib import Path

APP_NAME = "Filely"
APP_VERSION = "2.0"

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
SETTINGS_FILE = DATA_DIR / "settings.json"
HISTORY_FILE = DATA_DIR / "history.json"
TRASH_FOLDER_NAME = ".filely_trash"

DEFAULT_DOWNLOADS_DIR = Path.home() / "Downloads"

FILE_CATEGORIES = {
    "Images": [".jpg", ".jpeg", ".png", ".gif", ".bmp", ".tiff", ".svg", ".webp", ".ico", ".heic"],
    "Documents": [".pdf", ".doc", ".docx", ".txt", ".rtf", ".odt", ".xls", ".xlsx", ".ppt", ".pptx", ".csv", ".md"],
    "Audio": [".mp3", ".wav", ".flac", ".aac", ".ogg", ".m4a", ".wma"],
    "Videos": [".mp4", ".avi", ".mkv", ".mov", ".wmv", ".webm", ".flv"],
    "Installers": [".exe", ".msi", ".dmg", ".deb", ".rpm", ".appimage", ".pkg"],
    "Code": [".py", ".js", ".html", ".css", ".ts", ".tsx", ".jsx", ".json", ".yaml", ".yml", ".toml", ".sql", ".sh", ".java", ".c", ".cpp", ".rb", ".php", ".go", ".rs"],
    "Archives": [".zip", ".tar", ".gz", ".tar.gz", ".tar.bz2", ".tar.xz", ".7z", ".rar", ".bz2", ".xz", ".iso"],
}

CATEGORY_ORDER = list(FILE_CATEGORIES.keys()) + ["Others"]

COMPOUND_EXTENSIONS = (".tar.gz", ".tar.bz2", ".tar.xz")

IGNORED_FILENAMES = {
    "desktop.ini",
    "thumbs.db",
    ".ds_store",
}

PARTIAL_EXTENSIONS = {
    ".crdownload",
    ".part",
    ".tmp",
    ".opdownload",
}

DEFAULT_SETTINGS = {
    "target_folder": str(DEFAULT_DOWNLOADS_DIR),
    "conflict_policy": "rename",  # rename | skip | overwrite
    "duplicate_delete_mode": "trash",  # trash | permanent
    "include_subfolders_for_duplicates": True,
    "auto_watch_enabled": False,
    "auto_watch_interval": 10,
    "theme": "light",  # light | dark
    "categories": FILE_CATEGORIES,
}
