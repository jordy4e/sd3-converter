#!/usr/bin/env python3
"""
Deep exploration of Loglig website structure.
Looking for API endpoints and data sources.
"""

import requests
from bs4 import BeautifulSoup
import re
import json

BASE_URL = "https://loglig.com"
LOGIN_URL = f"{BASE_URL}/logineng"

def explore_page():
    """Deep exploration of page structure and resources."""
    print("=" * 60)
    print("Deep Exploration of Loglig Website")
    print("=" * 60)
    
    session = requests.Session()
    
    # Add realistic headers
    headers = {
        'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
        'Accept-Language': 'en-US,en;q=0.5,he;q=0.3',
    }
    
    print("\n1. Fetching login page...")
    response = session.get(LOGIN_URL, headers=headers, timeout=15)
    print(f"   Status: {response.status_code}")
    
    soup = BeautifulSoup(response.text, 'html.parser')
    
    # Find all external JavaScript files
    print("\n2. Finding JavaScript files...")
    scripts = soup.find_all('script', src=True)
    js_files = []
    for script in scripts:
        src = script.get('src', '')
        if src:
            if src.startswith('//'):
                src = 'https:' + src
            elif src.startswith('/'):
                src = BASE_URL + src
            elif not src.startswith('http'):
                src = BASE_URL + '/' + src
            js_files.append(src)
            print(f"   - {src}")
    
    # Find all CSS files (might contain version info)
    print("\n3. Finding CSS files...")
    links = soup.find_all('link', rel='stylesheet')
    for link in links:
        href = link.get('href', '')
        if href:
            print(f"   - {href}")
    
    # Look for Angular/React/Vue signatures
    print("\n4. Framework detection...")
    html = response.text
    frameworks = []
    if 'ng-app' in html or 'angular' in html.lower():
        frameworks.append('Angular')
    if 'react' in html.lower() or '__REACT' in html:
        frameworks.append('React')
    if 'vue' in html.lower() or 'v-model' in html:
        frameworks.append('Vue')
    if 'knockout' in html.lower() or 'data-bind' in html:
        frameworks.append('Knockout')
    if 'jquery' in html.lower():
        frameworks.append('jQuery')
    
    if frameworks:
        print(f"   Detected: {', '.join(frameworks)}")
    else:
        print("   No common framework signatures detected")
    
    # Extract all URLs from inline scripts
    print("\n5. Extracting URLs from inline scripts...")
    inline_scripts = soup.find_all('script', src=False)
    found_urls = set()
    for script in inline_scripts:
        if script.string:
            # Find URLs in JavaScript
            urls = re.findall(r'["\']((https?://|/)[^"\'<>\s]+)["\']', script.string)
            for url_match in urls:
                url = url_match[0]
                if 'loglig' in url or url.startswith('/'):
                    found_urls.add(url)
    
    if found_urls:
        for url in sorted(found_urls):
            print(f"   - {url}")
    else:
        print("   No internal URLs found in inline scripts")
    
    # Try to fetch and analyze main JavaScript files
    print("\n6. Analyzing JavaScript files for API endpoints...")
    api_patterns = [
        r'["\'](?:api|Api|API)[/\w-]+["\']',
        r'["\'](?:/[a-zA-Z]+/)+["\']',
        r'\.(?:get|post|put|delete)\s*\(\s*["\'][^"\']+["\']',
        r'fetch\s*\(\s*["\'][^"\']+["\']',
        r'ajax.*url["\s:]+["\'][^"\']+["\']',
    ]
    
    for js_url in js_files[:5]:  # Limit to first 5 JS files
        try:
            if 'loglig' in js_url:
                print(f"\n   Fetching: {js_url}")
                js_response = session.get(js_url, headers=headers, timeout=10)
                if js_response.status_code == 200:
                    js_content = js_response.text
                    
                    # Look for API patterns
                    found_apis = set()
                    for pattern in api_patterns:
                        matches = re.findall(pattern, js_content, re.IGNORECASE)
                        for match in matches:
                            if len(match) > 3 and len(match) < 100:
                                found_apis.add(match)
                    
                    if found_apis:
                        print(f"   Found {len(found_apis)} potential API references:")
                        for api in sorted(found_apis)[:15]:
                            print(f"      - {api}")
        except Exception as e:
            print(f"   Error fetching {js_url}: {e}")
    
    # Check if there's a public competition/events page
    print("\n7. Looking for public pages...")
    public_paths = [
        '/events',
        '/competitions',
        '/meets',
        '/schedule',
        '/results',
        '/swimming',
        '/swim',
        '/leagues',
        '/teams',
    ]
    
    for path in public_paths:
        url = BASE_URL + path
        try:
            resp = session.get(url, headers=headers, timeout=5, allow_redirects=False)
            if resp.status_code in [200, 301, 302]:
                location = resp.headers.get('Location', '')
                print(f"   {path}: {resp.status_code} {location}")
        except:
            pass
    
    # Check Hebrew version
    print("\n8. Testing Hebrew login page...")
    heb_response = session.get(BASE_URL + '/login', headers=headers, timeout=10)
    print(f"   Hebrew login: {heb_response.status_code}")
    
    print("\n" + "=" * 60)
    print("Exploration Complete")
    print("=" * 60)
    
    return session


if __name__ == "__main__":
    explore_page()

