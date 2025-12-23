def generate_plan():
    """Phase 1: Analyze files and create a plan (Saves incrementally)."""
    print("🕵️  STARTING ANALYSIS (Dry Run)...")
    setup_directories()
    
    files = [f for f in os.listdir(SOURCE_DIR) if f.lower().endswith('.pdf')]
    plan = []

    # Check if a partial plan already exists to resume (optional but helpful)
    if os.path.exists(PLAN_FILE):
        try:
            with open(PLAN_FILE, 'r') as f:
                plan = json.load(f)
            processed_files = {entry['original'] for entry in plan}
            print(f"🔄 Resuming... {len(plan)} files already planned.")
        except:
            processed_files = set()
    else:
        processed_files = set()

    for i, filename in enumerate(files):
        # Skip if already in the plan
        if filename in processed_files:
            continue

        print(f"[{i+1}/{len(files)}] Analyzing: {filename}...", end=" ", flush=True)
        
        text = extract_text(filename)
        if not text:
            print("❌ No text.")
            continue

        output = call_gemini(text)
        meta = parse_json(output)
        
        if not meta or meta.get('confidence') != 'high':
            print("⚠️  Low confidence.")
            continue

        # Construct new name
        date = meta.get('date', '0000-00-00')
        # Force Title Case for cleaner names
        title = re.sub(r'[<>:"/\\|?*]', '', meta.get('title', 'Doc')).strip().title()
        new_name = f"{date} {title}.pdf"
        
        entry = {
            "original": filename,
            "target": new_name
        }
        plan.append(entry)
        print(f"✅ Plan: {new_name}")
        
        # === SAVE IMMEDIATELY HERE ===
        with open(PLAN_FILE, 'w') as f:
            json.dump(plan, f, indent=2)
        # =============================

        time.sleep(1) 

    print(f"\n📄 Analysis Complete. Plan saved to '{PLAN_FILE}'.")
    print(f"👉 Review the JSON file, then set DRY_RUN = False to execute.")