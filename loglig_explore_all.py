#!/usr/bin/env python3
"""
🔒 SAFE READ-ONLY Loglig Explorer - Combined Login + Explore

Usage: python3 loglig_explore_all.py <username> <password>

⚠️ SAFETY: Only GET requests, never modifies data
Results are saved to loglig_explore_results.txt
"""

import requests
from bs4 import BeautifulSoup
import sys
import re
import os
import pickle
from datetime import datetime

BASE_URL = "https://loglig.com"
LOGIN_URL = f"{BASE_URL}/logineng"
HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36',
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
    'Accept-Language': 'he-IL,he;q=0.9,en-US;q=0.8,en;q=0.7',
}

SCRIPT_DIR = os.path.dirname(__file__)
SESSION_FILE = os.path.join(SCRIPT_DIR, '.loglig_session.pkl')
LOG_FILE = os.path.join(SCRIPT_DIR, 'loglig_explore_results.txt')

# Global log buffer
log_buffer = []

def log(msg=""):
    """Print and save to log."""
    print(msg)
    log_buffer.append(msg)

def save_log():
    """Save log to file."""
    with open(LOG_FILE, 'w', encoding='utf-8') as f:
        f.write(f"Loglig Exploration Results\n")
        f.write(f"Generated: {datetime.now().isoformat()}\n")
        f.write("=" * 70 + "\n\n")
        f.write('\n'.join(log_buffer))
    print(f"\n💾 Results saved to: {LOG_FILE}")


def save_session(session):
    """Save session cookies to file for reuse."""
    try:
        with open(SESSION_FILE, 'wb') as f:
            pickle.dump({
                'cookies': session.cookies,
                'timestamp': datetime.now().isoformat()
            }, f)
        log("   💾 Session saved for future use!")
    except Exception as e:
        log(f"   ⚠️ Could not save session: {e}")


def login(username, password):
    """Login and return session."""
    log("🔐 Logging in...")
    
    session = requests.Session()
    
    # Get login page
    login_page = session.get(LOGIN_URL, headers=HEADERS, timeout=15)
    soup = BeautifulSoup(login_page.text, 'html.parser')
    
    # Get hidden fields
    form = soup.find('form')
    hidden_fields = {}
    if form:
        for hidden in form.find_all('input', type='hidden'):
            name = hidden.get('name')
            value = hidden.get('value', '')
            if name:
                hidden_fields[name] = value
    
    # Login
    login_data = {'UserName': username, 'Password': password, **hidden_fields}
    headers = {**HEADERS, 'Content-Type': 'application/x-www-form-urlencoded', 'Origin': BASE_URL}
    
    response = session.post(LOGIN_URL, data=login_data, headers=headers, timeout=15, allow_redirects=True)
    
    if 'WorkerHome' in response.url or 'logout' in response.text.lower():
        log("✅ Login successful!")
        save_session(session)  # Save session for reuse
        return session
    else:
        log("❌ Login failed!")
        return None


def explore_worker_home(session):
    """Explore WorkerHome page and list all links."""
    log("\n" + "=" * 70)
    log("📋 WorkerHome - All Links")
    log("=" * 70)
    
    response = session.get(f"{BASE_URL}/WorkerHome", headers=HEADERS, timeout=15)
    soup = BeautifulSoup(response.text, 'html.parser')
    
    # Find ALL links
    all_links = []
    
    for a in soup.find_all('a', href=True):
        href = a.get('href', '')
        text = a.get_text(strip=True)
        
        if not href or href == '#':
            continue
        
        # Get all attributes for debugging
        onclick = a.get('onclick', '')
        classes = a.get('class', [])
        
        all_links.append({
            'text': text[:60],
            'href': href,
            'onclick': onclick[:80] if onclick else '',
            'classes': ' '.join(classes) if classes else ''
        })
    
    # Print all links
    log(f"\nFound {len(all_links)} links:\n")
    
    for i, link in enumerate(all_links):
        log(f"{i+1:2d}. Text: {link['text'][:50]}")
        log(f"    href: {link['href']}")
        if link['onclick']:
            log(f"    onclick: {link['onclick']}")
        if link['classes']:
            log(f"    class: {link['classes']}")
        log()
    
    return all_links, soup, response.text


def find_competition_rows(soup):
    """Find the competition rows in the table."""
    log("\n" + "=" * 70)
    log("🏊 Looking for Competition Data in Tables")
    log("=" * 70)
    
    tables = soup.find_all('table')
    log(f"\nFound {len(tables)} table(s)")
    
    for i, table in enumerate(tables):
        log(f"\n📊 Table {i+1}:")
        
        # Get all rows
        rows = table.find_all('tr')
        log(f"   Rows: {len(rows)}")
        
        for j, row in enumerate(rows[:15]):  # Show first 15 rows
            cells = row.find_all(['td', 'th'])
            
            # Get cell content and any links inside
            cell_data = []
            row_links = []
            
            for cell in cells:
                text = cell.get_text(strip=True)[:25]
                cell_data.append(text)
                
                # Check for links inside cell
                for a in cell.find_all('a', href=True):
                    row_links.append(a.get('href'))
                    
                # Check for onclick handlers
                onclick = cell.get('onclick', '')
                if onclick:
                    row_links.append(f"onclick:{onclick[:50]}")
            
            log(f"   Row {j}: {cell_data[:8]}")
            if row_links:
                log(f"         Links: {row_links}")


def find_buttons_and_forms(soup):
    """Find all buttons and form actions."""
    log("\n" + "=" * 70)
    log("🔘 Buttons and Forms (READ-ONLY - just listing)")
    log("=" * 70)
    
    # Find buttons
    buttons = soup.find_all(['button', 'input'], type=['button', 'submit'])
    log(f"\nButtons: {len(buttons)}")
    for btn in buttons[:10]:
        text = btn.get_text(strip=True) or btn.get('value', '')
        onclick = btn.get('onclick', '')[:80]
        log(f"   - {text}: {onclick}")
    
    # Find forms (we won't submit them, just list)
    forms = soup.find_all('form')
    log(f"\nForms: {len(forms)}")
    for form in forms[:5]:
        action = form.get('action', 'N/A')
        method = form.get('method', 'N/A')
        log(f"   - Action: {action}, Method: {method}")
        
        # List form inputs
        inputs = form.find_all(['input', 'select'])
        for inp in inputs[:5]:
            inp_name = inp.get('name', inp.get('id', 'unnamed'))
            inp_type = inp.get('type', inp.name)
            log(f"     * {inp_type}: {inp_name}")


def look_for_data_attributes(soup):
    """Look for data attributes that might reveal API endpoints."""
    log("\n" + "=" * 70)
    log("🔍 Looking for Data Attributes and JavaScript")
    log("=" * 70)
    
    # Find elements with data-* attributes
    all_data_attrs = {}
    for el in soup.find_all():
        for key, value in el.attrs.items() if el.attrs else []:
            if key.startswith('data-'):
                if key not in all_data_attrs:
                    all_data_attrs[key] = []
                all_data_attrs[key].append(str(value)[:100])
    
    log(f"\nData attributes found: {len(all_data_attrs)}")
    for key, values in list(all_data_attrs.items())[:20]:
        unique_values = list(set(values))[:3]
        log(f"   {key}: {unique_values}")
    
    # Look for inline scripts that might reveal URLs
    log("\n📜 Inline Scripts (looking for URLs and functions):")
    scripts = soup.find_all('script')
    
    found_urls = set()
    found_functions = set()
    
    for script in scripts:
        if script.string:
            text = script.string
            
            # Look for URL patterns
            urls = re.findall(r'["\'](/[^"\'<>\s]{3,60})["\']', text)
            for url in urls:
                if not any(ext in url for ext in ['.js', '.css', '.png', '.jpg', '.gif']):
                    found_urls.add(url)
            
            # Look for function calls that might be navigation
            funcs = re.findall(r'function\s+(\w+)|(\w+)\s*\(', text)
            for f in funcs:
                func_name = f[0] or f[1]
                if any(kw in func_name.lower() for kw in ['nav', 'go', 'open', 'show', 'load', 'get', 'fetch']):
                    found_functions.add(func_name)
    
    log(f"\nURLs found in scripts:")
    for url in sorted(found_urls)[:20]:
        log(f"   {url}")
    
    log(f"\nInteresting functions:")
    for func in sorted(found_functions)[:15]:
        log(f"   {func}()")


def try_common_patterns(session):
    """Try common URL patterns."""
    log("\n" + "=" * 70)
    log("🔎 Testing URL Patterns (GET only)")
    log("=" * 70)
    
    patterns = [
        '/WorkerHome/Index',
        '/Worker/Home',
        '/Worker/Events',
        '/Worker/Competitions',
        '/Worker/Games',
        '/Worker/Matches',
        '/Worker/Swimming',
        '/WorkerGame/Index',
        '/WorkerGame/List',
        '/WorkerMatch/Index',
        '/WorkerEvent/Index',
        '/WorkerCompetition/Index',
        '/Game/Index',
        '/Game/List',
        '/Match/Index',
        '/Match/List',
        '/Competition/Index',
        '/Competition/List',
        '/Event/Index',
        '/Event/List',
        '/League/Index',
        '/League/List',
        '/Season/Index',
        '/Team/Index',
        '/Swimming/Index',
        '/SwimmingEvent/Index',
        '/SwimmingMeet/Index',
        '/Meet/Index',
        '/Race/Index',
        '/Heat/Index',
        '/Entry/Index',
    ]
    
    accessible = []
    
    log("\nTesting patterns...")
    for pattern in patterns:
        url = BASE_URL + pattern
        try:
            resp = session.get(url, headers=HEADERS, timeout=3, allow_redirects=True)
            if resp.status_code == 200 and 'login' not in resp.url.lower():
                soup = BeautifulSoup(resp.text, 'html.parser')
                title = soup.title.string[:40] if soup.title else 'N/A'
                tables = len(soup.find_all('table'))
                # Skip if just redirects to home
                if 'Administrative Panel' not in title or tables > 1:
                    log(f"   ✅ {pattern}: {title} (tables: {tables})")
                    accessible.append(pattern)
        except:
            pass
    
    if not accessible:
        log("   (No new pages found with common patterns)")
    
    return accessible


def main():
    if len(sys.argv) != 3:
        print("Usage: python3 loglig_explore_all.py <username> <password>")
        sys.exit(1)
    
    username = sys.argv[1]
    password = sys.argv[2]
    
    log("=" * 70)
    log("🔒 SAFE READ-ONLY LOGLIG EXPLORER")
    log("=" * 70)
    log("⚠️ Safety: Only GET requests, no modifications")
    log(f"📅 Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    log("=" * 70)
    
    # Login
    session = login(username, password)
    if not session:
        save_log()
        return
    
    # Explore
    all_links, soup, html = explore_worker_home(session)
    find_competition_rows(soup)
    find_buttons_and_forms(soup)
    look_for_data_attributes(soup)
    try_common_patterns(session)
    
    log("\n" + "=" * 70)
    log("📊 Summary")
    log("=" * 70)
    log(f"Total links found: {len(all_links)}")
    
    # Save log
    save_log()
    
    log("\n✅ Done! Check the log file for full results.")


if __name__ == "__main__":
    main()
