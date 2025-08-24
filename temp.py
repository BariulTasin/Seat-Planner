import os

def print_tree(startpath, prefix=""):
    # List all items in the directory
    items = os.listdir(startpath)
    items.sort()  # Optional: sort alphabetically
    for index, item in enumerate(items):
        path = os.path.join(startpath, item)
        connector = "└── " if index == len(items) - 1 else "├── "
        print(prefix + connector + item)
        if os.path.isdir(path):
            extension = "    " if index == len(items) - 1 else "│   "
            print_tree(path, prefix + extension)

# Replace '.' with any path you want to start from
directory_to_scan = "."
print(directory_to_scan)
print_tree(directory_to_scan)
