from pathlib import Path

# returns a list of files in the given folder path
def get_files(folder_path):

    # empty list to store the files
    files = []

    # loop through the files in the folder path and add them to the list
    for file in folder_path.iterdir():
        if file.is_file():
            files.append(file)
    return files
        

