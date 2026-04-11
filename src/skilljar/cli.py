import argparse
import sys
import logging
import os
from dotenv import load_dotenv
from playwright.sync_api import sync_playwright
from skilljar.auth import get_authenticated_context
from skilljar.courses import list_courses, view_course
from skilljar.download import download_course

# Load environment variables
load_dotenv()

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

def main():
    parser = argparse.ArgumentParser(description="SkillJar Scraper CLI")
    parser.add_argument("-v", "--verbose", action="store_true", help="Enable verbose logging")
    
    subparsers = parser.add_subparsers(dest="command", help="Available commands")
    
    list_parser = subparsers.add_parser("list", help="List available courses")
    list_parser.add_argument("-q", "--quiet", action="store_true", help="Only list course slugs")
    
    view_parser = subparsers.add_parser("view", help="View course curriculum")
    view_parser.add_argument("slug", help="Course URL slug")
    
    download_parser = subparsers.add_parser("download", help="Download course content")
    download_parser.add_argument("slug", help="Course URL slug")
    download_parser.add_argument("-o", "--output", help="Output directory (defaults to ~/Skilljar)")
    download_parser.add_argument("-n", "--dry-run", action="store_true", help="Extract URLs without downloading")
    
    args = parser.parse_args()
    setup_logging(args.verbose)
    
    if args.command == "list":
        list_courses(quiet=args.quiet)
    elif args.command == "view":
        view_course(args.slug)
    elif args.command == "download":
        download_course(args.slug, args.output, dry_run=args.dry_run)
    else:
        parser.print_help()

if __name__ == "__main__":
    main()
