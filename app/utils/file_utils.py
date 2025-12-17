import os
from pathlib import Path

def get_file_extension(filename: str) -> str:
    return Path(filename).suffix.lower()

def is_supported_format(filename: str, supported_formats: list) -> bool:
    ext = get_file_extension(filename)
    return ext in supported_formats

def cleanup_temp_files(temp_files: list):
    for file in temp_files:
        try:
            if os.path.exists(file):
                os.remove(file)
        except:
            pass