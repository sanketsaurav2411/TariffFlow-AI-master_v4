import os
import json
import asyncio
from urllib.parse import urljoin, urlparse
from playwright.async_api import async_playwright

SAVE_FOLDER = "downloaded_rulings"
INDEX_FILE = "rulings_index.json"
os.makedirs(SAVE_FOLDER, exist_ok=True)

# Loop across all 11 NAC Commodity Groups (Chapters 1 to 98)
NAC_GROUPS = list(range(1, 12))
BASE_URL = "https://naccustoms.gov.in/annexureb_external.php?nac="

async def main():
    print("Launching automated browser for all NAC groups (1 to 11)...")
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        context = await browser.new_context(accept_downloads=True)
        page = await context.new_page()

        all_rulings = []

        for nac_id in NAC_GROUPS:
            target_url = f"{BASE_URL}{nac_id}"
            print(f"\n==========================================")
            print(f" Navigating to NAC Group {nac_id}: {target_url}")
            print(f"==========================================")

            try:
                await page.goto(target_url, wait_until="domcontentloaded", timeout=45000)
                await page.wait_for_timeout(3000)
            except Exception as e:
                print(f"Error accessing NAC {nac_id}: {e}")
                continue

            rows = await page.query_selector_all("table tbody tr")
            if not rows:
                rows = await page.query_selector_all("table tr")

            print(f"Found {len(rows)} rows under NAC {nac_id}.")

            for idx, row in enumerate(rows, start=1):
                cols = await row.query_selector_all("td")
                if len(cols) < 3:
                    continue  # Skip header or empty row

                order_no = (await cols[1].inner_text()).strip()
                applicant = (await cols[2].inner_text()).strip()

                pdf_link = await row.query_selector("a[href*='.pdf'], a:has-text('View'), a:has-text('Download')")
                saved_pdf_name = None

                if pdf_link:
                    href = await pdf_link.get_attribute("href")
                    if href:
                        full_pdf_url = urljoin(page.url, href)
                        url_filename = os.path.basename(urlparse(full_pdf_url).path)
                        safe_order = "".join([c if c.isalnum() else "_" for c in order_no])

                        # Prefix with NAC group and index to guarantee unique filenames
                        if url_filename and url_filename.lower().endswith(".pdf"):
                            saved_pdf_name = f"NAC{nac_id}_{idx}_{url_filename}"
                        else:
                            saved_pdf_name = f"NAC{nac_id}_{idx}_{safe_order}.pdf"

                        file_path = os.path.join(SAVE_FOLDER, saved_pdf_name)

                        if not os.path.exists(file_path):
                            try:
                                response = await context.request.get(full_pdf_url)
                                if response.status == 200:
                                    with open(file_path, "wb") as f:
                                        f.write(await response.body())
                                    print(f"  ✓ Saved PDF: {saved_pdf_name}")
                                else:
                                    print(f"  ✗ Server error {response.status} for {full_pdf_url}")
                            except Exception as e:
                                print(f"  ✗ Download failed: {e}")
                        else:
                            print(f"  ℹ Already exists: {saved_pdf_name}")

                all_rulings.append({
                    "nac_group": nac_id,
                    "row_index": idx,
                    "order_number": order_no,
                    "applicant": applicant,
                    "file_name": saved_pdf_name
                })

            # Save progress after every NAC group
            with open(INDEX_FILE, "w", encoding="utf-8") as f:
                json.dump(all_rulings, f, indent=4, ensure_ascii=False)

        await browser.close()
        print(f"\nFinished scraping all NAC groups. Total rulings recorded: {len(all_rulings)}")

if __name__ == "__main__":
    asyncio.run(main())