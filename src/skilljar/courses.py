import logging
import json
import os
import time
from playwright.sync_api import sync_playwright
from skilljar.auth import get_authenticated_context, BASE_URL

logger = logging.getLogger(__name__)

CACHE_FILE = "courses_cache.json"
CACHE_TTL = 86400  # 1 day in seconds

def list_courses():
    """List all available courses and their URL slugs with 1-day caching."""
    # Try to load from cache
    if os.path.exists(CACHE_FILE):
        try:
            with open(CACHE_FILE, "r") as f:
                cache_data = json.load(f)
                
            timestamp = cache_data.get("timestamp", 0)
            if time.time() - timestamp < CACHE_TTL:
                logger.info("Loading courses from cache...")
                courses = cache_data.get("courses", [])
                display_courses(courses)
                return
            else:
                logger.info("Cache expired. Fetching fresh data...")
        except (json.JSONDecodeError, IOError) as e:
            logger.warning(f"Failed to read cache: {e}. Fetching fresh data...")

    # Fetch fresh data
    courses = fetch_courses()
    if courses:
        # Save to cache
        try:
            cache_data = {
                "timestamp": time.time(),
                "courses": courses
            }
            with open(CACHE_FILE, "w") as f:
                json.dump(cache_data, f, indent=4)
            logger.info(f"Saved {len(courses)} courses to cache.")
        except IOError as e:
            logger.warning(f"Failed to save cache: {e}")
        
        display_courses(courses)

def fetch_courses():
    """Scrape the course list from Skilljar."""
    logger.info("Fetching available courses...")
    courses = []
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
                logger.warning("Timeout waiting for courses to load.")
            
            course_elements = page.query_selector_all("a.coursebox-container")
            
            for element in course_elements:
                title_elem = element.query_selector(".coursebox-text")
                href = element.get_attribute("href")
                
                if title_elem and href:
                    title = title_elem.inner_text().strip()
                    if not title:
                        continue
                    
                    # Extract slug from URL
                    slug = href.rstrip("/").split("/")[-1]
                    courses.append({"title": title, "slug": slug})
            
            browser.close()
        except Exception as e:
            logger.error(f"Error fetching courses: {e}")
    
    return courses

def display_courses(courses):
    """Print the course list to the console."""
    if not courses:
        logger.info("No courses found.")
        return

    print(f"\n{'TITLE':<50} {'SLUG'}")
    print("-" * 70)
    for course in courses:
        print(f"{course['title']:<50} {course['slug']}")
    print("-" * 70)
    logger.info(f"Total: {len(courses)} courses.")
