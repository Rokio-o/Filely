from pathlib import Path

def move_file(file, destination_folder):

    # create the destination folder if it doesn't exist
    destination_folder.mkdir(parents=True, exist_ok=True)

    # move the file to the destination folder
    file.rename(destination_folder / file.name)