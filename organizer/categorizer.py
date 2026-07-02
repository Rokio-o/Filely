from config import FILE_CATEGORIES

# function that takes a file as an input then returns the category of the file based on its extension
def get_category(file):
    # variable that stores the file extension
    file_extension = file.suffix.lower()

    # loop through the categories and their extensions
    for category, extensions in FILE_CATEGORIES.items():
        # if the file extension is in the list, return the category
        if file_extension in extensions:
            return category
    return "Others"
