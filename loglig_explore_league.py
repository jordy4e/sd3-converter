#!/usr/bin/env python3
"""
🔒 SAFE READ-ONLY: Explore a specific League/Competition page

Usage: python3 loglig_explore_league.py <league_id> [season_id]

Example: python3 loglig_explore_league.py 13323 1715

Uses saved session from previous login - no credentials needed!
⚠️ SAFETY: Only GET requests, never modifies data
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
LOG_FILE = os.path.join(SCRIPT_DIR, 'loglig_league_results.txt')

log_buffer = []

def log(msg=""):
    print(msg)
    log_buffer.append(msg)

def save_log():
    with open(LOG_FILE, 'w', encoding='utf-8') as f:
        f.write('\n'.join(log_buffer))
    print(f"\n💾 Results saved to: {LOG_FILE}")


def load_session():
    """Load saved session."""
    if not os.path.exists(SESSION_FILE):
        return None
    try:
        with open(SESSION_FILE, 'rb') as f:
            data = pickle.load(f)
        session = requests.Session()
        session.cookies = data['cookies']
        return session
    except Exception as e:
        log(f"Error loading session: {e}")
        return None


def check_session_valid(session):
    """Check if session is still valid."""
    try:
        response = session.get(f"{BASE_URL}/WorkerHome", headers=HEADERS, timeout=10, allow_redirects=True)
        if 'login' in response.url.lower():
            return False
        if 'logout' in response.text.lower() or 'התנתק' in response.text:
            return True
        return False
    except:
        return False


def explore_league(session, league_id, season_id):
    """Explore a specific league page."""
    url = f"{BASE_URL}/Leagues/Edit/{league_id}?seasonId={season_id}&roleType=leaguemgr"
    
    log(f"\n{'='*70}")
    log(f"🏊 Exploring League: {league_id}")
    log(f"{'='*70}")
    log(f"URL: {url}")
    
    response = session.get(url, headers=HEADERS, timeout=15)
    
    if 'login' in response.url.lower():
        log("❌ Redirected to login - session expired")
        return
    
    soup = BeautifulSoup(response.text, 'html.parser')
    
    # Page title
    title = soup.title.string.strip() if soup.title else 'No title'
    log(f"\n📄 Page Title: {title}")
    
    # Find all tabs/sections
    log(f"\n{'='*70}")
    log("📑 Tabs/Sections Found:")
    log(f"{'='*70}")
    
    tabs = soup.find_all(['a', 'li'], class_=re.compile('tab|nav', re.I))
    for tab in tabs[:20]:
        text = tab.get_text(strip=True)
        href = tab.get('href', '')
        data_toggle = tab.get('data-toggle', '')
        if text:
            log(f"   📌 {text}: {href or data_toggle}")
    
    # Find all links on the page
    log(f"\n{'='*70}")
    log("🔗 All Links on Page:")
    log(f"{'='*70}")
    
    all_links = []
    for a in soup.find_all('a', href=True):
        href = a.get('href', '')
        text = a.get_text(strip=True)[:50]
        if href and not href.startswith('#') and not href.startswith('javascript:'):
            all_links.append((text, href))
    
    # Group by type
    event_links = []
    export_links = []
    other_links = []
    
    for text, href in all_links:
        href_lower = href.lower()
        text_lower = text.lower()
        
        if any(kw in href_lower or kw in text_lower for kw in 
               ['event', 'heat', 'race', 'start', 'entry', 'lane', 'swimmer', 'athlete',
                'מקצה', 'מסלול', 'שחיין', 'רשימה', 'game', 'match']):
            event_links.append((text, href))
        elif any(kw in href_lower or kw in text_lower for kw in 
                 ['export', 'download', 'excel', 'csv', 'pdf', 'print', 'ייצוא', 'הורדה', 'הדפס']):
            export_links.append((text, href))
        else:
            other_links.append((text, href))
    
    log(f"\n🏊 Event/Race related links ({len(event_links)}):")
    for text, href in event_links[:20]:
        log(f"   - {text}: {href}")
    
    log(f"\n📥 Export/Download links ({len(export_links)}):")
    for text, href in export_links[:10]:
        log(f"   - {text}: {href}")
    
    log(f"\n📋 Other links ({len(other_links)}):")
    for text, href in other_links[:30]:
        log(f"   - {text}: {href}")
    
    # Find tables
    log(f"\n{'='*70}")
    log("📊 Tables Found:")
    log(f"{'='*70}")
    
    tables = soup.find_all('table')
    log(f"Total tables: {len(tables)}")
    
    for i, table in enumerate(tables[:5]):
        rows = table.find_all('tr')
        log(f"\n📊 Table {i+1} ({len(rows)} rows):")
        
        table_id = table.get('id', '')
        table_class = ' '.join(table.get('class', []))
        if table_id or table_class:
            log(f"   ID: {table_id}, Class: {table_class}")
        
        for j, row in enumerate(rows[:8]):
            cells = row.find_all(['td', 'th'])
            cell_texts = [c.get_text(strip=True)[:20] for c in cells[:10]]
            row_links = [a.get('href') for a in row.find_all('a', href=True)]
            
            log(f"   Row {j}: {cell_texts}")
            if row_links:
                log(f"          Links: {row_links[:3]}")
        
        if len(rows) > 8:
            log(f"   ... and {len(rows) - 8} more rows")
    
    # Find forms
    log(f"\n{'='*70}")
    log("📝 Forms Found:")
    log(f"{'='*70}")
    
    forms = soup.find_all('form')
    log(f"Total forms: {len(forms)}")
    
    for form in forms[:5]:
        action = form.get('action', 'N/A')
        method = form.get('method', 'GET')
        form_id = form.get('id', '')
        log(f"\n   Form: {form_id}")
        log(f"   Action: {action}, Method: {method}")
        
        inputs = form.find_all(['input', 'select', 'button'])
        for inp in inputs[:10]:
            inp_type = inp.get('type', inp.name)
            inp_name = inp.get('name', inp.get('id', 'unnamed'))
            inp_value = inp.get('value', '')[:30]
            log(f"      {inp_type}: {inp_name} = {inp_value}")
    
    # Look for API endpoints in scripts
    log(f"\n{'='*70}")
    log("📜 API Endpoints in Scripts:")
    log(f"{'='*70}")
    
    scripts = soup.find_all('script')
    found_urls = set()
    
    for script in scripts:
        if script.string:
            text = script.string
            urls = re.findall(r'["\']((?:/[A-Za-z]+)+(?:/\d+)?(?:\?[^"\']*)?)["\']', text)
            for url in urls:
                if len(url) > 5 and not any(ext in url for ext in ['.js', '.css', '.png', '.jpg']):
                    found_urls.add(url)
    
    for url in sorted(found_urls)[:30]:
        log(f"   {url}")
    
    return response.text


def main():
    if len(sys.argv) < 2:
        print("Usage: python3 loglig_explore_league.py <league_id> [season_id]")
        print("\nExample leagues from your account:")
        print("  13323 1715  - ליגה מס 1 צעירים 18/10/2025")
        print("  13513 1715  - ליגה מס 3 נוער ובוגרים 28/11/2025")
        print("  13508 1715  - ליגה מס 2 צעירים 15/11/2025")
        print("  11377 1605  - ליגה צעירים מחוז דרום 25/10/2024")
        sys.exit(1)
    
    league_id = sys.argv[1]
    season_id = sys.argv[2] if len(sys.argv) > 2 else "1715"
    
    log("=" * 70)
    log("🔒 SAFE READ-ONLY LEAGUE EXPLORER")
    log("=" * 70)
    log("⚠️ Safety: Only GET requests, no modifications")
    log(f"📅 Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    log("=" * 70)
    
    # Load saved session
    log("\n🔄 Loading saved session...")
    session = load_session()
    
    if not session:
        log("❌ No saved session found!")
        log("   Please run first: python3 loglig_session.py")
        return
    
    log("   Session loaded, checking validity...")
    
    if not check_session_valid(session):
        log("❌ Session expired!")
        log("   Please run: python3 loglig_session.py")
        return
    
    log("✅ Session is valid!")
    
    explore_league(session, league_id, season_id)
    
    save_log()


if __name__ == "__main__":
    main()
