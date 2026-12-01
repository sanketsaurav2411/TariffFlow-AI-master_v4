import os
import json
import hashlib

# Point directly to your local Windows folder path
SAVE_FOLDER = r"C:\Users\Rishabh Aggarwal\Desktop\customs_scraper\downloaded_rulings"
INDEX_FILE = r"C:\Users\Rishabh Aggarwal\Desktop\customs_scraper\rulings_index.json"

def compute_file_hash(filepath):
    hasher = hashlib.md5()
    with open(filepath, "rb") as f:
        buf = f.read()
        hasher.update(buf)
    return hasher.hexdigest()

def deduplicate_rulings():
    if not os.path.exists(SAVE_FOLDER):
        print(f"Directory '{SAVE_FOLDER}' not found.")
        return

    seen_hashes = {}
    duplicate_count = 0
    total_files = 0

    print("Scanning rulings for duplicates...")
    for filename in os.listdir(SAVE_FOLDER):
        if filename.lower().endswith(".pdf"):
            total_files += 1
            filepath = os.path.join(SAVE_FOLDER, filename)
            file_hash = compute_file_hash(filepath)

            if file_hash in seen_hashes:
                original_file = seen_hashes[file_hash]
                print(f"  [DUPLICATE] '{filename}' is identical to '{original_file}'. Removing...")
                os.remove(filepath)
                duplicate_count += 1
            else:
                seen_hashes[file_hash] = filename

    print(f"\nDeduplication complete!")
    print(f"  - Total PDFs scanned: {total_files}")
    print(f"  - Duplicates removed: {duplicate_count}")
    print(f"  - Unique rulings retained: {total_files - duplicate_count}")

    # Clean up the JSON index
    if os.path.exists(INDEX_FILE):
        with open(INDEX_FILE, "r", encoding="utf-8") as f:
            rulings = json.load(f)
        
        seen_order_numbers = set()
        unique_rulings = []
        for r in rulings:
            order_no = r.get("order_number") or r.get("order_no")
            if order_no not in seen_order_numbers:
                seen_order_numbers.add(order_no)
                unique_rulings.append(r)

        with open(INDEX_FILE, "w", encoding="utf-8") as f:
            json.dump(unique_rulings, f, indent=4, ensure_ascii=False)
        print(f"  - Cleaned '{INDEX_FILE}': {len(rulings)} -> {len(unique_rulings)} entries.")

if __name__ == "__main__":
    deduplicate_rulings()