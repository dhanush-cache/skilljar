import argparse
import sys
import logging
from playwright.sync_api import sync_playwright
from skilljar.auth import get_authenticated_context
from skilljar.courses import list_courses, view_course

# Logging setup
logger = logging.getLogger(__name__)

def setup_logging(verbose: bool):
    """Configure logging based on the verbose flag."""
    level = logging.INFO if verbose else logging.WARNING
    # Clear existing handlers if any
    for handler in logging.root.handlers[:]:
        logging.root.removeHandler(handler)
    logging.basicConfig(
        level=level,
        format="%(asctime)s - %(levelname)s - %(message)s",
        stream=sys.stderr
    )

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
    parser.add_argument("-v", "--verbose", action="store_true", help="Enable verbose logging")
    
    subparsers = parser.add_subparsers(dest="command", help="Available commands")
    
    subparsers.add_parser("list", help="List available courses")
    
    view_parser = subparsers.add_parser("view", help="View course curriculum")
    view_parser.add_argument("slug", help="Course URL slug")
    
    subparsers.add_parser("download", help="Download courses")
    
    args = parser.parse_args()
    setup_logging(args.verbose)
    
    if args.command == "list":
        list_courses()
    elif args.command == "view":
        view_course(args.slug)
    elif args.command == "download":
        download_courses()
    else:
        parser.print_help()

if __name__ == "__main__":
    main()
