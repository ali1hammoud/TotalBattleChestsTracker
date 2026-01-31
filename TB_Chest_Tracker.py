import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import pyautogui
import time
import os
from datetime import datetime
import threading
import math
# Initialize PaddleOCR instance
from paddleocr import PaddleOCR
import json
import csv
from pathlib import Path
import sqlite3
import subprocess

# Initialize OCR
# Global OCR entry point
_ocr_instance = None

def get_ocr_instance():
    global _ocr_instance
    if _ocr_instance is None:
        print("Initializing PaddleOCR...")
        # Initialize PaddleOCR instance
        _ocr_instance = PaddleOCR(
            use_doc_orientation_classify=False,
            use_doc_unwarping=False,
            use_textline_orientation=False,)

            # uncomment this line if all players name in English
            # lang='en')
    return _ocr_instance

def init_db():
    """Initialize the SQLite database."""
    conn = sqlite3.connect('chests.db')
    c = conn.cursor()
    
    # Main chests table - no UNIQUE constraint to allow identical chests in same image
    c.execute('''
        CREATE TABLE IF NOT EXISTS chests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            chest_type TEXT,
            player_name TEXT,
            source_level TEXT,
            date TEXT,
            image_name TEXT
        )
    ''')
    
    # Track processed images to avoid re-processing
    c.execute('''
        CREATE TABLE IF NOT EXISTS processed_images (
            image_name TEXT PRIMARY KEY,
            processed_date TEXT,
            chest_count INTEGER
        )
    ''')
    
    # Create indexes for performance on common queries
    c.execute("CREATE INDEX IF NOT EXISTS idx_image_name ON chests(image_name)")
    c.execute("CREATE INDEX IF NOT EXISTS idx_player_name ON chests(player_name)")
    c.execute("CREATE INDEX IF NOT EXISTS idx_date ON chests(date)")
    
    # Points Rules table
    c.execute('''
        CREATE TABLE IF NOT EXISTS points_rules (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            chest_type_keyword TEXT,
            min_level INTEGER,
            max_level INTEGER,
            points INTEGER
        )
    ''')
    
    # Check if rules exist, if not seed defaults
    c.execute("SELECT COUNT(*) FROM points_rules")
    if c.fetchone()[0] == 0:
        print("Seeding default point rules...")
        defaults = [
            # Common Crypt
            ('common', 5, 5, 13),
            ('common', 10, 10, 35),
            ('common', 15, 15, 75),
            ('common', 20, 20, 167),
            ('common', 25, 25, 175), 

            # Rare Crypt
            ('rare', 10, 10, 66), ('rare', 15, 15, 130), ('rare', 20, 20, 319),
            ('rare', 25, 25, 628), ('rare', 30, 30, 1349),
            
            # Epic Crypt (excluding monster via logic later, here just key "epic")
            # Note: "monster" will be checked first or prioritized in logic
            ('epic', 5, 5, 308), ('epic', 10, 10, 598), ('epic', 15, 15, 890),
            ('epic', 20, 20, 1184), ('epic', 25, 25, 1480), ('epic', 30, 30, 1750), ('epic', 35, 35, 2100),
            
            # Citadel (Elf/Cur) - using "citadel" to match both
            ('citadel', 10, 10, 18), ('citadel', 15, 15, 30), ('citadel', 20, 20, 38),
            ('citadel', 25, 25, 95), ('citadel', 30, 30, 130),
            
            # Arena
            ('gladiator', 0, 999, 30),
            
            # Heroic
            ('heroic', 16, 19, 115), ('heroic', 20, 24, 205),
            ('heroic', 25, 25, 455), ('heroic', 26, 45, 640),
            
            # Ancient Chest
            ('ancient', 10, 14, 135), ('ancient', 15, 19, 155), ('ancient', 20, 24, 250),
            ('ancient', 25, 29, 290), ('ancient', 30, 34, 425), ('ancient', 35, 39, 765),
            ('ancient', 40, 44, 805), ('ancient', 45, 999, 880),
            
            # Bank Checks (keyword matches)
            # Assuming these appear in chest_type like "woodchest" or similar, or we match exact
            ('wood', 0, 999, 38), ('bronze', 0, 999, 82), ('silver', 0, 999, 145),
            ('gold', 0, 999, 340), ('precious', 0, 999, 670), ('magic', 0, 999, 1540)
        ]
        c.executemany('INSERT INTO points_rules (chest_type_keyword, min_level, max_level, points) VALUES (?, ?, ?, ?)', defaults)
        
    conn.commit()
    conn.close()

def save_to_db(results):
    """Save extraction results to database, tracking processed images."""
    if not results:
        return
        
    conn = sqlite3.connect('chests.db')
    c = conn.cursor()
    
    # Group results by image_name
    images_to_process = {}
    for res in results:
        img_name = res.get('image_name')
        if img_name and res.get('chest_type'):
            if img_name not in images_to_process:
                images_to_process[img_name] = []
            images_to_process[img_name].append(res)
    
    if not images_to_process:
        conn.close()
        print("No valid records to save.")
        return
    
    # Check which images have already been processed
    image_names = list(images_to_process.keys())
    placeholders = ','.join('?' for _ in image_names)
    c.execute(f"SELECT image_name FROM processed_images WHERE image_name IN ({placeholders})", image_names)
    already_processed = {row[0] for row in c.fetchall()}
    
    # Prepare data for insertion
    new_chests = []
    new_images = []
    skipped_images = 0
    
    for img_name, chests in images_to_process.items():
        if img_name in already_processed:
            skipped_images += 1
            continue
        
        # Collect all chests from this image
        for res in chests:
            new_chests.append((
                res.get('chest_type'),
                res.get('player_name'),
                res.get('source_level'),
                res.get('timestamp'),
                img_name
            ))
        
        # Mark image as processed
        new_images.append((
            img_name,
            datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            len(chests)
        ))
    
    # Insert all data
    try:
        if new_chests:
            c.executemany('''
                INSERT INTO chests (chest_type, player_name, source_level, date, image_name)
                VALUES (?, ?, ?, ?, ?)
            ''', new_chests)
        
        if new_images:
            c.executemany('''
                INSERT INTO processed_images (image_name, processed_date, chest_count)
                VALUES (?, ?, ?)
            ''', new_images)
        
        conn.commit()
        
        # Report results
        if new_chests:
            print(f"Saved {len(new_chests)} chest record(s) from {len(new_images)} image(s) to database 'chests.db'")
        if skipped_images > 0:
            print(f"Skipped {skipped_images} already-processed image(s)")
        if not new_chests and not skipped_images:
            print("No new records to save.")
            
    except sqlite3.Error as e:
        print(f"Error saving to database: {e}")
        conn.rollback()
            
    conn.close()

def extract_chest_info(text_lines):
    """
    Extract chest information from OCR text lines.
    Format is always: [chest_type, 'From: player_name', 'Source: source_info', ...]
    Returns: list of dicts with chest_type, player_name, source_level for each chest found
    """
    chests = []
    
    # Process text_lines in groups of 3 (chest_type, From:, Source:)
    i = 0
    while i < len(text_lines):
        chest_type = text_lines[i].strip().replace(" ", "").lower() if i < len(text_lines) else None
        
        # Get "From: player_name" line
        from_line = text_lines[i + 1].strip() if i + 1 < len(text_lines) else ""
        # Extract player name from "From: name" format (case-insensitive)
        player_name = None
        if from_line.lower().startswith('from:'):
            player_name = from_line[5:].strip()  # Remove "From:" prefix
        
        # Get "Source: source_info" line
        source_line = text_lines[i + 2].strip() if i + 2 < len(text_lines) else ""
        # Extract source from "Source: info" format (case-insensitive)
        source_level = None
        if source_line.lower().startswith('source:'):
            source_level = source_line[7:].strip().replace(" ", "").lower()  # Remove "Source:" prefix and spaces
        
        # Only add if we have at least a chest type
        if chest_type:
            chests.append({
                'chest_type': chest_type,
                'player_name': player_name,
                'source_level': source_level
            })
        
        # Move to next group of 3
        i += 3
    
    return chests

def process_image(image_path, ocr_instance):
    """
    Process a single image with OCR and extract chest information.
    """
    print(f"Processing: {image_path}")
    
    try:
        # Run OCR
        result = ocr_instance.predict(input=str(image_path))
        # Extract text from OCR results (result is always a dict with 'rec_texts')
        all_text = []
        for res in result:
            if isinstance(res, dict) and 'rec_texts' in res:
                all_text.extend(res['rec_texts'])
            elif hasattr(res, 'rec_texts'):
                texts = res.rec_texts
                if isinstance(texts, list):
                    all_text.extend(texts)
                else:
                    all_text.append(str(texts))
        
        # Extract chest information (returns list of chests)
        chests = extract_chest_info(all_text)
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        # Add image metadata to each chest
        image_name = os.path.basename(image_path)
        for chest in chests:
            chest['image_path'] = str(image_path)
            chest['image_name'] = image_name
            chest['timestamp'] = timestamp
            chest['extracted_text'] = '\n'.join(all_text)  # Store full text for debugging
        
        return chests if chests else [{
            'image_path': str(image_path),
            'image_name': image_name,
            'timestamp': timestamp,
            'chest_type': None,
            'player_name': None,
            'source_level': None,
            'extracted_text': '\n'.join(all_text)
        }]
    
    except Exception as e:
        print(f"Error processing {image_path}: {str(e)}")
        return [{
            'image_path': str(image_path),
            'image_name': os.path.basename(image_path),
            'chest_type': None,
            'player_name': None,
            'source_level': None,
            'timestamp': timestamp,
            'error': str(e)
        }]

def process_folder(folder_path, output_file=None):
    """
    Process all images in a folder and extract chest information.
    
    Args:
        folder_path: Path to folder containing chest images
        output_file: Optional path to save results JSON file
    """
    folder_path = Path(folder_path)
    
    if not folder_path.exists():
        print(f"Error: Folder {folder_path} does not exist!")
        return
    
    # Supported image extensions
    image_extensions = {'.png', '.jpg', '.jpeg', '.bmp', '.tiff', '.tif'}
    
    # Get all image files
    image_files = [
        f for f in folder_path.iterdir() 
        if f.suffix.lower() in image_extensions and f.is_file()
    ]
    
    if not image_files:
        print(f"No image files found in {folder_path}")
        return
    
    print(f"Found {len(image_files)} image(s) to process...")
    
    # Process each image
    results = []
    for i, image_file in enumerate(sorted(image_files), 1):
        print(f"\n[{i}/{len(image_files)}] Processing {image_file.name}...")
        chests = process_image(image_file, get_ocr_instance())
        results.extend(chests)  # Extend since process_image returns a list
        
        # Print extracted info for each chest
        for j, chest in enumerate(chests, 1):
            if len(chests) > 1:
                print(f"  Chest {j}:")
            print(f"    Chest Type: {chest.get('chest_type', 'Not found')}")
            print(f"    From: {chest.get('player_name', 'Not found')}")
            print(f"    Source: {chest.get('source_level', 'Not found')}")
    
    # Save results as JSON
    if output_file is None:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        json_output = folder_path / f"chest_extraction_results_{timestamp}.json"
        csv_output = folder_path / f"chest_extraction_results_{timestamp}.csv"
    else:
        output_path = Path(output_file)
        json_output = output_path.with_suffix('.json')
        csv_output = output_path.with_suffix('.csv')
    
    # Save JSON
    with open(json_output, 'w', encoding='utf-8') as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    
    # Save CSV for easy viewing
    with open(csv_output, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=['chest_type', 'player_name', 'source_level', 'date', 'image_name', 'image_path'])
        writer.writeheader()
        for result in results:
            writer.writerow({
                'chest_type': result.get('chest_type', ''),
                'player_name': result.get('player_name', ''),
                'source_level': result.get('source_level', ''),
                'date': result.get('timestamp', ''),
                'image_name': result.get('image_name', ''),
                'image_path': result.get('image_path', '')
            })
    
    print(f"\n{'='*60}")
    print(f"Processing complete!")
    print(f"Results saved to:")
    print(f"  JSON: {json_output}")
    print(f"  CSV:  {csv_output}")
    print(f"Total images processed: {len(results)}")
    print(f"{'='*60}")
    
    # Print summary
    successful = sum(1 for r in results if r.get('chest_type') is not None)
    print(f"\nSummary:")
    print(f"  Total chests found: {len(results)}")
    print(f"  Successfully extracted: {successful}/{len(results)}")
    print(f"  Failed: {len(results) - successful}/{len(results)}")
    
    # Save to database
    try:
        init_db()
        save_to_db(results)
    except Exception as e:
        print(f"Error saving to database: {e}")

    return results

class PointsManager(tk.Toplevel):
    def __init__(self, parent):
        super().__init__(parent)
        self.title("Manage Points Rules")
        self.geometry("700x500")
        
        # Columns
        self.columns = ('id', 'keyword', 'min_lvl', 'max_lvl', 'points')
        
        # Treeview
        tree_frame = tk.Frame(self, pady=10, padx=10)
        tree_frame.pack(fill=tk.BOTH, expand=True)
        
        self.tree = ttk.Treeview(tree_frame, columns=self.columns, show='headings')
        self.tree.heading('id', text='ID')
        self.tree.heading('keyword', text='Keyword')
        self.tree.heading('min_lvl', text='Min Level')
        self.tree.heading('max_lvl', text='Max Level')
        self.tree.heading('points', text='Points')
        
        self.tree.column('id', width=30)
        self.tree.column('keyword', width=150)
        self.tree.column('min_lvl', width=70)
        self.tree.column('max_lvl', width=70)
        self.tree.column('points', width=70)
        
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        # Scrollbar
        scrollbar = ttk.Scrollbar(tree_frame, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscroll=scrollbar.set)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Edit Frame
        edit_frame = tk.LabelFrame(self, text="Add / Edit Rule", padx=10, pady=10)
        edit_frame.pack(fill=tk.X, padx=10, pady=5)
        
        # Inputs
        tk.Label(edit_frame, text="Keyword:").grid(row=0, column=0, padx=5)
        self.keyword_var = tk.StringVar()
        tk.Entry(edit_frame, textvariable=self.keyword_var).grid(row=0, column=1, padx=5)
        
        tk.Label(edit_frame, text="Min Level:").grid(row=0, column=2, padx=5)
        self.min_lvl_var = tk.IntVar(value=0)
        tk.Entry(edit_frame, textvariable=self.min_lvl_var, width=8).grid(row=0, column=3, padx=5)
        
        tk.Label(edit_frame, text="Max Level:").grid(row=0, column=4, padx=5)
        self.max_lvl_var = tk.IntVar(value=999)
        tk.Entry(edit_frame, textvariable=self.max_lvl_var, width=8).grid(row=0, column=5, padx=5)
        
        tk.Label(edit_frame, text="Points:").grid(row=0, column=6, padx=5)
        self.points_var = tk.IntVar(value=0)
        tk.Entry(edit_frame, textvariable=self.points_var, width=8).grid(row=0, column=7, padx=5)
        
        # Buttons
        btn_frame = tk.Frame(self, pady=10)
        btn_frame.pack(fill=tk.X)
        
        tk.Button(btn_frame, text="Add New", command=self.add_rule, bg="#4CAF50", fg="white").pack(side=tk.LEFT, padx=20)
        tk.Button(btn_frame, text="Update Selected", command=self.update_rule, bg="#2196F3", fg="white").pack(side=tk.LEFT, padx=20)
        tk.Button(btn_frame, text="Delete Selected", command=self.delete_rule, bg="#f44336", fg="white").pack(side=tk.LEFT, padx=20)
        
        # Load Data
        self.load_data()
        self.tree.bind('<<TreeviewSelect>>', self.on_select)
        
    def load_data(self):
        for item in self.tree.get_children():
            self.tree.delete(item)
            
        conn = sqlite3.connect('chests.db')
        c = conn.cursor()
        c.execute("SELECT * FROM points_rules ORDER BY chest_type_keyword, min_level")
        for row in c.fetchall():
            self.tree.insert('', tk.END, values=row)
        conn.close()
        
    def on_select(self, event):
        selected = self.tree.selection()
        if selected:
            values = self.tree.item(selected[0])['values']
            # values = (id, keyword, min, max, points)
            self.keyword_var.set(values[1])
            self.min_lvl_var.set(values[2])
            self.max_lvl_var.set(values[3])
            self.points_var.set(values[4])
            
    def add_rule(self):
        try:
            kw = self.keyword_var.get().strip().lower()
            min_l = self.min_lvl_var.get()
            max_l = self.max_lvl_var.get()
            pts = self.points_var.get()
            
            if not kw:
                messagebox.showerror("Error", "Keyword is required")
                return
                
            conn = sqlite3.connect('chests.db')
            c = conn.cursor()
            c.execute("INSERT INTO points_rules (chest_type_keyword, min_level, max_level, points) VALUES (?, ?, ?, ?)",
                      (kw, min_l, max_l, pts))
            conn.commit()
            conn.close()
            self.load_data()
            self.clear_form()
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def update_rule(self):
        selected = self.tree.selection()
        if not selected:
            return
        
        rule_id = self.tree.item(selected[0])['values'][0]
        try:
            kw = self.keyword_var.get().strip().lower()
            min_l = self.min_lvl_var.get()
            max_l = self.max_lvl_var.get()
            pts = self.points_var.get()
            
            conn = sqlite3.connect('chests.db')
            c = conn.cursor()
            c.execute("UPDATE points_rules SET chest_type_keyword=?, min_level=?, max_level=?, points=? WHERE id=?",
                      (kw, min_l, max_l, pts, rule_id))
            conn.commit()
            conn.close()
            self.load_data()
        except Exception as e:
            messagebox.showerror("Error", str(e))
            
    def delete_rule(self):
        selected = self.tree.selection()
        if not selected:
            return
            
        if not messagebox.askyesno("Confirm", "Delete this rule?"):
            return
            
        rule_id = self.tree.item(selected[0])['values'][0]
        conn = sqlite3.connect('chests.db')
        c = conn.cursor()
        c.execute("DELETE FROM points_rules WHERE id=?", (rule_id,))
        conn.commit()
        conn.close()
        self.load_data()
        self.clear_form()

    def clear_form(self):
        self.keyword_var.set("")
        self.min_lvl_var.set(0)
        self.max_lvl_var.set(999)
        self.points_var.set(0)

class ChestCaptureGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Chest Capture Tool")
        self.root.title("Chest Capture Tool")
        self.root.geometry("500x470")
        
        
        # Variables
        self.save_folder = None
        self.box_coords = None  # (x1, y1, x2, y2)
        self.click_point = None  # (x, y)
        self.capturing = False
        self.image_count = 0
        self.num_chests_var = tk.StringVar(value="40")

        # Initialize DB
        try:
            init_db()
        except Exception as e:
            print(f"DB Init Error: {e}")
        
        # GUI Elements
        self.setup_ui()
        
    def setup_ui(self):
        # Folder selection
        folder_frame = tk.Frame(self.root, pady=10)
        folder_frame.pack(fill=tk.X, padx=20)
        
        tk.Label(folder_frame, text="Save Folder:", font=("Arial", 10)).pack(side=tk.LEFT)
        self.folder_label = tk.Label(folder_frame, text="Not selected", fg="gray", font=("Arial", 9))
        self.folder_label.pack(side=tk.LEFT, padx=10)
        
        tk.Button(folder_frame, text="Select Folder", command=self.select_folder).pack(side=tk.RIGHT)
        
        # Chest Count
        count_frame = tk.Frame(self.root, pady=10)
        count_frame.pack(fill=tk.X, padx=20)
        
        tk.Label(count_frame, text="Number of Chests:", font=("Arial", 10)).pack(side=tk.LEFT)
        tk.Entry(count_frame, textvariable=self.num_chests_var, width=10).pack(side=tk.LEFT, padx=10)
        
        # Box selection
        box_frame = tk.Frame(self.root, pady=10)
        box_frame.pack(fill=tk.X, padx=20)
        
        tk.Label(box_frame, text="Screen Box:", font=("Arial", 10)).pack(side=tk.LEFT)
        self.box_label = tk.Label(box_frame, text="Not selected", fg="gray", font=("Arial", 9))
        self.box_label.pack(side=tk.LEFT, padx=10)
        
        tk.Button(box_frame, text="Select Box", command=self.select_box).pack(side=tk.RIGHT)
        
        # Click point selection
        point_frame = tk.Frame(self.root, pady=10)
        point_frame.pack(fill=tk.X, padx=20)
        
        tk.Label(point_frame, text="Click Point:", font=("Arial", 10)).pack(side=tk.LEFT)
        self.point_label = tk.Label(point_frame, text="Not selected", fg="gray", font=("Arial", 9))
        self.point_label.pack(side=tk.LEFT, padx=10)
        
        tk.Button(point_frame, text="Select Point", command=self.select_point).pack(side=tk.RIGHT)
        
        # Instructions
        instructions = tk.Text(self.root, height=8, wrap=tk.WORD, font=("Arial", 9), bg="#f0f0f0")
        instructions.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
        instructions.insert("1.0", 
            "Instructions:\n\n"
            "1. Click 'Select Folder' to choose where images will be saved\n"
            "2. Write the total number of chests that you want to extract\n"
            "3. Click 'Select Box' - Click and drag to draw a rectangle around the chests\n"
            "4. Click 'Select Point' - position mouse on 'Open' button\n"
            "5. Click 'Start Capture' to begin\n"
            "6. Tool captures current view (4 chests), clicks 4 times to advance, repeats until 'Stop'")
        instructions.config(state=tk.DISABLED)
        
        # Control buttons
        # Control buttons Row 1
        control_frame = tk.Frame(self.root, pady=5)
        control_frame.pack(fill=tk.X, padx=20)
        
        self.start_button = tk.Button(control_frame, text="Start Capture", 
                                      command=self.start_capture, bg="#4CAF50", fg="white", 
                                      font=("Arial", 10, "bold"), padx=20, pady=5)
        self.start_button.pack(side=tk.LEFT, padx=5)
        
        self.stop_button = tk.Button(control_frame, text="Stop Capture", 
                                     command=self.stop_capture, bg="#f44336", fg="white", 
                                     font=("Arial", 10, "bold"), padx=20, pady=5, state=tk.DISABLED)
        self.stop_button.pack(side=tk.LEFT, padx=5)

        self.ocr_button = tk.Button(control_frame, text="Start OCR", 
                                     command=self.start_ocr, bg="#2196F3", fg="white", 
                                     font=("Arial", 10, "bold"), padx=20, pady=5)
        self.ocr_button.pack(side=tk.LEFT, padx=5)

        # Control buttons Row 2
        control_frame2 = tk.Frame(self.root, pady=5)
        control_frame2.pack(fill=tk.X, padx=20)

        self.dash_button = tk.Button(control_frame2, text="Open Dashboard", 
                                     command=self.open_dashboard, bg="#9C27B0", fg="white", 
                                     font=("Arial", 10, "bold"), padx=20, pady=5)
        self.dash_button.pack(side=tk.LEFT, padx=5)

        self.points_button = tk.Button(control_frame2, text="Manage Points", 
                                     command=self.open_points_manager, bg="#FF9800", fg="white", 
                                     font=("Arial", 10, "bold"), padx=20, pady=5)
        self.points_button.pack(side=tk.LEFT, padx=5)
        
        # Status label
        self.status_label = tk.Label(self.root, text="Ready", fg="green", font=("Arial", 9))
        self.status_label.pack(pady=5)
        
    def select_folder(self):
        folder = filedialog.askdirectory(title="Select folder to save images")
        if folder:
            self.save_folder = folder
            self.folder_label.config(text=os.path.basename(folder), fg="black")
            self.status_label.config(text=f"Folder selected: {folder}", fg="green")
    
    def select_box(self):
        # Minimize main window
        self.root.withdraw()
        time.sleep(0.2)
        
        # Create full screen overlay
        self.overlay = tk.Toplevel(self.root)
        self.overlay.attributes('-fullscreen', True)
        self.overlay.attributes('-alpha', 0.3)  # Transparent
        self.overlay.config(bg='grey')
        self.overlay.attributes('-topmost', True)
        
        # Canvas for drawing
        self.canvas = tk.Canvas(self.overlay, highlightthickness=0, bg='grey')
        self.canvas.pack(fill=tk.BOTH, expand=True)
        
        # Variables for drawing
        self.start_x = None
        self.start_y = None
        self.rect_id = None
        
        # Bind events
        self.canvas.bind('<Button-1>', self._on_mouse_down)
        self.canvas.bind('<B1-Motion>', self._on_mouse_drag)
        self.canvas.bind('<ButtonRelease-1>', self._on_mouse_up)
        # Escape to cancel
        self.overlay.bind('<Escape>', lambda e: self._cancel_selection())
        
        # Instructions cursor
        self.overlay.config(cursor="cross")

    def _on_mouse_down(self, event):
        self.start_x = event.x
        self.start_y = event.y
        self.rect_id = self.canvas.create_rectangle(
            self.start_x, self.start_y, self.start_x, self.start_y, 
            outline='red', width=2
        )

    def _on_mouse_drag(self, event):
        if self.start_x is None:
            return
        cur_x, cur_y = event.x, event.y
        self.canvas.coords(self.rect_id, self.start_x, self.start_y, cur_x, cur_y)

    def _on_mouse_up(self, event):
        if self.start_x is None:
            return
            
        end_x, end_y = event.x, event.y
        self.overlay.destroy()
        self.root.deiconify()
        
        # Calculate coords
        x1 = min(self.start_x, end_x)
        y1 = min(self.start_y, end_y)
        x2 = max(self.start_x, end_x)
        y2 = max(self.start_y, end_y)
        
        # Validate size
        if (x2 - x1) < 10 or (y2 - y1) < 10:
            messagebox.showwarning("Warning", "Selection too small, please try again.")
            return

        self.box_coords = (x1, y1, x2, y2)
        width = x2 - x1
        height = y2 - y1
        
        self.box_label.config(text=f"Selected: {width}x{height} at ({x1}, {y1})", fg="black")
        self.status_label.config(text=f"Box selected: {width}x{height} pixels", fg="green")

    def _cancel_selection(self):
        self.overlay.destroy()
        self.root.deiconify()
    
    def select_point(self):
        if not self.save_folder:
            messagebox.showwarning("Warning", "Please select a save folder first!")
            return
        
        # Minimize window to get out of the way
        self.root.withdraw()
        time.sleep(0.2)
        
        # Create full screen overlay
        self.overlay = tk.Toplevel(self.root)
        self.overlay.attributes('-fullscreen', True)
        self.overlay.attributes('-alpha', 0.3)  # Transparent
        self.overlay.config(bg='grey')
        self.overlay.attributes('-topmost', True)
        self.overlay.config(cursor="cross")
        
        # Bind events
        self.overlay.bind('<Button-1>', self._on_point_click)
        self.overlay.bind('<Escape>', lambda e: self._cancel_point_selection())
        
    def _on_point_click(self, event):
        # Capture screen coordinates
        x, y = self.overlay.winfo_pointerxy()
        self.click_point = (x, y)
        
        self.overlay.destroy()
        self.root.deiconify()
        
        self.point_label.config(text=f"Selected: ({x}, {y})", fg="black")
        self.status_label.config(text=f"Click point selected: ({x}, {y})", fg="green")

    def _cancel_point_selection(self):
        self.overlay.destroy()
        self.root.deiconify()
    
    def start_capture(self):
        # Validate inputs
        if not self.save_folder:
            messagebox.showerror("Error", "Please select a save folder first!")
            return
        
        if not self.box_coords:
            messagebox.showerror("Error", "Please select a screen box first!")
            return
        
        if not self.click_point:
            messagebox.showerror("Error", "Please select a click point first!")
            return
        
        self.capturing = True
        self.image_count = 0
        self.start_button.config(state=tk.DISABLED)
        self.stop_button.config(state=tk.NORMAL)
        
        # Start capture in a separate thread-like operation
        self.root.after(100, self.capture_loop)
    
    def capture_loop(self):
        if not self.capturing:
            return
        
        try:
            x1, y1, x2, y2 = self.box_coords
            width = x2 - x1
            height = y2 - y1
            click_x, click_y = self.click_point
            
            # Capture screenshot of current view (showing 4 chests)
            self.status_label.config(text="Capturing current chest view...", fg="orange")
            self.root.update()
            
            screenshot = pyautogui.screenshot(region=(x1, y1, width, height))
            
            # Save image with timestamp
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:-3]
            filename = f"chest_{self.image_count:03d}_{timestamp}.png"
            filepath = os.path.join(self.save_folder, filename)
            screenshot.save(filepath)
            
            self.image_count += 1
            self.status_label.config(
                text=f"Captured image {self.image_count}: {filename}", 
                fg="green"
            )
            self.root.update()
            
            # Check if we're done
            try:
                num_chests = int(self.num_chests_var.get())
            except ValueError:
                num_chests = 40 # Default fallback
            
            # Each capture covers 4 chests
            # We need ceil(num_chests / 4) images
            total_images_needed = math.ceil(num_chests / 4)
            
            if self.image_count >= total_images_needed:
                self.status_label.config(text=f"Completed! Captured {self.image_count} images for {num_chests} chests.", fg="green")
                self.stop_capture()
                return

            # Click 4 times to advance to next set of 4 chests
            if self.capturing:
                self.status_label.config(text="Clicking 4 times to advance to next set...", fg="orange")
                self.root.update()
                
                for i in range(4):
                    pyautogui.click(click_x, click_y)
                    time.sleep(0.5)  # Small delay between clicks
                
                # Wait a moment for screen to update
                time.sleep(1)
            
            # Continue capturing after a short delay
            if self.capturing:
                self.root.after(2000, self.capture_loop)  # Wait 2 seconds before next capture
        
        except Exception as e:
            messagebox.showerror("Error", f"An error occurred: {str(e)}")
            self.stop_capture()

    def start_ocr(self):
        if not self.save_folder or not os.path.exists(self.save_folder):
            messagebox.showerror("Error", "Please select a valid folder first (or capture some images)!")
            return
        
        self.ocr_button.config(state=tk.DISABLED, text="Running...")
        self.status_label.config(text="Running OCR on captured images... Please wait.", fg="blue")
        
        # Run in thread
        threading.Thread(target=self._run_ocr_thread, daemon=True).start()
    
    def _run_ocr_thread(self):
        try:
            # We redirect stdout to capture progress if needed, but for now just run it
            results = process_folder(self.save_folder)
            
            self.root.after(0, lambda: self._ocr_finished(len(results)))
        except Exception as e:
            self.root.after(0, lambda: self._ocr_error(str(e)))
            
    def _ocr_finished(self, count):
        self.ocr_button.config(state=tk.NORMAL, text="Start OCR")
        self.status_label.config(text=f"OCR Complete! Processed {count} items. Check folder for JSON/CSV.", fg="green")
        messagebox.showinfo("Success", f"OCR Processing Complete!\nProcessed {count} items.\nResults saved in {self.save_folder}")
        
    def _ocr_error(self, error_msg):
        self.ocr_button.config(state=tk.NORMAL, text="Start OCR")
        self.status_label.config(text=f"OCR Failed: {error_msg}", fg="red")
        messagebox.showerror("OCR Error", f"An error occurred during OCR:\n{error_msg}")

    def open_dashboard(self):
        try:
            # Check if streamlit is installed
            subprocess.run(["streamlit", "--version"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
            
            # Run dashboard
            dashboard_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dashboard.py")
            if not os.path.exists(dashboard_path):
                 messagebox.showerror("Error", f"dashboard.py not found at:\n{dashboard_path}")
                 return

            subprocess.Popen(["streamlit", "run", dashboard_path], shell=True)
            self.status_label.config(text="Dashboard launched in browser!", fg="purple")
        except FileNotFoundError:
             messagebox.showerror("Error", "Streamlit not found. Please run: pip install streamlit")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to launch dashboard: {str(e)}")
    
    def open_points_manager(self):
        PointsManager(self.root)

    def stop_capture(self):
        self.capturing = False
        self.start_button.config(state=tk.NORMAL)
        self.stop_button.config(state=tk.DISABLED)
        self.status_label.config(text=f"Stopped. Total images captured: {self.image_count}", fg="red")

if __name__ == "__main__":
    print('Wait to load the OCR model...')
    root = tk.Tk()
    app = ChestCaptureGUI(root)
    root.mainloop()
