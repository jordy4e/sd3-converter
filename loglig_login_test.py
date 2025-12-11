#!/usr/bin/env python3
"""
Test login to Loglig with user credentials.
Usage: python3 loglig_login_test.py <username> <password>
"""

import requests
from bs4 import BeautifulSoup
import sys
import re
import json

BASE_URL = "https://loglig.com"
LOGIN_URL = f"{BASE_URL}/logineng"

def test_login(username, password):
    """Test login with provided credentials."""
    print("=" * 60)
    print("Loglig Login Test")
    print("=" * 60)
    
    session = requests.Session()
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
        'Accept-Language': 'en-US,en;q=0.5,he;q=0.3',
        'Referer': LOGIN_URL,
    }
    
    print("\n1. Fetching login page...")
    login_page = session.get(LOGIN_URL, headers=headers, timeout=15)
    print(f"   Status: {login_page.status_code}")
    
    # Parse the login page
    soup = BeautifulSoup(login_page.text, 'html.parser')
    
    # Look for hidden fields (CSRF tokens, etc.)
    form = soup.find('form')
    hidden_fields = {}
    if form:
        for hidden in form.find_all('input', type='hidden'):
            name = hidden.get('name')
            value = hidden.get('value', '')
            if name:
                hidden_fields[name] = value
                print(f"   Found hidden field: {name}")
    
    # Check for CAPTCHA
    captcha_present = False
    if 'captcha' in login_page.text.lower():
        print("   ⚠️  CAPTCHA detected on page")
        captcha_img = soup.find('img', {'id': re.compile('captcha', re.I)})
        captcha_input = soup.find('input', {'name': re.compile('captcha', re.I)})
        if captcha_img or captcha_input:
            captcha_present = True
            print("   ⚠️  Active CAPTCHA field found - this may block login")
    
    # Prepare login data
    login_data = {
        'UserName': username,
        'Password': password,
        **hidden_fields
    }
    
    # Try to find the actual form action
    form_action = LOGIN_URL
    if form and form.get('action'):
        action = form.get('action')
        if action.startswith('/'):
            form_action = BASE_URL + action
        elif not action.startswith('http'):
            form_action = BASE_URL + '/' + action
    
    print(f"\n2. Attempting login to {form_action}...")
    print(f"   Username: {username}")
    print(f"   Password: {'*' * len(password)}")
    
    # Add form-specific headers
    headers['Content-Type'] = 'application/x-www-form-urlencoded'
    headers['Origin'] = BASE_URL
    
    try:
        login_response = session.post(
            form_action,
            data=login_data,
            headers=headers,
            timeout=15,
            allow_redirects=True
        )
        
        print(f"\n   Response Status: {login_response.status_code}")
        print(f"   Final URL: {login_response.url}")
        
        # Show cookies we got
        print(f"   Cookies: {len(session.cookies)} cookie(s) received")
        for cookie in session.cookies:
            print(f"      - {cookie.name}: {cookie.value[:20]}..." if len(cookie.value) > 20 else f"      - {cookie.name}: {cookie.value}")
        
        # Check if login was successful
        page_text = login_response.text.lower()
        page_soup = BeautifulSoup(login_response.text, 'html.parser')
        
        # Check for failure indicators
        login_failed_indicators = [
            'invalid', 'incorrect', 'wrong', 'failed', 
            'שגיאה', 'נכשל', 'שגוי', 'לא תקין'
        ]
        
        # Check if we're still on login page
        still_on_login = 'UserName' in login_response.text and 'Password' in login_response.text
        is_failed = any(ind in page_text for ind in login_failed_indicators)
        
        # Try to find error messages
        error_msgs = []
        for cls in ['error', 'alert', 'warning', 'validation']:
            for el in page_soup.find_all(['div', 'span', 'p'], class_=re.compile(cls, re.I)):
                text = el.get_text(strip=True)
                if text and len(text) > 3:
                    error_msgs.append(text)
        
        if error_msgs:
            print("\n   Messages found on page:")
            for msg in error_msgs[:5]:
                print(f"      - {msg[:100]}")
        
        if still_on_login:
            print("\n❌ Login FAILED - still on login page")
            
            # Show a sample of the page for debugging
            print("\n   Page excerpt (for debugging):")
            body = page_soup.find('body')
            if body:
                text = body.get_text(' ', strip=True)[:500]
                print(f"   {text}...")
            
            return None
            
        elif 'logout' in page_text or 'signout' in page_text or 'התנתק' in page_text:
            print("\n✅ Login SUCCESSFUL! (Found logout link)")
            return explore_authenticated(session, headers)
            
        else:
            print("\n❓ Login status unclear - let's check by accessing protected page")
            
            # Try to access a protected page
            test_page = session.get(BASE_URL + '/Home', headers=headers, timeout=10)
            if 'login' not in test_page.url.lower():
                print("✅ Can access protected pages - Login SUCCESSFUL!")
                return explore_authenticated(session, headers)
            else:
                print("❌ Redirected to login - Login FAILED")
                return None
            
    except Exception as e:
        print(f"\n❌ Login error: {e}")
        import traceback
        traceback.print_exc()
        return None


def explore_authenticated(session, headers):
    """Explore what data is available after login."""
    print("\n" + "=" * 60)
    print("Exploring Authenticated Access")
    print("=" * 60)
    
    endpoints_to_try = [
        ('/', 'Home'),
        ('/Home', 'Home'),
        ('/Events', 'Events'),
        ('/Competitions', 'Competitions'),
        ('/Swimming', 'Swimming'),
        ('/Meets', 'Meets'),
        ('/Schedule', 'Schedule'),
        ('/Results', 'Results'),
        ('/Teams', 'Teams'),
        ('/Clubs', 'Clubs'),
        ('/Export', 'Export'),
        ('/Reports', 'Reports'),
    ]
    
    accessible = []
    
    print("\n1. Testing main endpoints...")
    
    for endpoint, name in endpoints_to_try:
        url = BASE_URL + endpoint
        try:
            resp = session.get(url, headers=headers, timeout=10, allow_redirects=True)
            if resp.status_code == 200 and 'login' not in resp.url.lower():
                page_soup = BeautifulSoup(resp.text, 'html.parser')
                title = page_soup.title.string if page_soup.title else 'No title'
                title = title.strip()[:50]
                
                # Count data elements
                tables = len(page_soup.find_all('table'))
                links = len(page_soup.find_all('a'))
                
                print(f"   ✅ {endpoint}: {title} (tables:{tables}, links:{links})")
                accessible.append((endpoint, resp.text))
            else:
                print(f"   ❌ {endpoint}: inaccessible")
        except Exception as e:
            print(f"   ❌ {endpoint}: {e}")
    
    # If we found events/competitions, try to extract some data
    print("\n2. Looking for competition/event data...")
    
    for endpoint, content in accessible:
        if 'event' in endpoint.lower() or 'competition' in endpoint.lower():
            soup = BeautifulSoup(content, 'html.parser')
            
            # Look for event links
            event_links = soup.find_all('a', href=re.compile(r'event|competition|meet', re.I))
            if event_links:
                print(f"\n   Found {len(event_links)} event/competition links in {endpoint}:")
                for link in event_links[:10]:
                    href = link.get('href', '')
                    text = link.get_text(strip=True)[:50]
                    print(f"      - {text}: {href}")
    
    # Look for export functionality
    print("\n3. Looking for export/download features...")
    
    for endpoint, content in accessible:
        soup = BeautifulSoup(content, 'html.parser')
        
        export_keywords = ['export', 'download', 'excel', 'csv', 'pdf', 'print', 'ייצוא', 'הורדה']
        for keyword in export_keywords:
            elements = soup.find_all(['a', 'button'], string=re.compile(keyword, re.I))
            elements += soup.find_all(['a', 'button'], href=re.compile(keyword, re.I)) if keyword != 'הורדה' else []
            
            for el in elements:
                href = el.get('href', el.get('onclick', ''))
                text = el.get_text(strip=True)
                print(f"   Found in {endpoint}: '{text}' -> {href[:80]}")
    
    print(f"\n📊 Total accessible endpoints: {len(accessible)}")
    
    return session


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("Usage: python3 loglig_login_test.py <username> <password>")
        print("\nExample:")
        print("  python3 loglig_login_test.py myemail@example.com mypassword123")
        sys.exit(1)
    
    username = sys.argv[1]
    password = sys.argv[2]
    
    session = test_login(username, password)
    
    if session:
        print("\n" + "=" * 60)
        print("✅ Session established successfully!")
        print("=" * 60)
    else:
        print("\n" + "=" * 60)
        print("❌ Could not establish authenticated session.")
        print("=" * 60)
