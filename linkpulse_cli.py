#!/usr/bin/env python3
"""
LinkPulse Free CLI — Single-Page Broken Link & Redirect Checker
===============================================================
Open-source single-URL auditor by SyntaxOps.
Audits all outgoing links on a single webpage for HTTP errors (4xx/5xx),
network failures, and multi-hop redirect chains.

Upgrade to LinkPulse Pro for full-site concurrent crawling, sitemap.xml
discovery, complete On-Page SEO audits, white-label HTML reports, and
multi-tab Excel workbooks.
"""

from __future__ import annotations

import argparse
import csv
import os
import sys
import time
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple
from urllib.parse import urldefrag, urljoin, urlparse

import requests
from bs4 import BeautifulSoup

DEFAULT_USER_AGENT = (
    "Mozilla/5.0 (compatible; LinkPulseFree/1.0; +https://github.com/syntaxops)"
)
MAX_REDIRECTS = 10
SKIP_SCHEMES = ("mailto:", "tel:", "javascript:", "data:", "sms:", "irc:")


@dataclass
class LinkCheckResult:
    """Result of checking a single outgoing link."""

    source_url: str
    target_url: str
    anchor_text: str
    link_type: str  # "Internal" or "External"
    initial_status: Optional[int] = None
    final_status: Optional[int] = None
    redirect_hops: int = 0
    redirect_chain: List[Tuple[int, str]] = field(default_factory=list)
    final_url: str = ""
    response_time_ms: float = 0.0
    category: str = "OK"  # OK, REDIRECT, BROKEN, ERROR
    error: str = ""

    @property
    def chain_summary(self) -> str:
        if not self.redirect_chain:
            return str(self.final_status or "ERR")
        codes = " -> ".join(str(code) for code, _ in self.redirect_chain)
        return codes


def enable_windows_ansi() -> bool:
    """Enable ANSI escape codes on Windows 10+ consoles if available."""
    if os.name != "nt":
        return sys.stdout.isatty()
    try:
        import ctypes

        kernel32 = ctypes.windll.kernel32  # type: ignore[attr-defined]
        handle = kernel32.GetStdHandle(-11)
        mode = ctypes.c_ulong()
        if kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
            kernel32.SetConsoleMode(handle, mode.value | 0x0004)
            return True
    except Exception:
        pass
    return False


class Colors:
    def __init__(self, enabled: bool) -> None:
        self.enabled = enabled

    def wrap(self, code: str, text: str) -> str:
        if not self.enabled:
            return text
        return f"\033[{code}m{text}\033[0m"

    def green(self, text: str) -> str:
        return self.wrap("32", text)

    def yellow(self, text: str) -> str:
        return self.wrap("33", text)

    def red(self, text: str) -> str:
        return self.wrap("31", text)

    def cyan(self, text: str) -> str:
        return self.wrap("36", text)

    def bold(self, text: str) -> str:
        return self.wrap("1", text)

    def dim(self, text: str) -> str:
        return self.wrap("2", text)


def normalize_input_url(raw_url: str) -> str:
    """Ensure the provided URL has a valid HTTP/HTTPS scheme."""
    url = raw_url.strip()
    if not url:
        raise ValueError("URL cannot be empty.")
    if not url.startswith(("http://", "https://")):
        url = "https://" + url
    parsed = urlparse(url)
    if not parsed.netloc:
        raise ValueError(f"Invalid URL: '{raw_url}'")
    return url


def check_url_with_redirects(
    session: requests.Session,
    url: str,
    timeout: float,
    max_redirects: int = MAX_REDIRECTS,
) -> Tuple[Optional[int], Optional[int], List[Tuple[int, str]], str, float, str]:
    """
    Fetch a URL while manually tracking every redirect hop.

    Returns:
        (initial_status, final_status, chain, final_url, elapsed_ms, error_msg)
    """
    current_url = url
    chain: List[Tuple[int, str]] = []
    seen_urls = set()
    start = time.perf_counter()

    for _ in range(max_redirects + 1):
        if current_url in seen_urls:
            elapsed_ms = (time.perf_counter() - start) * 1000
            initial = chain[0][0] if chain else None
            return initial, None, chain, current_url, elapsed_ms, "Redirect loop detected"
        seen_urls.add(current_url)

        try:
            resp = session.get(
                current_url,
                allow_redirects=False,
                timeout=timeout,
                stream=True,
            )
            status = resp.status_code
            chain.append((status, current_url))
            location = resp.headers.get("Location")
            resp.close()

            if status in (301, 302, 303, 307, 308) and location:
                next_url, _ = urldefrag(urljoin(current_url, location.strip()))
                current_url = next_url
                continue

            elapsed_ms = (time.perf_counter() - start) * 1000
            initial = chain[0][0] if chain else status
            return initial, status, chain, current_url, elapsed_ms, ""

        except requests.exceptions.Timeout:
            elapsed_ms = (time.perf_counter() - start) * 1000
            initial = chain[0][0] if chain else None
            return initial, None, chain, current_url, elapsed_ms, f"Timeout after {timeout:.1f}s"
        except requests.exceptions.SSLError as exc:
            elapsed_ms = (time.perf_counter() - start) * 1000
            initial = chain[0][0] if chain else None
            return initial, None, chain, current_url, elapsed_ms, f"SSL error: {exc}"
        except requests.exceptions.RequestException as exc:
            elapsed_ms = (time.perf_counter() - start) * 1000
            initial = chain[0][0] if chain else None
            return initial, None, chain, current_url, elapsed_ms, f"Request failed: {exc}"

    elapsed_ms = (time.perf_counter() - start) * 1000
    initial = chain[0][0] if chain else None
    return initial, None, chain, current_url, elapsed_ms, f"Exceeded {max_redirects} redirects"


def extract_links(page_url: str, html: str, internal_only: bool = False) -> List[Tuple[str, str, str]]:
    """
    Extract unique outgoing links from a single HTML document.

    Returns list of tuples: (target_url, anchor_text, link_type)
    """
    soup = BeautifulSoup(html, "html.parser")
    base_tag = soup.find("base", href=True)
    effective_base = urljoin(page_url, base_tag["href"].strip()) if base_tag else page_url
    source_host = urlparse(page_url).netloc.lower()

    discovered: Dict[str, Tuple[str, str]] = {}

    for tag in soup.find_all("a", href=True):
        raw_href = tag.get("href", "").strip()
        if not raw_href or raw_href.startswith("#"):
            continue
        if raw_href.lower().startswith(SKIP_SCHEMES):
            continue

        resolved, _ = urldefrag(urljoin(effective_base, raw_href))
        parsed = urlparse(resolved)
        if parsed.scheme not in ("http", "https") or not parsed.netloc:
            continue

        target_host = parsed.netloc.lower()
        link_type = "Internal" if target_host == source_host else "External"
        if internal_only and link_type != "Internal":
            continue

        anchor = " ".join(tag.get_text(" ", strip=True).split())
        if not anchor:
            img = tag.find("img")
            if img and img.get("alt"):
                anchor = f"[Image: {img.get('alt', '').strip()}]"
            else:
                anchor = "[No Anchor Text]"

        if resolved not in discovered:
            discovered[resolved] = (anchor[:120], link_type)

    return [(url, info[0], info[1]) for url, info in discovered.items()]


def classify_result(
    initial_status: Optional[int],
    final_status: Optional[int],
    chain: List[Tuple[int, str]],
    error: str,
) -> str:
    if error or final_status is None:
        return "ERROR"
    if final_status >= 400:
        return "BROKEN"
    if len(chain) > 1 or (initial_status is not None and 300 <= initial_status < 400):
        return "REDIRECT"
    if 200 <= final_status < 300:
        return "OK"
    return "ERROR"


def audit_single_page(
    target_url: str,
    timeout: float = 10.0,
    delay: float = 0.05,
    internal_only: bool = False,
    verify_ssl: bool = True,
    colors: Optional[Colors] = None,
) -> Tuple[List[Tuple[int, str]], str, List[LinkCheckResult]]:
    """Audit the target URL and all outgoing links found on that single page."""
    c = colors or Colors(False)
    session = requests.Session()
    session.headers.update({"User-Agent": DEFAULT_USER_AGENT})
    session.verify = verify_ssl

    print(c.cyan(f"\n[*] Fetching page: {target_url}"))

    # First check the target URL itself (tracking redirects if any)
    init_code, final_code, page_chain, final_page_url, page_ms, page_err = (
        check_url_with_redirects(session, target_url, timeout=timeout)
    )
    if page_err or final_code is None:
        raise RuntimeError(f"Could not load target URL ({target_url}): {page_err}")

    if len(page_chain) > 1:
        hops_str = " -> ".join(f"{code} ({u})" for code, u in page_chain)
        print(c.yellow(f"[!] Target URL redirected: {hops_str}"))

    if final_code >= 400:
        raise RuntimeError(
            f"Target URL returned HTTP {final_code} ({final_page_url}). Cannot audit links."
        )

    # Fetch HTML body of final page URL
    resp = session.get(final_page_url, timeout=timeout)
    content_type = resp.headers.get("Content-Type", "").lower()
    if "html" not in content_type and "xml" not in content_type:
        raise RuntimeError(
            f"Target URL is not an HTML page (Content-Type: {content_type or 'unknown'})."
        )

    links = extract_links(final_page_url, resp.text, internal_only=internal_only)
    print(
        c.bold(
            f"[+] Page loaded (HTTP {final_code} in {page_ms:.0f} ms). "
            f"Found {len(links)} unique outgoing link(s)."
        )
    )

    results: List[LinkCheckResult] = []
    total = len(links)
    for idx, (link_url, anchor, link_type) in enumerate(links, start=1):
        if delay > 0 and idx > 1:
            time.sleep(delay)

        init_s, final_s, chain, end_url, elapsed_ms, err = check_url_with_redirects(
            session, link_url, timeout=timeout
        )
        category = classify_result(init_s, final_s, chain, err)
        hops = max(0, len(chain) - 1) if chain else 0

        res = LinkCheckResult(
            source_url=final_page_url,
            target_url=link_url,
            anchor_text=anchor,
            link_type=link_type,
            initial_status=init_s,
            final_status=final_s,
            redirect_hops=hops,
            redirect_chain=chain,
            final_url=end_url,
            response_time_ms=round(elapsed_ms, 1),
            category=category,
            error=err,
        )
        results.append(res)

        status_label = res.chain_summary if not err else f"ERR ({err[:40]})"
        if category == "OK":
            tag = c.green(f"[OK {status_label}]")
        elif category == "REDIRECT":
            tag = c.yellow(f"[REDIRECT {status_label}]")
        else:
            tag = c.red(f"[{category} {status_label}]")

        print(f"  ({idx}/{total}) {tag} {link_url}")

    return page_chain, final_page_url, results


def export_csv(results: List[LinkCheckResult], csv_path: str) -> None:
    """Export single-page audit results to a flat CSV file."""
    fieldnames = [
        "source_url",
        "target_url",
        "link_type",
        "anchor_text",
        "category",
        "initial_status",
        "final_status",
        "redirect_hops",
        "redirect_chain",
        "final_url",
        "response_time_ms",
        "error",
    ]
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for r in results:
            writer.writerow(
                {
                    "source_url": r.source_url,
                    "target_url": r.target_url,
                    "link_type": r.link_type,
                    "anchor_text": r.anchor_text,
                    "category": r.category,
                    "initial_status": r.initial_status if r.initial_status is not None else "",
                    "final_status": r.final_status if r.final_status is not None else "",
                    "redirect_hops": r.redirect_hops,
                    "redirect_chain": r.chain_summary,
                    "final_url": r.final_url,
                    "response_time_ms": r.response_time_ms,
                    "error": r.error,
                }
            )


def print_summary(results: List[LinkCheckResult], colors: Colors) -> None:
    """Print an actionable audit summary to stdout."""
    total = len(results)
    ok_count = sum(1 for r in results if r.category == "OK")
    redir_count = sum(1 for r in results if r.category == "REDIRECT")
    broken_list = [r for r in results if r.category in ("BROKEN", "ERROR")]
    redir_list = [r for r in results if r.category == "REDIRECT"]

    print("\n" + "=" * 72)
    print(colors.bold("LINKPULSE FREE AUDIT SUMMARY"))
    print("=" * 72)
    print(f"  Total Unique Links Checked : {total}")
    print(f"  {colors.green('Healthy (2xx)')}              : {ok_count}")
    print(f"  {colors.yellow('Redirects (3xx)')}            : {redir_count}")
    print(f"  {colors.red('Broken / Errors')}            : {len(broken_list)}")

    if broken_list:
        print("\n" + colors.red("--- BROKEN LINKS & ERRORS ---"))
        for r in broken_list:
            detail = f"HTTP {r.final_status}" if r.final_status else r.error
            print(f"  • [{detail}] {r.target_url}")
            print(f"    Anchor: \"{r.anchor_text}\" ({r.link_type})")

    if redir_list:
        print("\n" + colors.yellow("--- REDIRECT CHAINS ---"))
        for r in redir_list:
            print(f"  • [{r.chain_summary}] {r.target_url}")
            print(f"    -> Final: {r.final_url}")

    print("\n" + colors.dim("-" * 72))
    print(
        colors.cyan("Need full-site crawling, sitemap.xml discovery, On-Page SEO audits,")
    )
    print(
        colors.cyan(
            "and White-Label HTML + Excel reports? Check out LinkPulse Pro by SyntaxOps."
        )
    )
    print(colors.dim("-" * 72))


def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="linkpulse_cli.py",
        description="LinkPulse Free — Audit broken links and redirects on a single URL.",
    )
    parser.add_argument(
        "url",
        nargs="?",
        help="Target webpage URL to audit (e.g., https://example.com).",
    )
    parser.add_argument(
        "--csv",
        metavar="FILE",
        help="Optional path to export results as a CSV file.",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=10.0,
        help="HTTP request timeout in seconds (default: 10.0).",
    )
    parser.add_argument(
        "--delay",
        type=float,
        default=0.05,
        help="Polite delay in seconds between requests (default: 0.05).",
    )
    parser.add_argument(
        "--internal-only",
        action="store_true",
        help="Only check internal links belonging to the target domain.",
    )
    parser.add_argument(
        "--insecure",
        action="store_true",
        help="Disable SSL certificate verification (useful for local staging sites).",
    )
    parser.add_argument(
        "--no-color",
        action="store_true",
        help="Disable ANSI colored terminal output.",
    )
    parser.add_argument(
        "--fail-on-broken",
        action="store_true",
        help="Exit with status code 2 if any broken links or errors are detected.",
    )
    return parser.parse_args(argv)


def main(argv: Optional[List[str]] = None) -> int:
    args = parse_args(argv)
    ansi_ok = enable_windows_ansi() and not args.no_color
    colors = Colors(enabled=ansi_ok)

    print(colors.bold("LinkPulse Free CLI v1.0 — Single-Page Broken Link & Redirect Auditor"))

    raw_url = args.url
    if not raw_url:
        try:
            raw_url = input("Enter a URL to audit (e.g., https://example.com): ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nAborted.")
            return 1

    try:
        target_url = normalize_input_url(raw_url)
    except ValueError as exc:
        print(colors.red(f"[!] {exc}"), file=sys.stderr)
        return 1

    if args.insecure:
        import urllib3

        urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

    try:
        _, _, results = audit_single_page(
            target_url=target_url,
            timeout=args.timeout,
            delay=args.delay,
            internal_only=args.internal_only,
            verify_ssl=not args.insecure,
            colors=colors,
        )
    except KeyboardInterrupt:
        print(colors.yellow("\n[!] Audit interrupted by user."))
        return 130
    except Exception as exc:
        print(colors.red(f"\n[!] Audit failed: {exc}"), file=sys.stderr)
        return 1

    print_summary(results, colors)

    if args.csv:
        try:
            export_csv(results, args.csv)
            print(colors.green(f"\n[+] CSV exported to: {os.path.abspath(args.csv)}"))
        except OSError as exc:
            print(colors.red(f"\n[!] Failed to write CSV: {exc}"), file=sys.stderr)
            return 1

    has_broken = any(r.category in ("BROKEN", "ERROR") for r in results)
    if args.fail_on_broken and has_broken:
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
