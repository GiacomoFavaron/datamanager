import os
import hashlib
import shutil
from pathlib import Path
from datetime import datetime
from tqdm import tqdm
from thefuzz import process

# --- CONFIGURATION ---
SD_NAME = "Untitled"  # Ensure this matches your Finder name!
BASE_WIP_PATH = Path("/Users/jack/root/Video") # Adjust to your actual folder
SD_CLIP_PATH = Path(f"/Volumes/{SD_NAME}/PRIVATE/M4ROOT/CLIP")

def get_file_hash(filepath, chunk_size=1024 * 1024):
    """Generates a SHA-256 hash for integrity."""
    sha256 = hashlib.sha256()
    try:
        with open(filepath, 'rb') as f:
            while chunk := f.read(chunk_size):
                sha256.update(chunk)
        return sha256.hexdigest()
    except Exception:
        return None

def create_folder_structure(project_path):
    """Creates your specific layout."""
    structure = [
        "1. Project files",
        "2. Footage",
        "3. Audio/Music",
        "3. Audio/SFX",
        "4. Assets",
        "5. Exports"
    ]
    for folder in structure:
        (project_path / folder).mkdir(parents=True, exist_ok=True)

def find_or_create_project(initial_input, shooting_date):
    current_input = initial_input
    
    while True:
        if current_input.lower() == 'skip':
            return None
            
        existing_projects = [f.name for f in BASE_WIP_PATH.iterdir() if f.is_dir()]
        match = process.extractOne(current_input, existing_projects) if existing_projects else None
        
        # 1. Check for Fuzzy Match
        if match and match[1] > 60:
            confirm = input(f"   ?? Found existing project: '{match[0]}'. Use this? (y/n/skip): ").lower()
            if confirm == 'y':
                return BASE_WIP_PATH / match[0]
            if confirm == 'skip':
                return None
            # If 'n', we continue to the "Create New" prompt below
        
        # 2. Confirm Creation of New Project
        create_confirm = input(f"   ?? Create NEW project '{shooting_date} {current_input}'? (y/retry/skip): ").lower()
        
        if create_confirm == 'y':
            new_project_path = BASE_WIP_PATH / f"{shooting_date} {current_input}"
            create_folder_structure(new_project_path)
            return new_project_path
        elif create_confirm == 'skip':
            return None
        else:
            current_input = input("   >> Enter a different project name (or 'skip'): ").strip()

def run_manager():
    print("--- 🚀 Media Manager Started ---")
    
    # Check if SD card path exists
    if not SD_CLIP_PATH.exists():
        print(f"❌ Error: Cannot find Sony folder at {SD_CLIP_PATH}")
        print("Check if your SD card is named 'Untitled' and has the PRIVATE/M4ROOT/CLIP structure.")
        return

    # Scan and group
    files_by_date = {}
    all_mp4s = list(SD_CLIP_PATH.glob("*.MP4")) + list(SD_CLIP_PATH.glob("*.mp4"))
    
    if not all_mp4s:
        print("Empty card: No .MP4 files found.")
        return

    for file in all_mp4s:
        mtime = datetime.fromtimestamp(file.stat().st_mtime).strftime("%Y.%m.%d")
        files_by_date.setdefault(mtime, []).append(file)

    print(f"🔎 Found {len(all_mp4s)} videos across {len(files_by_date)} shooting days.")

    for date, files in sorted(files_by_date.items()):
        print(f"\n📅 Date: {date} ({len(files)} files)")
        project_name = input(f"   >> Target Project Name (or press Enter to skip this day): ").strip()
        
        if not project_name:
            continue

        # Logic Update: Capture the path and check if it's None
        project_dir = find_or_create_project(project_name, date)
        
        if project_dir is None:
            print(f"   ⏭️ Skipping footage from {date}.")
            continue

        footage_target = project_dir / "2. Footage" / date
        footage_target.mkdir(parents=True, exist_ok=True)

        for video_file in tqdm(files, desc="      Copying"):
            dest_video = footage_target / video_file.name
            xml_file = SD_CLIP_PATH / (video_file.stem + "M01.XML")

            # Copy Video
            v_source_hash = get_file_hash(video_file)
            if dest_video.exists() and get_file_hash(dest_video) == v_source_hash:
                pass # Skip duplicate
            else:
                shutil.copy2(video_file, dest_video)
                if get_file_hash(dest_video) != v_source_hash:
                    print(f"❌ INTEGRITY FAILURE: {video_file.name}")

            # Copy XML
            if xml_file.exists():
                shutil.copy2(xml_file, footage_target / xml_file.name)

    print("\n✅ All tasks finished.")

if __name__ == "__main__":
    run_manager()
