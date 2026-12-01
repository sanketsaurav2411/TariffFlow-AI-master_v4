import os
import json

SAVE_FOLDER = r"C:\Users\Rishabh Aggarwal\Desktop\customs_scraper\downloaded_rulings"
INDEX_FILE = r"C:\Users\Rishabh Aggarwal\Desktop\customs_scraper\rulings_index.json"

def rebuild_index():
    if not os.path.exists(SAVE_FOLDER):
        print(f"Directory '{SAVE_FOLDER}' not found.")
        return

    all_rulings = []
    print("Scanning folder to rebuild rulings index...")

    for idx, filename in enumerate(os.listdir(SAVE_FOLDER), start=1):
        if filename.lower().endswith(".pdf"):
            # Try to infer some basic metadata from the filename if possible
            # e.g., if it starts with NAC, extract the group
            nac_group = None
            if filename.startswith("NAC"):
                try:
                    parts = filename.split("_")
                    nac_group = int(parts[0].replace("NAC", ""))
                except:
                    pass

            all_rulings.append({
                "index": idx,
                "file_name": filename,
                "nac_group": nac_group,
                "order_number": filename.replace(".pdf", ""),
                "applicant": "Unknown (Colleague / External)" if "NAC" not in filename else "Scraped Portal"
            })

    # Save the comprehensive index
    with open(INDEX_FILE, "w", encoding="utf-8") as f:
        json.dump(all_rulings, f, indent=4, ensure_ascii=False)

    print(f"✅ Successfully rebuilt '{INDEX_FILE}'!")
    print(f"Total indexed rulings: {len(all_rulings)}")

if __name__ == "__main__":
    rebuild_index()