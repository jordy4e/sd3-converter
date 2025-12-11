#!/usr/bin/env python3
"""
Demo script to test connectivity to Loglig website.
This is a proof-of-concept to see if we can fetch data.
"""

import requests
from bs4 import BeautifulSoup
import json

# Loglig URLs
BASE_URL = "https://loglig.com"
LOGIN_URL = f"{BASE_URL}/logineng"

def test_connectivity():
    """Test basic connectivity to Loglig."""
    print("=" * 50)
    print("Testing Loglig Connectivity")
    print("=" * 50)
    
    try:
        # Test 1: Can we reach the login page?
        print("\n1. Testing connection to login page...")
        response = requests.get(LOGIN_URL, timeout=10)
        print(f"   Status Code: {response.status_code}")
        print(f"   Content-Type: {response.headers.get('Content-Type', 'N/A')}")
        print(f"   Response Size: {len(response.content)} bytes")
        
        if response.status_code == 200:
            print("   ✅ Successfully connected to Loglig!")
            
            # Parse the HTML
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Find the login form
            print("\n2. Analyzing login page structure...")
            
            # Look for forms
            forms = soup.find_all('form')
            print(f"   Found {len(forms)} form(s)")
            
            for i, form in enumerate(forms):
                print(f"\n   Form {i+1}:")
                print(f"   - Action: {form.get('action', 'N/A')}")
                print(f"   - Method: {form.get('method', 'N/A')}")
                
                # Find input fields
                inputs = form.find_all('input')
                print(f"   - Input fields: {len(inputs)}")
                for inp in inputs:
                    inp_type = inp.get('type', 'text')
                    inp_name = inp.get('name', 'N/A')
                    inp_id = inp.get('id', 'N/A')
                    print(f"     * {inp_type}: name={inp_name}, id={inp_id}")
            
            # Look for JavaScript/AJAX endpoints
            print("\n3. Looking for API endpoints in scripts...")
            scripts = soup.find_all('script')
            print(f"   Found {len(scripts)} script tag(s)")
            
            # Check for any inline scripts that might reveal API endpoints
            api_hints = []
            for script in scripts:
                if script.string:
                    text = script.string
                    if 'api' in text.lower() or 'ajax' in text.lower() or 'fetch' in text.lower():
                        # Extract potential URLs
                        import re
                        urls = re.findall(r'["\']([^"\']*(?:api|login|auth)[^"\']*)["\']', text, re.I)
                        api_hints.extend(urls)
            
            if api_hints:
                print("   Potential API endpoints found:")
                for hint in set(api_hints)[:10]:  # Limit to first 10
                    print(f"     - {hint}")
            else:
                print("   No obvious API endpoints found in inline scripts")
            
            # Check response headers for useful info
            print("\n4. Response Headers Analysis:")
            interesting_headers = ['Server', 'X-Powered-By', 'Set-Cookie', 'Content-Security-Policy']
            for header in interesting_headers:
                value = response.headers.get(header)
                if value:
                    # Truncate long values
                    if len(str(value)) > 80:
                        value = str(value)[:80] + "..."
                    print(f"   {header}: {value}")
            
            return True
        else:
            print(f"   ❌ Failed with status code: {response.status_code}")
            return False
            
    except requests.exceptions.Timeout:
        print("   ❌ Connection timed out")
        return False
    except requests.exceptions.ConnectionError as e:
        print(f"   ❌ Connection error: {e}")
        return False
    except Exception as e:
        print(f"   ❌ Unexpected error: {e}")
        return False


def test_api_discovery():
    """Try to discover API endpoints."""
    print("\n" + "=" * 50)
    print("API Discovery")
    print("=" * 50)
    
    # Common API paths to try
    common_paths = [
        '/api',
        '/api/v1',
        '/api/login',
        '/api/auth',
        '/api/events',
        '/api/competitions',
        '/api/meets',
        '/rest',
        '/graphql',
    ]
    
    print("\nTesting common API paths...")
    
    for path in common_paths:
        url = BASE_URL + path
        try:
            response = requests.get(url, timeout=5)
            status = response.status_code
            content_type = response.headers.get('Content-Type', '')
            
            if status != 404:
                print(f"   {path}: {status} ({content_type[:30]})")
        except:
            pass


if __name__ == "__main__":
    # First install required packages
    print("Note: This script requires 'requests' and 'beautifulsoup4' packages")
    print("Install with: pip install requests beautifulsoup4")
    print()
    
    success = test_connectivity()
    
    if success:
        test_api_discovery()
    
    print("\n" + "=" * 50)
    print("Demo Complete")
    print("=" * 50)


