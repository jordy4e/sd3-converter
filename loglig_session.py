#!/usr/bin/env python3
"""
Loglig Session Manager - Interactive version
Automatically checks for saved session and prompts for credentials if needed.

Usage: python3 loglig_session.py
"""

import requests
from bs4 import BeautifulSoup
import sys
import os
import pickle
from datetime import datetime

BASE_URL = "https://loglig.com"
LOGIN_URL = f"{BASE_URL}/logineng"
SESSION_FILE = os.path.join(os.path.dirname(__file__), '.loglig_session.pkl')
HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36',
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
    'Accept-Language': 'he-IL,he;q=0.9,en-US;q=0.8,en;q=0.7',
}


def save_session(session):
    """Save session cookies to file."""
    with open(SESSION_FILE, 'wb') as f:
        pickle.dump({
            'cookies': session.cookies,
            'timestamp': datetime.now().isoformat()
        }, f)
    print(f"   💾 Session saved!")


def load_session():
    """Load session from file if exists."""
    if not os.path.exists(SESSION_FILE):
        return None, None
    
    try:
        with open(SESSION_FILE, 'rb') as f:
            data = pickle.load(f)
        
        session = requests.Session()
        session.cookies = data['cookies']
        timestamp = data['timestamp']
        return session, timestamp
    except Exception as e:
        return None, None


def check_session_valid(session):
    """Check if the session is still valid."""
    if not session:
        return False
    
    try:
        response = session.get(f"{BASE_URL}/WorkerHome", headers=HEADERS, timeout=10, allow_redirects=True)
        if 'login' in response.url.lower():
            return False
        if 'logout' in response.text.lower() or 'התנתק' in response.text:
            return True
        return False
    except:
        return False


def do_login(username, password):
    """Login and save session."""
    session = requests.Session()
    
    # Get login page
    print("   Fetching login page...")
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
    print("   Attempting login...")
    login_data = {'UserName': username, 'Password': password, **hidden_fields}
    headers = {**HEADERS, 'Content-Type': 'application/x-www-form-urlencoded', 'Origin': BASE_URL}
    
    response = session.post(LOGIN_URL, data=login_data, headers=headers, timeout=15, allow_redirects=True)
    
    if 'WorkerHome' in response.url or 'logout' in response.text.lower():
        print("   ✅ Login successful!")
        save_session(session)
        return session
    else:
        print("   ❌ Login failed!")
        return None


def explore_home(session):
    """Explore the WorkerHome with saved session."""
    print("\n" + "=" * 70)
    print("Exploring Loglig WorkerHome")
    print("=" * 70)
    
    response = session.get(f"{BASE_URL}/WorkerHome", headers=HEADERS, timeout=15)
    soup = BeautifulSoup(response.text, 'html.parser')
    
    # Extract all links
    print("\n📋 All links on WorkerHome:")
    print("-" * 70)
    
    all_links = []
    for a in soup.find_all('a', href=True):
        href = a.get('href', '')
        text = a.get_text(strip=True)
        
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
        
        all_links.append((text[:50], href, full_url))
        print(f"   {text[:45]:45s} -> {href}")
    
    print(f"\n📊 Total: {len(all_links)} links")
    
    # Look for swimming/event related
    print("\n🏊 Swimming/Event related links:")
    print("-" * 70)
    
    keywords = ['swim', 'event', 'competition', 'meet', 'שחייה', 'תחרות', 'אירוע', 'מקצה', 'heat', 'lane', 'start']
    
    found_swimming = []
    for text, href, full_url in all_links:
        if any(kw in text.lower() or kw in href.lower() for kw in keywords):
            print(f"   🔗 {text}: {href}")
            found_swimming.append((text, href, full_url))
    
    if not found_swimming:
        print("   (No swimming-specific links found on home page)")
    
    # Explore first few links to understand structure
    print("\n🔍 Exploring accessible pages...")
    print("-" * 70)
    
    for text, href, full_url in all_links[:15]:
        try:
            resp = session.get(full_url, headers=HEADERS, timeout=10, allow_redirects=True)
            if resp.status_code == 200 and 'login' not in resp.url.lower():
                page_soup = BeautifulSoup(resp.text, 'html.parser')
                title = page_soup.title.string.strip()[:35] if page_soup.title else 'No title'
                tables = len(page_soup.find_all('table'))
                forms = len(page_soup.find_all('form'))
                print(f"   ✅ {href[:35]:35s} | {title:35s} | T:{tables} F:{forms}")
        except:
            pass
    
    return all_links


def explore_url(session, url_path):
    """Explore a specific URL in detail."""
    if not url_path.startswith('http'):
        if not url_path.startswith('/'):
            url_path = '/' + url_path
        url = BASE_URL + url_path
    else:
        url = url_path
    
    print(f"\n🔍 Exploring: {url}")
    print("=" * 70)
    
    try:
        response = session.get(url, headers=HEADERS, timeout=15)
        
        if 'login' in response.url.lower():
            print("❌ Redirected to login - access denied")
            return None
        
        soup = BeautifulSoup(response.text, 'html.parser')
        
        # Title
        title = soup.title.string.strip() if soup.title else 'No title'
        print(f"📄 Title: {title}")
        
        # Tables
        tables = soup.find_all('table')
        print(f"📊 Tables: {len(tables)}")
        
        for i, table in enumerate(tables[:3]):
            print(f"\n   Table {i+1}:")
            rows = table.find_all('tr')
            for row in rows[:5]:
                cells = row.find_all(['th', 'td'])
                row_text = ' | '.join([c.get_text(strip=True)[:20] for c in cells[:6]])
                print(f"      {row_text}")
            if len(rows) > 5:
                print(f"      ... ({len(rows)} rows total)")
        
        # Forms
        forms = soup.find_all('form')
        print(f"\n📝 Forms: {len(forms)}")
        
        for form in forms[:2]:
            action = form.get('action', 'N/A')
            print(f"   Form action: {action}")
            inputs = form.find_all(['input', 'select'])
            for inp in inputs[:10]:
                inp_type = inp.get('type', inp.name)
                inp_name = inp.get('name', inp.get('id', 'unnamed'))
                print(f"      - {inp_type}: {inp_name}")
        
        # Links
        links = soup.find_all('a', href=True)
        print(f"\n🔗 Links: {len(links)}")
        
        shown = 0
        for a in links:
            href = a.get('href', '')
            text = a.get_text(strip=True)
            if href and not href.startswith('#') and not href.startswith('javascript:'):
                if shown < 20:
                    print(f"   {text[:35]:35s} -> {href[:45]}")
                    shown += 1
        
        if len(links) > 20:
            print(f"   ... and {len(links) - 20} more")
        
        return response.text
        
    except Exception as e:
        print(f"❌ Error: {e}")
        return None


def interactive_menu(session):
    """Interactive menu for exploring."""
    while True:
        print("\n" + "=" * 70)
        print("What would you like to do?")
        print("=" * 70)
        print("  1. Explore WorkerHome (list all links)")
        print("  2. Explore a specific URL")
        print("  3. Exit")
        print("-" * 70)
        
        choice = input("Enter choice (1-3): ").strip()
        
        if choice == '1':
            explore_home(session)
        elif choice == '2':
            url = input("Enter URL path (e.g., /Swimming/Events): ").strip()
            if url:
                explore_url(session, url)
        elif choice == '3':
            print("\n👋 Goodbye! Session saved for next time.")
            break
        else:
            print("Invalid choice. Please enter 1, 2, or 3.")


def main():
    """Main interactive flow."""
    print("=" * 70)
    print("🏊 Loglig Session Manager")
    print("=" * 70)
    
    # Check for existing session
    print("\n🔍 Checking for saved session...")
    session, timestamp = load_session()
    
    if session:
        print(f"   📂 Found session from: {timestamp}")
        print("   🔄 Validating session...")
        
        if check_session_valid(session):
            print("   ✅ Session is valid!")
            interactive_menu(session)
            return
        else:
            print("   ⚠️ Session expired.")
    else:
        print("   ℹ️ No saved session found.")
    
    # Need to login
    print("\n🔐 Please provide your Loglig credentials:")
    username = input("   Username: ").strip()
    password = input("   Password: ").strip()
    
    if not username or not password:
        print("❌ Username and password are required.")
        return
    
    session = do_login(username, password)
    
    if session:
        interactive_menu(session)
    else:
        print("\n❌ Could not login. Please check your credentials.")


if __name__ == "__main__":
    # Check if running with command line args (non-interactive mode)
    if len(sys.argv) > 1:
        cmd = sys.argv[1].lower()
        
        if cmd == 'login' and len(sys.argv) == 4:
            do_login(sys.argv[2], sys.argv[3])
        elif cmd == 'check':
            session, ts = load_session()
            if session and check_session_valid(session):
                print("✅ Session is valid!")
            else:
                print("❌ No valid session.")
        elif cmd == 'clear':
            if os.path.exists(SESSION_FILE):
                os.remove(SESSION_FILE)
                print("🗑️ Session cleared.")
        else:
            print("Usage: python3 loglig_session.py [login <user> <pass> | check | clear]")
    else:
        # Interactive mode
        main()
