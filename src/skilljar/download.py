import logging
import os
import re
import subprocess
from playwright.sync_api import sync_playwright
from skilljar.auth import get_authenticated_context, BASE_URL

logger = logging.getLogger(__name__)

def sanitize_filename(name):
    """Sanitize string for use as a filename."""
    return re.sub(r'[\\/*?:"<>|]', "", name).strip()

def download_video(url, output_path):
    """Download video using yt-dlp."""
    logger.info(f"Downloading video to {output_path}...")
    try:
        command = [
            "yt-dlp",
            "-o", f"{output_path}.%(ext)s",
            url
        ]
        subprocess.run(command, check=True)
        return True
    except subprocess.CalledProcessError as e:
        logger.error(f"Error downloading video with yt-dlp: {e}")
        return False

def extract_video_links(page):
    """Extract video links from a lesson page (YouTube or JWPlayer)."""
    video_links = []
    
    # Check for YouTube iframe
    youtube_iframes = page.query_selector_all('iframe[src*="youtube.com"], iframe[src*="youtu.be"]')
    for iframe in youtube_iframes:
        src = iframe.get_attribute("src")
        if src:
            # Extract video ID or use full URL
            video_links.append(src)
    
    # Check for JWPlayer
    is_jwplayer = page.evaluate("() => typeof jwplayer === 'function'")
    if is_jwplayer:
        try:
            jw_link = page.evaluate("() => jwplayer().getPlaylist()[0].file")
            if jw_link:
                video_links.append(jw_link)
        except Exception as e:
            logger.debug(f"Failed to extract JWPlayer link: {e}")

    return video_links

def download_course(slug, output_dir=None):
    """Download all videos from a course."""
    if not output_dir:
        output_dir = os.getenv("DOWNLOAD_DIR", os.path.expanduser("~/Skilljar"))
    
    url = f"{BASE_URL.rstrip('/')}/{slug}"
    logger.info(f"Starting download for course: {slug}")
    
    with sync_playwright() as playwright:
        try:
            browser, context = get_authenticated_context(playwright)
            page = context.new_page()
            
            logger.info(f"Navigating to course page: {url}")
            page.goto(url, wait_until="domcontentloaded")
            
            try:
                page.wait_for_selector(".dp-curriculum, #curriculum-list", timeout=15000)
            except Exception:
                logger.error("Curriculum not found. Cannot proceed with download.")
                return

            course_title = sanitize_filename(page.title().split("|")[0].strip())
            course_path = os.path.join(output_dir, course_title)
            os.makedirs(course_path, exist_ok=True)
            
            curriculum_container = page.query_selector(".dp-curriculum, #curriculum-list")
            if not curriculum_container:
                # Try to enroll
                enroll_btn = page.query_selector(".clp__enroll-btn, a:has-text('Enroll'), button:has-text('Enroll'), a:has-text('Register')")
                if enroll_btn:
                    logger.info(f"Course curriculum not visible. Attempting to enroll in {slug}...")
                    enroll_btn.click()
                    page.wait_for_timeout(5000)
                    curriculum_container = page.query_selector(".dp-curriculum, #curriculum-list")
            
            if not curriculum_container:
                logger.error("Curriculum container not found.")
                return

            items = curriculum_container.query_selector_all("li, div.lesson-section, a.lesson-modular, a.lesson-video, a.lesson-quiz, a.lesson-pdf")
            
            # Map course structure
            structure = []
            current_section = None
            section_index = 0
            
            for item in items:
                tag_name = item.evaluate("node => node.tagName").lower()
                classes = item.get_attribute("class") or ""
                
                # Check for section
                if "section" in classes or tag_name == "h3" or item.query_selector("h3"):
                    section_index += 1
                    # Try to find title in h3 first (for #curriculum-list)
                    h3 = item.query_selector("h3")
                    if h3:
                        section_title = sanitize_filename(h3.inner_text().strip())
                    else:
                        section_title = sanitize_filename(item.inner_text().strip())
                    
                    if section_title:
                        current_section = {
                            "index": section_index,
                            "title": section_title,
                            "lessons": []
                        }
                        structure.append(current_section)
                
                # Check for lesson
                elif any(l_type in classes for l_type in ["lesson-modular", "lesson-video", "lesson-quiz", "lesson-pdf"]):
                    if not current_section:
                        section_index += 1
                        current_section = {"index": section_index, "title": "Introduction", "lessons": []}
                        structure.append(current_section)
                    
                    # Try both potential title containers
                    title_elem = item.query_selector(".lesson-wrapper, .title")
                    if title_elem:
                        lesson_text = title_elem.inner_text().strip()
                        lesson_title = sanitize_filename(lesson_text.split("\n")[0].strip())
                        
                        # Get lesson URL
                        href = item.get_attribute("data-url") or item.get_attribute("href")
                        if not href:
                            link_elem = item.query_selector("a")
                            if link_elem:
                                href = link_elem.get_attribute("href")
                        
                        if href:
                            if not href.startswith("http"):
                                href = f"{BASE_URL.rstrip('/')}{href}"
                            
                            current_section["lessons"].append({
                                "title": lesson_title,
                                "url": href
                            })

            # Process downloads
            for sec_idx, section in enumerate(structure, 1):
                section_dir_name = f"{sec_idx:02d}. {section['title']}"
                section_path = os.path.join(course_path, section_dir_name)
                os.makedirs(section_path, exist_ok=True)
                
                for les_idx, lesson in enumerate(section["lessons"], 1):
                    logger.info(f"Processing lesson: {lesson['title']}")
                    
                    # Construct base filename to check if already exists
                    if len(section["lessons"]) > 1:
                        filename_prefix = f"{les_idx:02d}."
                    else:
                        filename_prefix = f"{les_idx:02d}."
                    
                    # We check if any file starting with this index exists to skip
                    existing_files = [f for f in os.listdir(section_path) if f.startswith(f"{les_idx:02d}.")]
                    if existing_files:
                        logger.info(f"Skipping lesson {lesson['title']} - already downloaded.")
                        continue

                    page.goto(lesson["url"], wait_until="domcontentloaded")
                    # Wait for video components to load
                    page.wait_for_timeout(5000)
                    
                    video_links = extract_video_links(page)
                    
                    if not video_links:
                        logger.warning(f"No video found in lesson: {lesson['title']}")
                        continue
                    
                    for v_idx, video_url in enumerate(video_links, 1):
                        if len(video_links) > 1:
                            filename = f"{les_idx:02d}.{v_idx} {lesson['title']}"
                        else:
                            filename = f"{les_idx:02d}. {lesson['title']}"
                        
                        output_path = os.path.join(section_path, filename)
                        
                        # Skip if already exists (basic check, yt-dlp also handles this but we can avoid the call)
                        # We don't know the extension yet, so we just let yt-dlp handle it if we want to be thorough
                        # or we check for common extensions
                        download_video(video_url, output_path)

            logger.info(f"Download completed for course: {course_title}")
            browser.close()
        except Exception as e:
            logger.error(f"Error during download: {e}")

