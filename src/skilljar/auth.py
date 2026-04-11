import os
import json
import logging
from pathlib import os as path_os, Path
from playwright.sync_api import sync_playwright
from dotenv import load_dotenv

load_dotenv()

# Logging setup
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

# Constants
BASE_URL = "https://anthropic.skilljar.com/"
LOGIN_URL = f"{BASE_URL}auth/login"
STORAGE_STATE_PATH = Path("storage_state.json")

def perform_login(browser, email, password):
    """Perform login and return the context."""
    context = browser.new_context()
    page = context.new_page()
    
    logger.info(f"Navigating to {LOGIN_URL}...")
    page.goto(LOGIN_URL)
    
    # Wait for the login form to be loaded (it might be on a different domain after redirect)
    page.wait_for_selector('input[name="login"]')
    
    # Fill in the login form
    page.fill('input[name="login"]', email)
    page.fill('input[name="password"]', password)
    page.click('button[id="button-sign-in"]')
    
    # Wait for navigation after login
    try:
        page.wait_for_load_state("load", timeout=30000)
    except Exception:
        logger.warning("Timeout waiting for 'load' state, continuing...")
    
    # Check if login was successful
    # If we are still on the accounts.skilljar.com domain, login failed
    if "accounts.skilljar.com" in page.url:
        # Check for error messages on the page
        error_msg = page.query_selector(".alert-box.error, .error-message, .alert.alert-danger")
        if error_msg:
            logger.error(f"Login failed: {error_msg.inner_text().strip()}")
        else:
            logger.error(f"Login failed. Still on login page: {page.url}")
        context.close()
        return None
    
    logger.info("Login successful!")
    
    # Save the session state
    context.storage_state(path=STORAGE_STATE_PATH)
    logger.info(f"Session state saved to {STORAGE_STATE_PATH}")
    
    return context

def get_authenticated_context(playwright, headless=True):
    """
    Get an authenticated Playwright context, either by loading an existing
    session or by performing a new login.
    """
    browser = playwright.chromium.launch(headless=headless)
    
    if STORAGE_STATE_PATH.exists():
        logger.info(f"Loading session from {STORAGE_STATE_PATH}...")
        context = browser.new_context(storage_state=STORAGE_STATE_PATH)
        
        # Verify if the session is still valid
        page = context.new_page()
        try:
            # Use domcontentloaded for session verification to avoid networkidle timeouts
            page.goto(BASE_URL, wait_until="domcontentloaded", timeout=30000)
            
            # If the page still shows "Sign In", the session has expired
            # We also check for elements that should be present for a logged-in user
            if "Sign In" in page.content() and ".coursebox-container" not in page.content():
                logger.warning("Session expired or invalid. Logging in again...")
                context.close()
            else:
                logger.info("Session is still valid.")
                return browser, context
        except Exception as e:
            logger.warning(f"Error verifying session: {e}. Attempting new login...")
            context.close()

    # If no session or session expired, perform login
    email = os.getenv("SKILLJAR_EMAIL")
    password = os.getenv("SKILLJAR_PASSWORD")
    
    if not email or not password:
        logger.error("SKILLJAR_EMAIL and SKILLJAR_PASSWORD must be set in .env")
        browser.close()
        raise ValueError("Missing credentials")
    
    context = perform_login(browser, email, password)
    if not context:
        browser.close()
        raise Exception("Login failed")
        
    return browser, context

if __name__ == "__main__":
    with sync_playwright() as playwright:
        try:
            browser, context = get_authenticated_context(playwright, headless=False)
            logger.info("Successfully authenticated.")
            browser.close()
        except Exception as e:
            logger.error(f"Authentication error: {e}")
