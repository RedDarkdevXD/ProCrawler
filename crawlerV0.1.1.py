import requests, time, argparse, os, re, json, sqlite3, threading
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse, urldefrag
from urllib.robotparser import RobotFileParser
from collections import deque
from concurrent.futures import ThreadPoolExecutor
from xml.etree.ElementTree import Element, SubElement, tostring
from xml.dom import minidom

# =============================
# ANSI COLORS (no extra deps)
# =============================
class Color:
    GREEN = "\033[92m"
    RED = "\033[91m"
    YELLOW = "\033[93m"
    BLUE = "\033[94m"
    CYAN = "\033[96m"
    RESET = "\033[0m"

EMAIL_REGEX = r"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+"

visited = set()
lock = threading.Lock()

OUTPUT_DIR = "output"


# =============================
# Utility Functions
# =============================

def ensure_output_dir():
    """Create output directory if it doesn't exist"""
    if not os.path.exists(OUTPUT_DIR):
        os.makedirs(OUTPUT_DIR)


def normalize_url(url):
    """Remove fragments and trailing slash"""
    url, _ = urldefrag(url)
    return url.rstrip("/")


def is_valid_url(url, domain):
    """Filter external links and unwanted file extensions"""
    parsed = urlparse(url)

    if parsed.netloc != domain:
        return False

    blocked = (".jpg",".jpeg",".png",".gif",".svg",".pdf",".zip",
               ".rar",".exe",".tar",".gz",".mp4",".mp3")

    if parsed.path.lower().endswith(blocked):
        return False

    return True


# =============================
# Database Handling
# =============================

def init_db():
    """Initialize SQLite database"""
    conn = sqlite3.connect(os.path.join(OUTPUT_DIR, "crawler.db"))
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS pages (
            url TEXT PRIMARY KEY,
            title TEXT,
            emails TEXT
        )
    """)
    conn.commit()
    return conn


def save_to_db(conn, url, title, emails):
    """Insert page data into database"""
    c = conn.cursor()
    c.execute("INSERT OR IGNORE INTO pages VALUES (?, ?, ?)",
              (url, title, ",".join(emails)))
    conn.commit()


# =============================
# Sitemap Generator
# =============================

def generate_sitemap(urls):
    """Generate sitemap.xml from crawled URLs"""
    urlset = Element("urlset", xmlns="http://www.sitemaps.org/schemas/sitemap/0.9")

    for u in urls:
        url_tag = SubElement(urlset, "url")
        loc = SubElement(url_tag, "loc")
        loc.text = u

    xml_str = minidom.parseString(tostring(urlset)).toprettyxml(indent="  ")

    with open(os.path.join(OUTPUT_DIR, "sitemap.xml"), "w") as f:
        f.write(xml_str)


# =============================
# Main Crawl Logic
# =============================

def crawl(start_url, max_pages=50, delay=1, max_depth=2,
          keywords=None, proxy=None, tor=False):

    global visited
    visited = set()

    ensure_output_dir()

    session = requests.Session()
    session.headers.update({"User-Agent": "ProCrawler/4.0"})

    if proxy:
        session.proxies.update({"http": proxy, "https": proxy})

    if tor:
        session.proxies.update({
            "http": "socks5h://127.0.0.1:9050",
            "https": "socks5h://127.0.0.1:9050"
        })

    domain = urlparse(start_url).netloc

    # --- robots.txt handling ---
    rp = RobotFileParser()
    rp.set_url(urljoin(start_url, "/robots.txt"))
    try:
        rp.read()
        print(f"{Color.CYAN}[INFO]{Color.RESET} robots.txt loaded")
    except:
        print(f"{Color.YELLOW}[WARN]{Color.RESET} robots.txt not available")

    conn = init_db()
    queue = deque([(start_url, 0)])
    pages_data = []

    print(f"{Color.GREEN}[START]{Color.RESET} Crawling {start_url}\n")

    while queue and len(visited) < max_pages:
        current_url, depth = queue.popleft()
        current_url = normalize_url(current_url)

        if current_url in visited or depth > max_depth:
            continue

        if not rp.can_fetch("*", current_url):
            print(f"{Color.YELLOW}[ROBOTS BLOCK]{Color.RESET} {current_url}")
            continue

        with lock:
            visited.add(current_url)

        print(f"{Color.BLUE}[CRAWLING]{Color.RESET} ({depth}) {current_url}")

        try:
            response = session.get(current_url, timeout=10)
            if "text/html" not in response.headers.get("Content-Type",""):
                continue
        except Exception as e:
            print(f"{Color.RED}[ERROR]{Color.RESET} {e}")
            continue

        soup = BeautifulSoup(response.text, "html.parser")
        title = soup.title.string.strip() if soup.title else "No Title"

        text_content = soup.get_text()
        emails = list(set(re.findall(EMAIL_REGEX, text_content)))

        # --- Keyword detection ---
        if keywords:
            for word in keywords:
                if word.lower() in text_content.lower():
                    print(f"{Color.CYAN}[KEYWORD]{Color.RESET} '{word}' found in {current_url}")

        save_to_db(conn, current_url, title, emails)

        pages_data.append({
            "url": current_url,
            "title": title,
            "emails": emails
        })

        # --- Extract and queue internal links ---
        for link in soup.find_all("a", href=True):
            href = normalize_url(urljoin(current_url, link["href"]))
            if is_valid_url(href, domain) and href not in visited:
                queue.append((href, depth+1))

        time.sleep(delay)

    # =============================
    # Save Outputs
    # =============================

    with open(os.path.join(OUTPUT_DIR, "output.json"), "w") as f:
        json.dump(pages_data, f, indent=4)

    generate_sitemap(visited)
    conn.close()

    print(f"\n{Color.GREEN}[DONE]{Color.RESET} Crawl finished")
    print(f"{Color.CYAN}[OUTPUT]{Color.RESET} Files saved in ./{OUTPUT_DIR}/\n")


# =============================
# Entry Point
# =============================

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("url", nargs="?", help="Target URL")
    parser.add_argument("--max", "-m", type=int, default=50)
    parser.add_argument("--delay", "-d", type=int, default=1)
    parser.add_argument("--depth", type=int, default=2)
    parser.add_argument("-f", "--file", help="File with URLs (one per line)")
    parser.add_argument("--keywords", nargs="+")
    parser.add_argument("--proxy")
    parser.add_argument("--tor", action="store_true")

    args = parser.parse_args()

    if args.file:
        if not os.path.exists(args.file):
            print(f"{Color.RED}[ERROR]{Color.RESET} File not found")
            return

        # --- Correct line-by-line file reading ---
        with open(args.file, "r") as f:
            for line in f:
                url = line.strip()
                if url:
                    crawl(url, args.max, args.delay,
                          args.depth, args.keywords,
                          args.proxy, args.tor)
    elif args.url:
        crawl(args.url, args.max, args.delay,
              args.depth, args.keywords,
              args.proxy, args.tor)
    else:
        print(f"{Color.RED}[ERROR]{Color.RESET} You must provide a URL or a file")


if __name__ == "__main__":
    main()
