"""
Income Business Portal  ->  CSV scraper   (Playwright / local)
==============================================================
The policyList portal is a React / Ant Design app: no clean API, no policy URLs,
button-based pagination, and "View" links with no href. So we drive a REAL browser
instead of fetching URLs — the no-href / JS-rendered problem disappears.

YOU log in by hand, once. This script NEVER types your username or password.

----------------------------------------------------------------------
SETUP  (one time)
    pip install playwright
    playwright install chromium

RUN
    python income_scraper.py
      -> A Chrome window opens on the Income login page.
      -> Log in manually (do any 2FA / OTP).
      -> Make sure the POLICY LIST is showing.
      -> Switch back to the terminal and press Enter.
      -> It scrapes every policy and writes income_policies.csv

CRASH-SAFE / RESUMABLE
    Each record is appended to progress.jsonl the moment it's scraped. If the run
    dies, just run it again — it skips what's done and continues. The login also
    persists (stored in the income_profile folder), so you usually won't re-login.
    To start completely fresh: delete progress.jsonl and the income_profile folder.
----------------------------------------------------------------------
"""

import json
import csv
from pathlib import Path
from playwright.sync_api import sync_playwright

# =========================== CONFIG ===========================
PORTAL_URL   = "https://business.online.income.com.sg/core/transactions/policyList"
PROFILE_DIR  = "income_profile"          # keeps you logged in between runs
JSONL_FILE   = "progress.jsonl"
CSV_FILE     = "income_policies.csv"

VIEW_SELECTOR  = "a.button"              # the "View" button on each list row
NEXT_SELECTOR  = "li.ant-pagination-next"  # Ant Design "next page" control
ITEM_SELECTOR  = ".item"                 # each label/value row on the detail view
TITLE_SELECTOR = ".itemTitle"            # field label  (e.g. "Name")
VALUE_SELECTOR = ".itemContent"          # field value  (e.g. "MDI FORTUNE PTE. LTD.")

DELAY_MS       = 600                     # pause after each action (politeness + render)
DETAIL_TIMEOUT = 15000                   # ms to wait for content to appear
# ==============================================================


def load_done():
    """Return (set of done (page,row) keys, list of records) from the JSONL log."""
    done, rows = set(), []
    if Path(JSONL_FILE).exists():
        for line in Path(JSONL_FILE).read_text(encoding="utf-8").splitlines():
            if line.strip():
                rec = json.loads(line)
                done.add((rec["_page"], rec["_row"]))
                rows.append(rec)
    return done, rows


def append_record(rec):
    with open(JSONL_FILE, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")


def scrape_detail(scope):
    """Read every .item label/value pair inside scope (the drawer, modal, or page)."""
    data = {}
    for item in scope.query_selector_all(ITEM_SELECTOR):
        t = item.query_selector(TITLE_SELECTOR)
        v = item.query_selector(VALUE_SELECTOR)
        if t and v:
            key = t.inner_text().strip()
            if key:
                data[key] = v.inner_text().strip()
    return data


def write_csv(rows):
    """Build the CSV from the union of all field names seen across records."""
    cols = []
    for r in rows:
        for k in r:
            if not k.startswith("_") and k not in cols:
                cols.append(k)
    with open(CSV_FILE, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(cols)
        for r in rows:
            w.writerow([r.get(c, "") for c in cols])
    print(f"\nWrote {len(rows)} rows  ->  {CSV_FILE}")


def main():
    done, rows = load_done()
    if done:
        print(f"Resuming — {len(done)} records already captured.")

    with sync_playwright() as p:
        ctx = p.chromium.launch_persistent_context(PROFILE_DIR, headless=False)
        page = ctx.pages[0] if ctx.pages else ctx.new_page()
        page.goto(PORTAL_URL)

        input("\n>>> Log in if needed, make sure the POLICY LIST is on screen, "
              "then press Enter here...\n")

        page.wait_for_selector(VIEW_SELECTOR, timeout=DETAIL_TIMEOUT)

        mode = None          # "drawer" or "route" — decided on the first View click
        page_num = 1

        while True:
            page.wait_for_selector(VIEW_SELECTOR, timeout=DETAIL_TIMEOUT)
            row_count = len(page.query_selector_all(VIEW_SELECTOR))
            print(f"\n--- List page {page_num}: {row_count} policies ---")

            for r in range(row_count):
                if (page_num, r) in done:
                    continue

                views = page.query_selector_all(VIEW_SELECTOR)  # re-query: DOM re-renders
                if r >= len(views):
                    break
                views[r].click()
                page.wait_for_timeout(DELAY_MS)

                drawer = page.query_selector(".ant-drawer-open, .ant-modal")
                if mode is None:
                    mode = "drawer" if drawer else "route"
                    print(f"    [navigation mode detected: {mode}]")

                try:
                    if drawer:
                        scope = page.query_selector(
                            ".ant-drawer-content, .ant-modal-content") or page
                        page.wait_for_selector(VALUE_SELECTOR, timeout=DETAIL_TIMEOUT)
                        rec = scrape_detail(scope)
                        close = page.query_selector(".ant-drawer-close, .ant-modal-close")
                        if close:
                            close.click()
                        else:
                            page.keyboard.press("Escape")
                        page.wait_for_timeout(DELAY_MS)
                    else:
                        page.wait_for_selector(VALUE_SELECTOR, timeout=DETAIL_TIMEOUT)
                        rec = scrape_detail(page)
                        page.go_back()
                        page.wait_for_selector(VIEW_SELECTOR, timeout=DETAIL_TIMEOUT)
                        page.wait_for_timeout(DELAY_MS)
                except Exception as e:
                    print(f"    ! page {page_num} row {r} failed: {e}")
                    rec = {"_error": str(e)}

                rec["_page"], rec["_row"] = page_num, r
                append_record(rec)
                rows.append(rec)
                done.add((page_num, r))
                label = rec.get("Name") or rec.get("Policy No") or rec.get("_error", "")
                print(f"    [{len(done)}] p{page_num} r{r}  {label}")

            # ---------- advance to next list page ----------
            nxt = page.query_selector(NEXT_SELECTOR)
            if not nxt:
                print("\nNo pagination control found — treating as a single page.")
                break
            cls = nxt.get_attribute("class") or ""
            aria = nxt.get_attribute("aria-disabled") or ""
            if "disabled" in cls or aria == "true":
                print("\nReached the last page.")
                break
            nxt.click()
            page.wait_for_load_state("networkidle")
            page.wait_for_timeout(DELAY_MS)
            page_num += 1

        ctx.close()

    write_csv(rows)
    print("Done.")


if __name__ == "__main__":
    main()
