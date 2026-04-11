import argparse
import sys
import logging
from playwright.sync_api import sync_playwright
from skilljar.auth import get_authenticated_context, BASE_URL

# Logging setup
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

def list_courses():
    """List all available courses and their URL slugs."""
    logger.info("Fetching available courses...")
    with sync_playwright() as playwright:
        try:
            browser, context = get_authenticated_context(playwright)
            page = context.new_page()
            
            logger.info(f"Navigating to {BASE_URL}...")
            page.goto(BASE_URL, wait_until="domcontentloaded")
            
            # Wait for course containers to be visible
            try:
                page.wait_for_selector(".coursebox-container", timeout=15000)
            except Exception:
                logger.warning("Timeout waiting for courses to load. The page might be empty or using different selectors.")
            
            course_elements = page.query_selector_all("a.coursebox-container")
            
            if not course_elements:
                logger.info("No courses found.")
                return

            print(f"\n{'TITLE':<50} {'SLUG'}")
            print("-" * 70)
            
            count = 0
            for element in course_elements:
                title_elem = element.query_selector(".coursebox-text")
                href = element.get_attribute("href")
                
                if title_elem and href:
                    title = title_elem.inner_text().strip()
                    if not title:
                        continue
                    
                    # Extract slug from URL (e.g., https://anthropic.skilljar.com/claude-101 -> claude-101)
                    slug = href.rstrip("/").split("/")[-1]
                    print(f"{title:<50} {slug}")
                    count += 1
            
            print("-" * 70)
            logger.info(f"Found {count} courses.")
            
            browser.close()
        except Exception as e:
            logger.error(f"Error listing courses: {e}")

def download_courses():
    """Download available courses (Placeholder)."""
    logger.info("Downloading available courses...")
    with sync_playwright() as playwright:
        try:
            browser, context = get_authenticated_context(playwright)
            browser.close()
        except Exception as e:
            logger.error(f"Error: {e}")

def main():
    parser = argparse.ArgumentParser(description="SkillJar Scraper CLI")
    subparsers = parser.add_subparsers(dest="command", help="Available commands")
    
    subparsers.add_parser("list", help="List available courses")
    subparsers.add_parser("download", help="Download courses")
    
    args = parser.parse_args()
    
    if args.command == "list":
        list_courses()
    elif args.command == "download":
        download_courses()
    else:
        parser.print_help()

if __name__ == "__main__":
    main()
