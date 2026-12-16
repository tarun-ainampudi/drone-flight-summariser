import os

def _log(level, msg):
    filename = os.path.basename(__file__)
    print(f"[{level}] [{filename}] {msg}")

def check_exists(file_path):
    if not os.path.exists(file_path):
        print_error(f"{file_path} doesn't exist")
        return False
    return True

def print_error(msg):
    _log("Error", msg)

def print_info(msg):
    _log("Info", msg)

def print_debug(msg):
    _log("Debug", msg)