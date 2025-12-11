#!/usr/bin/env python3
"""
🔒 SAFE READ-ONLY Loglig Explorer

⚠️ SAFETY GUARANTEES:
- Only GET requests (no POST, PUT, DELETE)
- Never submits forms
- Never modifies data
- Read-only exploration

Usage: python3 loglig_safe_explore.py
"""

import requests
from bs4 import BeautifulSoup
import sys
import os
import pickle
import re
from datetime import datetime

BASE_URL = "https://loglig.com"
SESSION_FILE = os.path.join(os.path.dirname(__file__), '.loglig_session.pkl')
HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36',
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
    'Accept-Language': 'he-IL,he;q=0.9,en-US;q=0.8,en;q=0.7',
}


def log_action(action):
    """Log all actions for transparency."""
    timestamp = datetime.now().strftime("%H:%M:%S")
    print(f"   [{timestamp}] {action}")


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
    except:
        return None


def safe_get(session, url):
    """
    🔒 SAFE GET REQUEST ONLY
    This function ONLY performs GET requests.
    It will NEVER modify any data.
    """
    log_action(f"GET {url}")
    try:
        response = session.get(url, headers=HEADERS, timeout=15, allow_redirects=True)
        log_action(f"Response: {response.status_code} ({len(response.content)} bytes)")
        return response
    except Exception as e:
        log_action(f"Error: {e}")
        return None


def explore_worker_home(session):
    """Explore the WorkerHome page."""
    print("\n" + "=" * 70)
    print("🔍 READ-ONLY: Exploring WorkerHome")
    print("=" * 70)
    
    response = safe_get(session, f"{BASE_URL}/WorkerHome")
    if not response:
        return None
    
    soup = BeautifulSoup(response.text, 'html.parser')
    
    # Find all links (we'll only READ, not click anything that modifies)
    links = []
    for a in soup.find_all('a', href=True):
        href = a.get('href', '')
        text = a.get_text(strip=True)
        
        # Skip dangerous-looking links
        dangerous_keywords = ['delete', 'remove', 'מחק', 'הסר', 'cancel', 'ביטול']
        if any(kw in href.lower() or kw in text.lower() for kw in dangerous_keywords):
            log_action(f"⚠️ SKIPPING potentially dangerous link: {text} -> {href}")
            continue
        
        if href and not href.startswith('#') and not href.startswith('javascript:'):
            if href.startswith('/'):
                full_url = BASE_URL + href
            elif not href.startswith('http'):
                full_url = BASE_URL + '/' + href
            else:
                full_url = href
            links.append((text[:50], href, full_url))
    
    print(f"\n📋 Found {len(links)} safe links")
    
    # Look for competition-related links
    print("\n🏊 Looking for competition/event links...")
    competition_links = []
    
    for text, href, full_url in links:
        # Look for patterns that indicate competition data
        if re.search(r'(competition|event|meet|game|match|race|תחרות|אירוע|ליגה)', 
                     text.lower() + href.lower(), re.IGNORECASE):
            competition_links.append((text, href, full_url))
            print(f"   🏆 {text}: {href}")
    
    # Look for links with IDs (likely lead to specific competitions)
    print("\n🔢 Links with numeric IDs (likely competition pages)...")
    id_links = []
    
    for text, href, full_url in links:
        # Look for patterns like /Something/123 or ?id=123
        if re.search(r'/\d+|[?&]id=\d+', href):
            id_links.append((text, href, full_url))
            print(f"   📄 {text}: {href}")
    
    return links, competition_links, id_links


def explore_page(session, url, depth=0):
    """Safely explore a single page (READ-ONLY)."""
    if depth > 2:
        print("   (Stopping: max depth reached)")
        return
    
    response = safe_get(session, url)
    if not response or 'login' in response.url.lower():
        print("   ❌ Not accessible")
        return
    
    soup = BeautifulSoup(response.text, 'html.parser')
    
    # Page title
    title = soup.title.string.strip() if soup.title else 'No title'
    print(f"\n   📄 Title: {title}")
    
    # Tables (often contain the data we need)
    tables = soup.find_all('table')
    print(f"   📊 Tables found: {len(tables)}")
    
    for i, table in enumerate(tables[:3]):
        rows = table.find_all('tr')
        print(f"\n   Table {i+1} ({len(rows)} rows):")
        
        # Show header row
        header_row = table.find('tr')
        if header_row:
            headers = [th.get_text(strip=True)[:15] for th in header_row.find_all(['th', 'td'])[:8]]
            print(f"      Headers: {headers}")
        
        # Show first few data rows
        for row in rows[1:4]:
            cells = row.find_all(['td', 'th'])
            row_data = [c.get_text(strip=True)[:15] for c in cells[:8]]
            print(f"      Data: {row_data}")
        
        if len(rows) > 4:
            print(f"      ... ({len(rows) - 4} more rows)")
    
    # Look for export/download links (these could give us the data files!)
    print(f"\n   📥 Looking for export/download options...")
    export_links = []
    
    for a in soup.find_all('a', href=True):
        href = a.get('href', '')
        text = a.get_text(strip=True)
        
        if any(kw in href.lower() or kw in text.lower() 
               for kw in ['export', 'download', 'excel', 'csv', 'pdf', 'ייצוא', 'הורדה']):
            export_links.append((text, href))
            print(f"      📁 {text}: {href}")
    
    if not export_links:
        print("      (No export options found on this page)")
    
    # Look for sub-pages
    sub_links = []
    for a in soup.find_all('a', href=True):
        href = a.get('href', '')
        text = a.get_text(strip=True)
        
        # Skip dangerous links
        if any(kw in href.lower() or kw in text.lower() 
               for kw in ['delete', 'remove', 'מחק', 'הסר', 'cancel', 'ביטול']):
            continue
        
        if href and not href.startswith('#') and not href.startswith('javascript:'):
            if re.search(r'(event|heat|lane|start|swimmer|athlete|result|תחרות|מקצה|שחיין|תוצא)', 
                        href.lower() + text.lower()):
                sub_links.append((text[:30], href))
    
    if sub_links:
        print(f"\n   🔗 Interesting sub-links:")
        for text, href in sub_links[:10]:
            print(f"      {text}: {href}")
    
    return response.text


def find_competition_data(session):
    """Try to find where competition data (heats, lanes, swimmers) is stored."""
    print("\n" + "=" * 70)
    print("🔍 READ-ONLY: Searching for Competition Data Endpoints")
    print("=" * 70)
    
    # Common URL patterns for sports management systems
    patterns_to_try = [
        # Competition/Event pages
        '/Worker/Events',
        '/Worker/Competitions',
        '/Worker/Meets',
        '/WorkerHome/Events',
        '/WorkerHome/Competitions',
        '/Events/Index',
        '/Competitions/Index',
        '/Meets/Index',
        
        # Swimming specific
        '/Swimming/Events',
        '/Swimming/Heats',
        '/Swimming/Results',
        '/Swimming/StartList',
        '/Swimming/Entries',
        
        # Admin pages
        '/Admin/Events',
        '/Admin/Competitions',
        '/Admin/Swimming',
        
        # Manager pages
        '/Manager/Events',
        '/Manager/Competitions',
        '/CompetitionManager',
        '/EventManager',
        
        # Hebrew paths
        '/תחרויות',
        '/אירועים',
        '/מקצים',
    ]
    
    print("\n   Testing common URL patterns...")
    accessible = []
    
    for pattern in patterns_to_try:
        url = BASE_URL + pattern
        try:
            response = session.get(url, headers=HEADERS, timeout=5, allow_redirects=True)
            if response.status_code == 200 and 'login' not in response.url.lower():
                soup = BeautifulSoup(response.text, 'html.parser')
                title = soup.title.string[:30] if soup.title else 'N/A'
                tables = len(soup.find_all('table'))
                print(f"   ✅ {pattern}: {title} (tables: {tables})")
                accessible.append((pattern, response.text))
        except:
            pass
    
    return accessible


def main():
    """Main entry point."""
    print("=" * 70)
    print("🔒 LOGLIG SAFE READ-ONLY EXPLORER")
    print("=" * 70)
    print("\n⚠️ SAFETY MODE ACTIVE:")
    print("   • Only GET requests")
    print("   • No data modifications")
    print("   • No form submissions")
    print("   • Skipping dangerous links")
    print("=" * 70)
    
    # Load session
    session = load_session()
    if not session:
        print("\n❌ No saved session. Please run loglig_session.py first to login.")
        return
    
    # Verify session is valid
    log_action("Verifying session...")
    response = safe_get(session, f"{BASE_URL}/WorkerHome")
    if not response or 'login' in response.url.lower():
        print("\n❌ Session expired. Please login again.")
        return
    
    print("\n✅ Session is valid!")
    
    # Explore
    links, comp_links, id_links = explore_worker_home(session)
    
    # Try to find competition data
    accessible = find_competition_data(session)
    
    # Summary
    print("\n" + "=" * 70)
    print("📊 SUMMARY")
    print("=" * 70)
    print(f"   Total links found: {len(links)}")
    print(f"   Competition-related links: {len(comp_links)}")
    print(f"   Links with IDs: {len(id_links)}")
    print(f"   Accessible URL patterns: {len(accessible)}")
    
    print("\n💡 NEXT STEPS:")
    print("   1. Look at the competition links above")
    print("   2. Tell me which URL you'd like to explore")
    print("   3. I'll safely read that page and show you its structure")
    
    print("\n" + "=" * 70)


if __name__ == "__main__":
    main()

