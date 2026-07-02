from organizer.scanner import get_files
from organizer.categorizer import get_category
from organizer.mover import move_file
from pathlib import Path

def main():
    # get the current downloads folder path
    downloads_folder = Path.home() / "Downloads"

    # get all the files in the downloads folder
    files = get_files(Path(downloads_folder))

    # loop through files, categorize, then move to the designated folder
    for file in files:
        category = get_category(file)
        destination = Path(downloads_folder) / category
        move_file(file, destination)

if __name__ == "__main__":
    main()