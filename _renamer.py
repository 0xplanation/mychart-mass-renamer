import os
import json
import time
import shutil
import subprocess
import re

# ================= CONFIGURATION =================
# The command you verified works: gemini "prompt"
CLI_COMMAND = ["gemini"]

# Safety: True = Print plan only. False = Rename files.
DRY_RUN = False  

# Folders
SOURCE_DIR = "."
PROCESSED_DIR = "processed"
MANUAL_REVIEW_DIR = "_manual_review"
# =================================================

def setup_directories():
    if not os.path.exists(PROCESSED_DIR):
        os.makedirs(PROCESSED_DIR)
    if not os.path.exists(MANUAL_REVIEW_DIR):
        os.makedirs(MANUAL_REVIEW_DIR)

def extract_text_from_pdf(pdf_path):
    """Extracts text using pdftotext."""
    try:
        # Limit to first 3 pages (-l 3) to keep prompt size manageable
        result = subprocess.run(
            ["pdftotext", "-l", "3", "-layout", pdf_path, "-"],
            capture_output=True, text=True, check=True
        )
        return result.stdout.strip()
    except Exception:
        return None

def call_gemini(text):
    # Clean text to prevent shell escaping issues
    clean_text = text[:8000].replace('"', "'").replace('`', '')
    
    # IMPROVED PROMPT
    prompt = (
        "You are a medical records archivist. Rename this file. \n"
        "Return ONLY valid JSON: {\"date\": \"YYYY-MM-DD\", \"title\": \"ShortTitle\", \"confidence\": \"high\"}.\n"
        "RULES:\n"
        "1. Max 3 words for the title.\n"
        "2. NO PATIENT NAMES in the title.\n"
        "3. Map specific headers to generic types:\n"
        "   - 'HealthWell Approval' -> 'Insurance Approval'\n"
        "   - 'Payment Receipt' -> 'Receipt'\n"
        "   - 'After Visit Summary' -> 'AVS'\n"
        "Document Text:\n" + clean_text
    )

    try:
        result = subprocess.run(
            CLI_COMMAND + [prompt],
            capture_output=True, text=True, check=True
        )
        return result.stdout
    except Exception:
        return None

def parse_json(raw_output):
    """Extracts JSON from the CLI output."""
    if not raw_output: return None
    try:
        # Regex to find { ... } block ignoring markdown/chat logs
        match = re.search(r"\{.*\}", raw_output, re.DOTALL)
        if match:
            return json.loads(match.group(0))
        return None
    except:
        return None

def process_files():
    setup_directories()
    
    files = [f for f in os.listdir(SOURCE_DIR) if f.lower().endswith('.pdf')]
    print(f"📂 Found {len(files)} PDF files.")
    
    if DRY_RUN:
        print("🚧 DRY RUN MODE ENABLED (No files will be moved)\n")

    for filename in files:
        print(f"Processing: {filename}...")
        
        # 1. Extract Text
        text = extract_text_from_pdf(filename)
        if not text:
            print("   ⚠️ Skipped: No text found (Scanned PDF?)")
            continue

        # 2. Call CLI
        raw_output = call_gemini(text)
        
        # 3. Parse Result
        meta = parse_json(raw_output)
        
        if not meta or meta.get('confidence') != 'high':
            print("   ⚠️ Skipped: Could not parse JSON or low confidence.")
            continue

        # 4. Rename Logic
        date = meta.get('date', '0000-00-00')
        title = re.sub(r'[<>:"/\\|?*]', '', meta.get('title', 'Doc')).strip()
        new_name = f"{date} {title}.pdf"
        
        # Handle Duplicates
        dest = os.path.join(PROCESSED_DIR, new_name)
        count = 1
        while os.path.exists(dest):
            count += 1
            dest = os.path.join(PROCESSED_DIR, f"{date} {title}_v{count}.pdf")

        if DRY_RUN:
            print(f"   ✅ [PLAN] Rename to: {os.path.basename(dest)}")
        else:
            shutil.move(filename, dest)
            print(f"   ✅ Renamed: {os.path.basename(dest)}")
            
        time.sleep(1) # Politeness delay

if __name__ == "__main__":
    process_files()