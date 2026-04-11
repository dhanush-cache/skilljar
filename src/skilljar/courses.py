import logging
import json
import os
import time
from playwright.sync_api import sync_playwright
from skilljar.auth import get_authenticated_context, BASE_URL

logger = logging.getLogger(__name__)

COURSES_CACHE_FILE = "courses_cache.json"
CURRICULUM_CACHE_FILE = "curriculum_cache.json"
CACHE_TTL = 86400  # 1 day in seconds

def list_courses(quiet=False):
    """List all available courses and their URL slugs with 1-day caching."""
    # Try to load from cache
    if os.path.exists(COURSES_CACHE_FILE):
        try:
            with open(COURSES_CACHE_FILE, "r") as f:
                cache_data = json.load(f)
                
            timestamp = cache_data.get("timestamp", 0)
            if time.time() - timestamp < CACHE_TTL:
                if not quiet:
                    logger.info("Loading courses from cache...")
                courses = cache_data.get("courses", [])
                display_courses(courses, quiet=quiet)
                return
            else:
                if not quiet:
                    logger.info("Cache expired. Fetching fresh data...")
        except (json.JSONDecodeError, IOError) as e:
            if not quiet:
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
            with open(COURSES_CACHE_FILE, "w") as f:
                json.dump(cache_data, f, indent=4)
            if not quiet:
                logger.info(f"Saved {len(courses)} courses to cache.")
        except IOError as e:
            if not quiet:
                logger.warning(f"Failed to save cache: {e}")
        
        display_courses(courses, quiet=quiet)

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

def display_courses(courses, quiet=False):
    """Print the course list to the console."""
    if not courses:
        if not quiet:
            logger.info("No courses found.")
        return

    if quiet:
        for course in courses:
            print(course['slug'])
    else:
        print(f"\n{'TITLE':<50} {'SLUG'}")
        print("-" * 70)
        for course in courses:
            print(f"{course['title']:<50} {course['slug']}")
        print("-" * 70)
        logger.info(f"Total: {len(courses)} courses.")

def view_course(slug):
    """Display the curriculum of a course with 1-day caching."""
    # Try to load from cache
    curriculum_cache = {}
    if os.path.exists(CURRICULUM_CACHE_FILE):
        try:
            with open(CURRICULUM_CACHE_FILE, "r") as f:
                curriculum_cache = json.load(f)
        except (json.JSONDecodeError, IOError) as e:
            logger.warning(f"Failed to read curriculum cache: {e}")

    cached_item = curriculum_cache.get(slug)
    if cached_item:
        timestamp = cached_item.get("timestamp", 0)
        if time.time() - timestamp < CACHE_TTL:
            logger.info(f"Loading curriculum for {slug} from cache...")
            display_curriculum(cached_item.get("course_title", ""), cached_item.get("sections", []))
            return
        else:
            logger.info(f"Cache expired for {slug}. Fetching fresh curriculum...")

    # Fetch fresh data
    curriculum_data = fetch_curriculum(slug)
    if curriculum_data:
        # Save to cache
        try:
            curriculum_cache[slug] = {
                "timestamp": time.time(),
                "course_title": curriculum_data["course_title"],
                "sections": curriculum_data["sections"]
            }
            with open(CURRICULUM_CACHE_FILE, "w") as f:
                json.dump(curriculum_cache, f, indent=4)
            logger.info(f"Saved curriculum for {slug} to cache.")
        except IOError as e:
            logger.warning(f"Failed to save curriculum cache: {e}")
        
        display_curriculum(curriculum_data["course_title"], curriculum_data["sections"])

def fetch_curriculum(slug):
    """Scrape the curriculum of a course from Skilljar."""
    url = f"{BASE_URL.rstrip('/')}/{slug}"
    logger.info(f"Fetching curriculum for {slug}...")
    
    curriculum_data = {
        "course_title": "",
        "sections": []
    }
    
    with sync_playwright() as playwright:
        try:
            browser, context = get_authenticated_context(playwright)
            page = context.new_page()
            
            page.goto(url, wait_until="domcontentloaded", timeout=30000)
            
            try:
                page.wait_for_selector(".dp-curriculum, #curriculum-list", timeout=15000)
            except Exception:
                logger.warning("Timeout waiting for curriculum content.")
            
            curriculum_data["course_title"] = page.title().split("|")[0].strip()
            curriculum_container = page.query_selector("ul.dp-curriculum, #curriculum-list")

            if not curriculum_container:
                # Try to enroll if an enroll button is present
                enroll_btn = page.query_selector(".clp__enroll-btn, a:has-text('Enroll'), button:has-text('Enroll'), a:has-text('Register')")
                if enroll_btn:
                    logger.info(f"Course curriculum not visible. Attempting to enroll in {slug}...")
                    enroll_btn.click()
                    page.wait_for_timeout(5000)
                    # Re-check for curriculum
                    curriculum_container = page.query_selector("ul.dp-curriculum, #curriculum-list")

            if not curriculum_container:
                logger.info("No curriculum found for this course.")
                browser.close()
                return None


            items = curriculum_container.query_selector_all("li, div.lesson-section, a.lesson-modular, a.lesson-video, a.lesson-quiz, a.lesson-pdf")
            
            current_section = None
            for item in items:
                tag_name = item.evaluate("node => node.tagName").lower()
                classes = item.get_attribute("class") or ""
                
                # Check for section
                if "section" in classes or tag_name == "h3" or item.query_selector("h3"):
                    h3 = item.query_selector("h3")
                    section_title = h3.inner_text().strip() if h3 else item.inner_text().strip()
                    
                    if section_title:
                        current_section = {"title": section_title, "lessons": []}
                        curriculum_data["sections"].append(current_section)
                
                # Check for lesson
                elif any(l_type in classes for l_type in ["lesson-modular", "lesson-video", "lesson-quiz", "lesson-pdf"]):
                    if not current_section:
                        current_section = {"title": "Introduction", "lessons": []}
                        curriculum_data["sections"].append(current_section)
                        
                    title_elem = item.query_selector(".lesson-wrapper, .title")
                    if title_elem:
                        lesson_text = title_elem.inner_text().strip()
                        lesson_title = lesson_text.split("\n")[0].strip()
                        current_section["lessons"].append(lesson_title)
            
            browser.close()
            return curriculum_data
        except Exception as e:
            logger.error(f"Error fetching curriculum for {slug}: {e}")
            return None

def display_curriculum(course_title, sections):
    """Print the course curriculum in a tree structure."""
    print(f"\n{course_title}")
    print("=" * len(course_title))
    
    for section in sections:
        print(f"\n├── {section['title']}")
        for lesson in section['lessons']:
            print(f"│   └── {lesson}")
    print()
