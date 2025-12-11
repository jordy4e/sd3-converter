#!/usr/bin/env python3
"""
Search for public pages on Loglig that might be accessible without login.
"""

import requests
from bs4 import BeautifulSoup
import re

BASE_URL = "https://loglig.com"

def search_public_pages():
    """Look for publicly accessible pages."""
    print("=" * 60)
    print("Searching for Public Pages on Loglig")
    print("=" * 60)
    
    session = requests.Session()
    headers = {
        'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
        'Accept-Language': 'he-IL,he;q=0.9,en-US;q=0.8,en;q=0.7',
    }
    
    # Extended list of paths to try
    paths_to_try = [
        # Swimming specific
        '/swimming', '/swim', '/natation',
        '/competitions', '/competition',
        '/meets', '/meet',
        '/results', '/result',
        '/schedule', '/schedules',
        '/events', '/event',
        '/leagues', '/league',
        '/teams', '/team',
        '/clubs', '/club',
        
        # Common public paths
        '/public',
        '/viewer', '/view',
        '/scoreboard', '/live',
        '/standings', '/ranking', '/rankings',
        '/calendar',
        '/federation', '/federations',
        
        # API attempts
        '/api', '/api/v1', '/api/v2',
        '/api/public',
        '/api/events',
        '/api/competitions',
        
        # Embed/widget (often public)
        '/embed', '/widget', '/widgets',
        
        # Hebrew paths
        '/תחרויות', '/תוצאות', '/לוח',
        
        # Other sports (to understand site structure)
        '/basketball', '/soccer', '/football',
        '/waterpolo', '/tennis',
    ]
    
    print("\nTesting paths (showing non-404 results)...\n")
    
    accessible = []
    protected = []
    
    for path in paths_to_try:
        url = BASE_URL + path
        try:
            resp = session.get(url, headers=headers, timeout=5, allow_redirects=False)
            
            if resp.status_code == 404:
                continue
            
            location = resp.headers.get('Location', '')
            
            if resp.status_code == 200:
                # Check if it's actually public content
                content_len = len(resp.content)
                has_login_form = 'UserName' in resp.text or 'Password' in resp.text
                
                if has_login_form:
                    print(f"   🔒 {path}: 200 but contains login form")
                    protected.append(path)
                else:
                    print(f"   ✅ {path}: 200 OK ({content_len} bytes)")
                    accessible.append((path, content_len, resp.text[:500]))
                    
            elif resp.status_code in [301, 302]:
                if 'login' in location.lower():
                    print(f"   🔒 {path}: {resp.status_code} → {location} (protected)")
                    protected.append(path)
                else:
                    print(f"   ➡️  {path}: {resp.status_code} → {location}")
            else:
                print(f"   ❓ {path}: {resp.status_code}")
                
        except Exception as e:
            pass
    
    # Try specific competition IDs if we find patterns
    print("\n" + "-" * 60)
    print("Testing numbered paths (competition/event IDs)...")
    
    numbered_paths = [
        '/competition/{id}',
        '/event/{id}',
        '/meet/{id}',
        '/league/{id}',
        '/embed/{id}',
        '/results/{id}',
        '/live/{id}',
    ]
    
    for path_template in numbered_paths:
        for test_id in [1, 100, 1000, 10000]:
            path = path_template.replace('{id}', str(test_id))
            url = BASE_URL + path
            try:
                resp = session.get(url, headers=headers, timeout=3, allow_redirects=False)
                if resp.status_code not in [404, 302, 301]:
                    print(f"   {path}: {resp.status_code}")
                    if resp.status_code == 200:
                        accessible.append((path, len(resp.content), ''))
                elif resp.status_code in [301, 302]:
                    location = resp.headers.get('Location', '')
                    if 'login' not in location.lower():
                        print(f"   {path}: {resp.status_code} → {location}")
            except:
                pass
    
    # Summary
    print("\n" + "=" * 60)
    print("Summary")
    print("=" * 60)
    
    if accessible:
        print(f"\n✅ Found {len(accessible)} accessible page(s):")
        for path, size, preview in accessible:
            print(f"   - {path} ({size} bytes)")
            if preview:
                # Show title if available
                title_match = re.search(r'<title>([^<]+)</title>', preview, re.I)
                if title_match:
                    print(f"     Title: {title_match.group(1).strip()}")
    else:
        print("\n❌ No publicly accessible data pages found")
    
    print(f"\n🔒 {len(protected)} page(s) require login")
    
    return accessible


def test_embed_functionality():
    """Test if there's a public embed feature."""
    print("\n" + "=" * 60)
    print("Testing Embed/Widget Features")
    print("=" * 60)
    
    session = requests.Session()
    headers = {
        'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)',
    }
    
    # The JS bundle mentioned /embed/ - let's explore
    embed_paths = [
        '/embed',
        '/embed/schedule',
        '/embed/results', 
        '/embed/standings',
        '/embed/live',
        '/widget',
        '/public/embed',
    ]
    
    for path in embed_paths:
        url = BASE_URL + path
        try:
            resp = session.get(url, headers=headers, timeout=5)
            if resp.status_code != 404:
                print(f"   {path}: {resp.status_code} ({len(resp.content)} bytes)")
        except:
            pass


if __name__ == "__main__":
    accessible = search_public_pages()
    test_embed_functionality()
    
    print("\n" + "=" * 60)
    print("Conclusion")
    print("=" * 60)
    print("""
Based on this exploration:
1. Loglig appears to require login for all data access
2. There's no obvious public API
3. CAPTCHA protection on login makes automation difficult

Options to proceed:
A) Ask user for their Loglig credentials to test authenticated access
B) Use browser automation (Selenium/Playwright) to handle login with captcha
C) Contact Loglig about API access for integration
""")

