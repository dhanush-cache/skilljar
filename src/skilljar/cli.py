import argparse
import sys
import logging
from playwright.sync_api import sync_playwright
from skilljar.auth import get_authenticated_context
from skilljar.courses import list_courses

# Logging setup
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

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
