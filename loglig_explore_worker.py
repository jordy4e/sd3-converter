#!/usr/bin/env python3
"""
Explore the Loglig WorkerHome and find swimming/competition data.
Usage: python3 loglig_explore_worker.py <username> <password>
"""

import requests
from bs4 import BeautifulSoup
import sys
import re
import json
from urllib.parse import urljoin

BASE_URL = "https://loglig.com"
LOGIN_URL = f"{BASE_URL}/logineng"

def login(username, password):
    """Login and return session."""
    session = requests.Session()
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
        'Accept-Language': 'he-IL,he;q=0.9,en-US;q=0.8,en;q=0.7',
        'Referer': LOGIN_URL,
    }
    
    # Get login page
    login_page = session.get(LOGIN_URL, headers=headers, timeout=15)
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
    headers['Content-Type'] = 'application/x-www-form-urlencoded'
    headers['Origin'] = BASE_URL
    
    response = session.post(LOGIN_URL, data=login_data, headers=headers, timeout=15, allow_redirects=True)
    
    if 'WorkerHome' in response.url or 'logout' in response.text.lower():
        return session, headers
    return None, None


def explore_home(session, headers):
    """Explore the WorkerHome page and extract all links."""
    print("=" * 70)
    print("Exploring Loglig WorkerHome")
    print("=" * 70)
    
    response = session.get(f"{BASE_URL}/WorkerHome", headers=headers, timeout=15)
    soup = BeautifulSoup(response.text, 'html.parser')
    
    # Extract all links
    all_links = []
    for a in soup.find_all('a', href=True):
        href = a.get('href', '')
        text = a.get_text(strip=True)
        
        # Skip empty, javascript, and external links
        if not href or href.startswith('#') or href.startswith('javascript:'):
            continue
        if href.startswith('http') and 'loglig.com' not in href:
            continue
            
        # Normalize URL
        if href.startswith('/'):
            full_url = BASE_URL + href
        elif not href.startswith('http'):
            full_url = BASE_URL + '/' + href
        else:
            full_url = href
            
        all_links.append((text[:40], href, full_url))
    
    # Categorize links
    categories = {
        'swimming': [],
        'events': [],
        'competitions': [],
        'teams': [],
        'export': [],
        'schedule': [],
        'results': [],
        'other': []
    }
    
    keywords_map = {
        'swimming': ['swim', 'שחייה', 'natation'],
        'events': ['event', 'אירוע', 'מקצה'],
        'competitions': ['competition', 'תחרות', 'meet', 'מפגש'],
        'teams': ['team', 'קבוצ', 'club', 'מועדון'],
        'export': ['export', 'ייצוא', 'download', 'הורד', 'excel', 'csv'],
        'schedule': ['schedule', 'לוח', 'calendar', 'יומן'],
        'results': ['result', 'תוצא', 'score', 'ניקוד'],
    }
    
    print("\n1. All links found on WorkerHome:")
    print("-" * 70)
    
    for text, href, full_url in all_links:
        categorized = False
        text_lower = text.lower()
        href_lower = href.lower()
        
        for category, keywords in keywords_map.items():
            if any(kw in text_lower or kw in href_lower for kw in keywords):
                categories[category].append((text, href, full_url))
                categorized = True
                break
        
        if not categorized:
            categories['other'].append((text, href, full_url))
        
        print(f"   [{len(text):2d}] {text:40s} -> {href}")
    
    # Show categorized summary
    print("\n2. Categorized Links:")
    print("-" * 70)
    
    for category, links in categories.items():
        if links:
            print(f"\n   📁 {category.upper()} ({len(links)} links):")
            for text, href, _ in links[:10]:
                print(f"      - {text}: {href}")
    
    return all_links, categories


def explore_link(session, headers, url, name):
    """Explore a specific link and show its structure."""
    print(f"\n   Exploring: {name} ({url})")
    
    try:
        response = session.get(url, headers=headers, timeout=15, allow_redirects=True)
        
        if 'login' in response.url.lower():
            print(f"      ❌ Redirected to login")
            return None
            
        soup = BeautifulSoup(response.text, 'html.parser')
        title = soup.title.string.strip() if soup.title else 'No title'
        
        # Count elements
        tables = soup.find_all('table')
        forms = soup.find_all('form')
        selects = soup.find_all('select')
        links = soup.find_all('a', href=True)
        
        print(f"      ✅ Title: {title[:50]}")
        print(f"      📊 Elements: {len(tables)} tables, {len(forms)} forms, {len(selects)} dropdowns, {len(links)} links")
        
        # If there are tables, show headers
        if tables:
            for i, table in enumerate(tables[:2]):
                headers_row = table.find('tr')
                if headers_row:
                    ths = headers_row.find_all(['th', 'td'])
                    headers_text = [th.get_text(strip=True)[:15] for th in ths[:8]]
                    print(f"      Table {i+1} headers: {headers_text}")
        
        # If there are selects (dropdowns), show options
        if selects:
            for select in selects[:3]:
                name_attr = select.get('name', select.get('id', 'unnamed'))
                options = select.find_all('option')
                options_text = [opt.get_text(strip=True)[:20] for opt in options[:5]]
                print(f"      Dropdown '{name_attr}': {options_text}...")
        
        # Look for interesting sub-links
        interesting = []
        for a in links:
            href = a.get('href', '')
            text = a.get_text(strip=True)
            if any(kw in href.lower() or kw in text.lower() for kw in 
                   ['event', 'swim', 'competition', 'export', 'start', 'heat', 'lane', 'athlete']):
                interesting.append((text[:30], href))
        
        if interesting:
            print(f"      🔗 Interesting links: {interesting[:5]}")
        
        return response.text
        
    except Exception as e:
        print(f"      ❌ Error: {e}")
        return None


def deep_explore(session, headers, categories):
    """Deep exploration of promising endpoints."""
    print("\n" + "=" * 70)
    print("Deep Exploration of Key Endpoints")
    print("=" * 70)
    
    # Prioritize swimming, events, competitions
    priority_categories = ['swimming', 'events', 'competitions', 'export', 'schedule']
    
    for category in priority_categories:
        if categories.get(category):
            print(f"\n{'=' * 70}")
            print(f"Exploring {category.upper()} endpoints:")
            print(f"{'=' * 70}")
            
            for text, href, full_url in categories[category][:5]:
                explore_link(session, headers, full_url, text)
    
    # Try common swimming URLs directly
    print("\n" + "=" * 70)
    print("Trying Common Swimming URLs")
    print("=" * 70)
    
    common_paths = [
        '/Swimming/Events',
        '/Swimming/Meets',
        '/Swimming/Competitions',
        '/Swimming/Results',
        '/Swimming/Athletes',
        '/Swimming/Clubs',
        '/Swimming/Schedule',
        '/Swimming/Heats',
        '/Swimming/Lanes',
        '/Swim/Events',
        '/SwimEvents',
        '/Events/Swim',
        '/Events/Swimming',
        '/Worker/Events',
        '/Worker/Swimming',
        '/WorkerHome/Events',
        '/WorkerHome/Swimming',
        '/Admin/Swimming',
        '/Admin/Events',
    ]
    
    for path in common_paths:
        url = BASE_URL + path
        try:
            response = session.get(url, headers=headers, timeout=5, allow_redirects=True)
            if response.status_code == 200 and 'login' not in response.url.lower():
                soup = BeautifulSoup(response.text, 'html.parser')
                title = soup.title.string.strip()[:40] if soup.title else 'No title'
                print(f"   ✅ {path}: {title}")
        except:
            pass


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("Usage: python3 loglig_explore_worker.py <username> <password>")
        sys.exit(1)
    
    username = sys.argv[1]
    password = sys.argv[2]
    
    print("Logging in...")
    session, headers = login(username, password)
    
    if not session:
        print("❌ Login failed")
        sys.exit(1)
    
    print("✅ Logged in successfully!\n")
    
    # Explore home page
    all_links, categories = explore_home(session, headers)
    
    # Deep exploration
    deep_explore(session, headers, categories)
    
    print("\n" + "=" * 70)
    print("Exploration Complete")
    print("=" * 70)

