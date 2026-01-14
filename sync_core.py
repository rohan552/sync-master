import os
import shutil
import subprocess
import time
from typing import Callable, Optional

class SyncEngine:
    def __init__(self):
        self.stop_requested = False

    def connect_share(self, path: str, username: str = None, password: str = None) -> bool:
        """
        Attempts to connect to a network share using 'net use'.
        If no credentials are provided, assumes existing access.
        """
        if not path.startswith(r"\\"):
            return True # Not a network path, nothing to do

        # Simple check if path is accessible
        if os.path.exists(path):
            return True

        if username and password:
            # Try to map with net use (we won't assign a drive letter, just IPC$)
            # Cleaning up first just in case
            subprocess.run(["net", "use", path, "/delete", "/y"], capture_output=True)
            
            cmd = ["net", "use", path, password, f"/user:{username}"]
            result = subprocess.run(cmd, capture_output=True, text=True)
            if result.returncode == 0:
                return True
            else:
                print(f"Connection failed: {result.stderr}")
                return False
        return False

    def _ensure_long_path(self, path):
        if os.name == 'nt' and not path.startswith('\\\\?\\'):
            if path.startswith('\\\\'):
                # Network share
                return '\\\\?\\UNC\\' + path[2:]
            return '\\\\?\\' + os.path.abspath(path)
        return path

    def scan_source(self, source_path: str):
        """
        Scans source directory to get total file count and size.
        Returns (total_files, total_bytes)
        """
        total_files = 0
        total_bytes = 0
        
        # Handle long path for initial check
        source_path_long = self._ensure_long_path(source_path)
        if not os.path.exists(source_path_long):
            # Fallback to original path for error message readability
            if not os.path.exists(source_path):
                 raise FileNotFoundError(f"Source path does not exist: {source_path}")

        for root, dirs, files in os.walk(source_path):
            if self.stop_requested:
                break
            for file in files:
                file_path = os.path.join(root, file)
                try:
                    file_path_long = self._ensure_long_path(file_path)
                    total_bytes += os.path.getsize(file_path_long)
                    total_files += 1
                except OSError:
                    pass # Skip unreadable files
        
        return total_files, total_bytes

    def copy_files(self, source_path: str, dest_path: str, progress_callback: Callable[[str, dict], None] = None):
        """
        Copies files from source to dest.
        progress_callback(event_type, data)
        Events:
        - 'progress': {'files': int, 'bytes': int, 'current': str}
        - 'success': {'file': str, 'size': int, 'status': 'Copied'|'Skipped'}
        - 'error': {'file': str, 'error': str}
        """
        self.stop_requested = False
        files_copied = 0
        bytes_copied = 0
        
        # Append the source folder name to the destination path
        source_path = os.path.normpath(source_path)
        dest_path = os.path.join(dest_path, os.path.basename(source_path))
        
        dest_path_long = self._ensure_long_path(dest_path)
        if not os.path.exists(dest_path_long):
            os.makedirs(dest_path_long)

        for root, dirs, files in os.walk(source_path):
            if self.stop_requested:
                break
            
            rel_path = os.path.relpath(root, source_path)
            dest_dir = os.path.join(dest_path, rel_path)
            
            # Handle long paths for directory creation
            dest_dir_long = self._ensure_long_path(dest_dir)
            if not os.path.exists(dest_dir_long):
                os.makedirs(dest_dir_long)

            for file in files:
                if self.stop_requested:
                    break
                
                src_file = os.path.join(root, file)
                dst_file = os.path.join(dest_dir, file)
                
                try:
                    src_file_long = self._ensure_long_path(src_file)
                    dst_file_long = self._ensure_long_path(dst_file)

                    if not os.path.exists(src_file_long):
                         if progress_callback:
                            progress_callback('error', {'file': file, 'error': f"File not found (phantom?): {src_file}"})
                         continue

                    file_size = os.path.getsize(src_file_long)
                    
                    # Check if skip is needed (simple size/time check)
                    should_skip = False
                    if os.path.exists(dst_file_long):
                        dst_size = os.path.getsize(dst_file_long)
                        src_mtime = os.path.getmtime(src_file_long)
                        dst_mtime = os.path.getmtime(dst_file_long)
                        # If size matches and dest is newer or same age, skip
                        if dst_size == file_size and dst_mtime >= src_mtime:
                            should_skip = True

                    if should_skip:
                        if progress_callback:
                            progress_callback('success', {'file': file, 'size': file_size, 'status': 'Skipped'})
                        # We still count bytes/files for total progress matching
                        files_copied += 1
                        bytes_copied += file_size
                    else:
                        shutil.copy2(src_file_long, dst_file_long)
                        files_copied += 1
                        bytes_copied += file_size
                        if progress_callback:
                            progress_callback('success', {'file': file, 'size': file_size, 'status': 'Copied'})
                    
                    if progress_callback:
                        progress_callback('progress', {'files': files_copied, 'bytes': bytes_copied, 'current': file})
                        
                except Exception as e:
                    if progress_callback:
                        progress_callback('error', {'file': file, 'error': f"{str(e)} (Path len: {len(src_file)})"})

    def stop(self):
        self.stop_requested = True
