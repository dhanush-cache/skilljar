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

def view_course(slug):
    """Display the curriculum of a course in a tree structure."""
    url = f"{BASE_URL.rstrip('/')}/{slug}"
    logger.info(f"Fetching curriculum for {slug}...")
    
    with sync_playwright() as playwright:
        try:
            browser, context = get_authenticated_context(playwright)
            page = context.new_page()
            
            # Using a longer timeout and waiting for content
            page.goto(url, wait_until="domcontentloaded", timeout=30000)
            
            # Wait for curriculum list
            try:
                page.wait_for_selector(".dp-curriculum", timeout=15000)
            except Exception:
                logger.warning("Timeout waiting for curriculum. It might not be visible or formatted differently.")
            
            # Extract course title
            course_title = page.title().split("|")[0].strip()
            print(f"\n{course_title}")
            print("=" * len(course_title))
            
            curriculum_container = page.query_selector("ul.dp-curriculum, #curriculum-list")
            
            if not curriculum_container:
                logger.info("No curriculum found for this course.")
                browser.close()
                return

            # Support both ul.dp-curriculum and #curriculum-list
            items = curriculum_container.query_selector_all("li, div.lesson-section, a.lesson-modular, a.lesson-video, a.lesson-quiz, a.lesson-pdf")
            
            for item in items:
                tag_name = item.evaluate("node => node.tagName").lower()
                classes = item.get_attribute("class") or ""
                
                # Check for section
                if "section" in classes or tag_name == "h3" or item.query_selector("h3"):
                    # For #curriculum-list, section title is in h3
                    h3 = item.query_selector("h3")
                    if h3:
                        section_title = h3.inner_text().strip()
                    else:
                        section_title = item.inner_text().strip()
                    
                    if section_title:
                        print(f"\n├── {section_title}")
                
                # Check for lesson
                elif any(l_type in classes for l_type in ["lesson-modular", "lesson-video", "lesson-quiz", "lesson-pdf"]):
                    # It's a lesson
                    # For ul.dp-curriculum, title is in .lesson-wrapper
                    # For #curriculum-list, title is in .title
                    title_elem = item.query_selector(".lesson-wrapper, .title")
                    if title_elem:
                        lesson_text = title_elem.inner_text().strip()
                        lesson_title = lesson_text.split("\n")[0].strip()
                        print(f"│   └── {lesson_title}")
            
            print()
            browser.close()
        except Exception as e:
            logger.error(f"Error viewing course {slug}: {e}")
