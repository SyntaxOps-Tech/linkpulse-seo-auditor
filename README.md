# LinkPulse Free CLI — Single-Page Broken Link & Redirect Auditor

A lightweight, zero-API Python CLI tool by **SyntaxOps** that audits all outgoing links on any single webpage for broken HTTP statuses (`404`, `5xx`), network/SSL errors, and multi-hop redirect chains (`301 -> 302 -> 200`).

---

## Features (Free Edition)

- **Single-URL Outgoing Link Audit:** Extracts and checks every unique `<a href>` link on a target page (internal and external).
- **Full Redirect Chain Tracking:** Traces each hop (`301`, `302`, `307`, `308`) to reveal redirect chains, redirect loops, and final destinations.
- **Response Timing:** Measures HTTP response latency (ms) per link.
- **Anchor Text Attribution:** Shows exact anchor text or image `alt` label for every broken link.
- **Optional CSV Export:** Save results directly to a clean `.csv` file with `--csv`.
- **Zero External APIs:** Runs 100% locally — works on live sites, staging servers, and `localhost`.

---

## Quick Start

### Windows
Double-click `run.bat`, or run from Command Prompt / PowerShell:
```bat
run.bat https://example.com
```

### macOS / Linux
```bash
chmod +x run.sh
./run.sh https://example.com
```

### Manual Python Setup
```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
python -m pip install -r requirements.txt
python linkpulse_cli.py https://example.com
```

---

## CLI Options

```text
usage: linkpulse_cli.py [-h] [--csv FILE] [--timeout TIMEOUT] [--delay DELAY]
                        [--internal-only] [--insecure] [--no-color]
                        [--fail-on-broken]
                        [url]
```

| Flag 			| Description 								| Default  |
| :--- 			| :--- 									| :--- 	   |
| `url` 		| Target webpage URL to audit (prompted interactively if omitted) 	| — 	   |
| `--csv FILE` 		| Export link check results to a CSV file 				| Disabled |
| `--timeout SEC` 	| Request timeout per URL in seconds 					| `10.0`   |
| `--delay SEC` 	| Polite delay between link checks 					| `0.05`   |
| `--internal-only` 	| Check only same-domain internal links 				| `False`  |
| `--insecure` 		| Skip SSL certificate verification (for local staging) 		| `False`  |
| `--no-color` 		| Disable ANSI terminal colors 						| `False`  |
| `--fail-on-broken` 	| Exit with code `2` if any broken link or error is found 		| `False`  |

### Example: Export Broken Links & Redirects to CSV
```bash
python linkpulse_cli.py https://example.com --csv audit_results.csv --timeout 15
```

---

## Free vs. LinkPulse Pro

Need to audit entire client websites and deliver branded reports? Compare **LinkPulse Free** with **LinkPulse Pro ($29 one-time)**:

| Capability 					  | LinkPulse Free (CLI)| LinkPulse Pro (Desktop App) 	|
| :--- 						  | :---: 		| :---:   			|
| Single-page outgoing link & redirect audit 	  | Yes 		| Yes     			|
| Full-site concurrent crawler 			  | — 			| **Yes** 			|
| (hundreds/thousands of URLs) 			  | 			|	  			|
| `sitemap.xml` & sitemap index auto-discovery 	  | — 			| **Yes** 			|
| Full On-Page SEO audit (Title, 		  | — 			| **Yes** 			|
| Meta Description, H1, Alt tags, Canonicals) 	  | 			|	  			|
| Duplicate Title & Meta Description detection 	  | — 			| **Yes** 			|
| White-Label Executive HTML Report 		  | — 			| **Yes** 			|
| (custom agency logo, brand color, PDF-ready) 	  | 			|	  			|
| Formatted Multi-Tab Excel Workbook (`openpyxl`) | — 			| **Yes** 			|
| Modern CustomTkinter Desktop GUI + 		  | — 			| **Yes** 			|
| live progress & path exclusions 		  | — 			|	  			|



---
---
---


## 🎥 Live Demo

See **LinkPulse SEO Auditor** in action crawling a site and generating reports locally:

[![Watch the Demo](https://img.youtube.com/vi/-n7UJto-b9g/maxresdefault.jpg)](https://youtu.be/-n7UJto-b9g)

👉 **[Watch the full walkthrough on YouTube](https://youtu.be/-n7UJto-b9g)**

---

## 🚀 Upgrade to LinkPulse SEO Auditor Pro

Need unlimited crawling depth, multi-format export (HTML/Excel), and batch domain auditing without rate limits? Get the standalone Pro version with lifetime local access:

* 🛒 **[Get it on Gumroad](https://syntaxops.gumroad.com/l/bxkmr)**
* ☕ **[Get it on Ko-fi](https://ko-fi.com/s/19e58db4f1)**

### Free (CLI) vs. Pro (GUI + Full Reporting)

| 		Feature 		| Free Version 	| Pro Version 	|
|					| (This Repo) 	|		|
| 		:--- 			| 	:---: 	| 	:---: 	|
| Local Broken Link & Status Check 	| 	✅ 	| 	✅ 	|
| Desktop Interface (CustomTkinter GUI) | 	❌ 	| 	✅ 	|
| Unlimited Page Crawl Depth 		| 	❌ 	| 	✅ 	|
| Exportable HTML & Excel (`.xlsx`) 	| 	❌ 	| 	✅ 	|
| Reports 				|		|		|
| Priority Updates & Commercial Use 	| 	❌ 	| 	✅ 	|



---
