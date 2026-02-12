# ProCrawler

A small web crawler that started as pure curiosity…  
and slowly turned into a tool I can actually use.

---

## Origin Story

This project began as a simple question:

> "How do crawlers actually work?"

Out of curiosity, I asked ChatGPT to generate a basic crawler structure.  
From there, I started modifying, improving, breaking, fixing, and refining it until it became something I could consider **my own usable tool**.

It’s not meant to compete with Scrapy or industrial-grade crawlers —  
it’s more of a personal learning experiment that evolved into a practical recon-style utility.

---

## What It Does

ProCrawler can:

- Crawl internal links within a domain
- Respect `robots.txt`
- Extract page titles
- Extract emails
- Search for custom keywords
- Store results in:
  - SQLite database
  - JSON file
  - XML sitemap
- Use proxies
- Route traffic through Tor
- Read multiple target URLs from a file
- Output colored terminal logs

---

## Output Structure

All generated files are saved inside:

/output/
├── crawler.db
├── output.json
└── sitemap.xml

---

## Installation

Clone the repository:

```bash
git clone https://github.com/yourusername/procrawler.git
cd procrawler
```

Install dependencies:

```bash
pip install requests beautifulsoup4
```

If you want Tor support:

```bash
sudo apt install tor
```

---

## Usage
Basic crawl
```bash
python crawler.py https://example.com
```
With keyword detection:
```bash
python crawler.py https://example.com --keywords admin login password
```
Set max pages and depth:
```bash
python crawler.py https://example.com --max 100 --depth 3
```
Use a proxy:
```bash
python crawler.py https://example.com --proxy http://127.0.0.1:8080
```
Use Tor:
```bash
python crawler.py https://example.com --tor
```
Crawl multiple URLs from file:
```bash
python crawler.py -f targets.txt
```
(One URL per line)

---

## Why I Built This
Mainly to:
Understand how crawling works internally
- Learn about request handling and session management
- Practice parsing HTML with BeautifulSoup
- Explore automation and recon techniques
- Improve my Python structure and CLI argument handling

It started as an experiment.
It became a sandbox.
Now it’s a tool I can tweak and expand.

---

## Disclaimer

This project is for educational and research purposes only.
Please respect:
- robots.txt
- Terms of Service
- Local laws
Use responsibly.

---

## Contributions

This is primarily a learning project,
but suggestions, improvements, and constructive feedback are always welcome.

---

## Final Thoughts

This project is proof that curiosity + iteration can turn a generated script into something personal and useful.
Not perfect.
Not enterprise-grade.
But built, understood, and improved step by step.

And that’s the point.
