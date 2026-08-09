import os
from pathlib import Path
import tkinter as tk
from tkinter import filedialog
import ollama

def get_folder_via_browser() -> Path | None:
    """Opens a native Windows browser dialog to select a folder."""
    root = tk.Tk()
    root.withdraw()
    root.attributes('-topmost', True)
    
    print("Opening Windows folder browser... Please select a directory.")
    selected_dir = filedialog.askdirectory(title="Select Folder Containing Images")
    
    if not selected_dir:
        return None
    return Path(selected_dir)

def load_existing_progress(output_path: Path) -> set:
    """Reads the text file to see which images are already processed."""
    processed_files = set()
    if output_path.exists():
        with open(output_path, "r", encoding="utf-8") as f:
            for line in f:
                if line.startswith("Filename: "):
                    filename = line.replace("Filename: ", "").strip()
                    processed_files.add(filename)
    return processed_files

def describe_images_on_cpu():
    """
    Prompts user for folder, uses lightweight Ollama Moondream model for CPU, 
    scans recursively through subfolders, and flushes data instantly.
    """
    # 1. Select the root folder
    root_folder_path = get_folder_via_browser()
    if root_folder_path is None:
        print("? Operation cancelled. No folder was selected.")
        return
        
    output_path = root_folder_path / "image_descriptions.txt"
    valid_extensions = {".jpg", ".jpeg", ".png", ".webp"}
    
    # 2. Gather all image files
    print("Scanning directory structure for images...")
    image_files = []
    for ext in valid_extensions:
        image_files.extend(list(root_folder_path.rglob(f"*{ext}")))
        image_files.extend(list(root_folder_path.rglob(f"*{ext.upper()}")))
    
    image_files = sorted(list(set(image_files)))
    total_images = len(image_files)

    if total_images == 0:
        print(f"?? No valid images found in {root_folder_path} or its subfolders.")
        return

    # Load progress to see if we can skip already processed pictures
    processed_set = load_existing_progress(output_path)
    if processed_set:
        print(f"Found existing progress log. {len(processed_set)} images will be skipped.")

    # Using the fast, lightweight local Moondream model
    model_name = 'moondream:latest'
    print(f"\nFound {total_images} total images. Using lightweight CPU vision model: {model_name}")
    print(f"Processing sequentially... Results save instantly to: {output_path}")
    print("Press Ctrl + C in the terminal window at any time to pause safely.\n")
    
    # 3. Open text file for appending (avoids overwriting if you stop and restart)
    with open(output_path, "a", encoding="utf-8") as out_file:
        
        for index, file_path in enumerate(image_files, start=1):
            # Skip if we already logged this file in a previous run
            if file_path.name in processed_set:
                continue
                
            relative_path = file_path.relative_to(root_folder_path)
            print(f"[{index}/{total_images}] Processing: {relative_path}...")
            
            try:
                # 4. Request multimodal description generation from Ollama
                response = ollama.generate(
                    model=model_name,
                    prompt='Write a short, descriptive paragraph explaining exactly what is inside this picture.',
                    images=[str(file_path.resolve())]
                )
                
                description = response['response'].strip()
                
                # 5. Format and append metadata to file
                out_file.write(f"Filename: {file_path.name}\n")
                out_file.write(f"Relative Path: {relative_path}\n")
                out_file.write(f"Full Path: {file_path.resolve()}\n")
                out_file.write(f"Description:\n{description}\n")
                out_file.write("-" * 50 + "\n\n")
                
                # Force Windows to flush cache buffer directly to disk immediately
                out_file.flush()
                print(f"[{index}/{total_images}] Saved successfully.")
                
            except KeyboardInterrupt:
                print("\n?? Execution paused by user. Progress saved safely.")
                return
            except Exception as e:
                print(f"? Error processing {file_path.name}: {e}")
                out_file.write(f"Filename: {file_path.name}\n")
                out_file.write(f"Relative Path: {relative_path}\n")
                out_file.write(f"Full Path: {file_path.resolve()}\n")
                out_file.write(f"Error generating description: {e}\n")
                out_file.write("-" * 50 + "\n\n")
                out_file.flush()
            
    print(f"\n?? Finished! All descriptions saved to:\n{output_path.resolve()}")

if __name__ == "__main__":
    describe_images_on_cpu()
