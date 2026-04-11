# SkillJar Scraper - Instructional Context

This project is a CLI tool designed to scrape and download course content from [Anthropic's SkillJar](https://anthropic.skilljar.com/).

## Project Overview

- **Purpose:** Automate the listing and downloading of courses, preserving the course's organizational structure.
- **Main Technologies:**
    - **Python 3.11+:** The core language.
    - **Playwright:** Used for web scraping and handling dynamic content on the SkillJar platform.
    - **yt-dlp:** Used for robust downloading of video content.
    - **uv:** Used for dependency management and environment isolation.

## Building and Running

### Environment Setup

The project uses `uv` for dependency management. To set up the development environment:

```bash
# Install dependencies and create a virtual environment
uv sync
```

### Key Commands

The tool is executed via `main.py`.

- **List available courses:**
  ```bash
  python main.py list
  ```
- **Download courses:**
  ```bash
  python main.py download
  ```

## Development Conventions

- **CLI Structure:** The project follows a simple command-based CLI architecture.
- **Scraping Strategy:** Playwright should be used to navigate the course catalog and individual course pages.
- **Download Organization:** When downloading, the tool must create a directory structure that reflects the course's modules and lessons.
- **Dependency Management:** All new dependencies should be added via `uv add <package>` to keep `pyproject.toml` and `uv.lock` in sync.
- **Error Handling:** Ensure robust error handling for network requests and file system operations, especially during large downloads.
- **Commit Messages:** Follow the [Conventional Commits](https://www.conventionalcommits.org/) specification (e.g., `feat:`, `fix:`, `docs:`). Use an optional body only when additional context is strictly required.
