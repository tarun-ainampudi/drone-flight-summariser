import os

def _log(level, msg):
    print(f"[{level}] {msg}")

def check_exists(file_path):
    if not os.path.exists(file_path):
        print_error(f"file {file_path} doesn't exist")
        return False
    return True

def print_error(msg):
    _log("Error", msg)

def print_info(msg):
    _log("Info", msg)

def print_debug(msg):
    _log("Debug", msg)

def print_warn(msg):
    _log("Warning", msg)