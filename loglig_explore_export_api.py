#!/usr/bin/env python3
"""
🔒 SAFE READ-ONLY: Deep exploration of the Export to Clock API

Usage: python3 loglig_explore_export_api.py <league_id>

⚠️ SAFETY: Only GET requests, analyzing code structure
"""

import requests
from bs4 import BeautifulSoup
import sys
import os
import pickle
import re
import json
from datetime import datetime

BASE_URL = "https://loglig.com"
HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36',
    'Accept': 'text/html, application/javascript, */*',
    'Accept-Language': 'he-IL,he;q=0.9,en-US;q=0.8,en;q=0.7',
}

SCRIPT_DIR = os.path.dirname(__file__)
SESSION_FILE = os.path.join(SCRIPT_DIR, '.loglig_session.pkl')
OUTPUT_DIR = os.path.join(SCRIPT_DIR, 'loglig_api_analysis')


def load_session():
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


def analyze_swimming_disciplines_page(session, league_id):
    """Analyze the Swimming Disciplines page for export functionality."""
    
    print("=" * 70)
    print(f"🔍 Analyzing Export-to-Clock Implementation")
    print("=" * 70)
    
    url = f"{BASE_URL}/Leagues/SwimmingDisciplines?leagueId={league_id}"
    print(f"\nFetching: {url}\n")
    
    response = session.get(url, headers=HEADERS, timeout=30)
    
    if 'login' in response.url.lower():
        print("❌ Session expired")
        return
    
    soup = BeautifulSoup(response.text, 'html.parser')
    html = response.text
    
    # 1. Find all export-related links
    print("📥 Export Links Found:")
    print("-" * 50)
    
    export_keywords = ['export', 'watch', 'clock', 'timer', 'שעון', 'ייצא', 'יצא', 'download', 'הורד']
    
    for a in soup.find_all('a', href=True):
        href = a.get('href', '')
        text = a.get_text(strip=True)
        onclick = a.get('onclick', '')
        
        if any(kw in href.lower() or kw in text.lower() or kw in onclick.lower() for kw in export_keywords):
            print(f"\n   📄 Text: {text}")
            print(f"      href: {href}")
            if onclick:
                print(f"      onclick: {onclick[:100]}")
    
    # 2. Find JavaScript functions related to export
    print("\n\n📜 JavaScript Export Functions:")
    print("-" * 50)
    
    scripts = soup.find_all('script')
    
    export_functions = []
    for script in scripts:
        if script.string:
            text = script.string
            
            # Look for export-related functions
            patterns = [
                r'function\s+(\w*[Ee]xport\w*)\s*\([^)]*\)\s*\{[^}]+\}',
                r'function\s+(\w*[Ww]atch\w*)\s*\([^)]*\)\s*\{[^}]+\}',
                r'function\s+(\w*[Cc]lock\w*)\s*\([^)]*\)\s*\{[^}]+\}',
                r'(\w+)\s*=\s*function\s*\([^)]*\)\s*\{[^}]*[Ee]xport[^}]*\}',
            ]
            
            for pattern in patterns:
                matches = re.findall(pattern, text, re.DOTALL)
                for match in matches:
                    export_functions.append(match)
                    print(f"   Found function: {match}")
            
            # Look for AJAX calls to export endpoints
            ajax_patterns = [
                r'(\.ajax|\.get|\.post|fetch)\s*\(\s*["\']([^"\']*[Ee]xport[^"\']*)["\']',
                r'(\.ajax|\.get|\.post|fetch)\s*\(\s*["\']([^"\']*[Ww]atch[^"\']*)["\']',
                r'url\s*:\s*["\']([^"\']*[Ee]xport[^"\']*)["\']',
                r'url\s*:\s*["\']([^"\']*[Ww]atch[^"\']*)["\']',
            ]
            
            for pattern in ajax_patterns:
                matches = re.findall(pattern, text, re.I)
                for match in matches:
                    url_found = match[1] if isinstance(match, tuple) else match
                    print(f"   AJAX call to: {url_found}")
    
    # 3. Look for inline JavaScript with export logic
    print("\n\n📜 Inline Export Logic:")
    print("-" * 50)
    
    # Search for export URLs in the entire HTML
    export_url_pattern = r'["\']([^"\']*(?:Export|Watch|Clock|Timer)[^"\']*)["\']'
    export_urls = re.findall(export_url_pattern, html, re.I)
    
    unique_urls = sorted(set(export_urls))
    for url in unique_urls:
        if len(url) > 5 and ('/' in url or 'leagueId' in url.lower()):
            print(f"   {url}")
    
    # 4. Find form actions related to export
    print("\n\n📝 Export Forms:")
    print("-" * 50)
    
    for form in soup.find_all('form'):
        action = form.get('action', '')
        if any(kw in action.lower() for kw in export_keywords):
            method = form.get('method', 'GET')
            form_id = form.get('id', 'unnamed')
            print(f"\n   Form: {form_id}")
            print(f"   Action: {action}")
            print(f"   Method: {method}")
            
            # List inputs
            inputs = form.find_all(['input', 'select'])
            for inp in inputs:
                inp_name = inp.get('name', inp.get('id', ''))
                inp_type = inp.get('type', inp.name)
                inp_value = inp.get('value', '')[:50]
                if inp_name:
                    print(f"      {inp_type}: {inp_name} = {inp_value}")
    
    # 5. Look for button onclick handlers
    print("\n\n🔘 Export Buttons:")
    print("-" * 50)
    
    for btn in soup.find_all(['button', 'input', 'a'], onclick=True):
        onclick = btn.get('onclick', '')
        if any(kw in onclick.lower() for kw in export_keywords):
            text = btn.get_text(strip=True) or btn.get('value', '')
            print(f"\n   Button: {text}")
            print(f"   onclick: {onclick[:200]}")
    
    # 6. Download and analyze main JS files
    print("\n\n📦 Analyzing External JS Files:")
    print("-" * 50)
    
    js_files = []
    for script in soup.find_all('script', src=True):
        src = script.get('src', '')
        if 'loglig' in src and 'bundle' not in src.lower():
            if src.startswith('/'):
                js_files.append(BASE_URL + src)
            elif not src.startswith('http'):
                js_files.append(BASE_URL + '/' + src)
    
    for js_url in js_files[:3]:
        print(f"\n   Fetching: {js_url}")
        try:
            js_response = session.get(js_url, headers=HEADERS, timeout=10)
            if js_response.status_code == 200:
                js_text = js_response.text
                
                # Look for export-related code
                export_sections = []
                for pattern in [r'[Ee]xport\w*ToElectronicWatch', r'[Ee]xport\w*To\w*', r'Lst\w+\.txt']:
                    matches = re.findall(f'.{{0,100}}{pattern}.{{0,100}}', js_text)
                    for match in matches[:3]:
                        clean_match = match.replace('\n', ' ').strip()
                        if clean_match not in export_sections:
                            export_sections.append(clean_match)
                            print(f"      {clean_match[:150]}")
        except Exception as e:
            print(f"      Error: {e}")
    
    return soup


def explore_export_endpoints(session, league_id):
    """Test different export endpoint variations."""
    
    print("\n\n" + "=" * 70)
    print("🔬 Testing Export Endpoint Variations")
    print("=" * 70)
    
    # Different export endpoints to test
    endpoints = [
        # Known working endpoints
        (f"/Leagues/ExportStartListToElectronicWatch?leagueId={league_id}", "Start List Export"),
        (f"/Leagues/ExportEntryListToElectronicWatch?leagueId={league_id}", "Entry List Export"),
        (f"/Leagues/ExportCompetitionToElectronicWatch?leagueId={league_id}", "Competition Export"),
        
        # Possible variations
        (f"/Leagues/ExportToElectronicWatch?leagueId={league_id}", "Generic Export"),
        (f"/Leagues/ExportToOmega?leagueId={league_id}", "Omega Export"),
        (f"/Leagues/ExportToSwissTiming?leagueId={league_id}", "Swiss Timing Export"),
        (f"/Leagues/ExportToColorado?leagueId={league_id}", "Colorado Export"),
        (f"/Leagues/ExportToCTS?leagueId={league_id}", "CTS Export"),
        (f"/Leagues/ExportToHyTek?leagueId={league_id}", "Hy-Tek Export"),
        (f"/Leagues/ExportToSD3?leagueId={league_id}", "SD3 Export"),
        (f"/Leagues/ExportToSDIF?leagueId={league_id}", "SDIF Export"),
        (f"/Leagues/ExportToLenex?leagueId={league_id}", "Lenex Export"),
        
        # Different format options
        (f"/Leagues/ExportStartList?leagueId={league_id}&format=txt", "Start List TXT"),
        (f"/Leagues/ExportStartList?leagueId={league_id}&format=csv", "Start List CSV"),
        (f"/Leagues/ExportStartList?leagueId={league_id}&format=xml", "Start List XML"),
        
        # Import endpoints (to understand structure)
        (f"/Leagues/ImportElecWatchFileStart?leagueId={league_id}", "Import Watch File (page)"),
    ]
    
    results = []
    
    for endpoint, desc in endpoints:
        url = BASE_URL + endpoint
        try:
            response = session.get(url, headers=HEADERS, timeout=5, allow_redirects=False)
            
            status = response.status_code
            content_type = response.headers.get('Content-Type', '')[:40]
            content_disp = response.headers.get('Content-Disposition', '')
            size = len(response.content)
            
            if status == 200:
                if 'attachment' in content_disp or size > 100:
                    emoji = "✅"
                    results.append((endpoint, desc, content_disp))
                else:
                    emoji = "📄"
            elif status == 302:
                emoji = "➡️"
            elif status == 404:
                emoji = "❌"
            else:
                emoji = "❓"
            
            print(f"\n   {emoji} {desc}")
            print(f"      Status: {status}, Type: {content_type}, Size: {size}")
            if content_disp:
                print(f"      Filename: {content_disp}")
                
        except Exception as e:
            print(f"\n   ⚠️ {desc}: {e}")
    
    return results


def main():
    league_id = sys.argv[1] if len(sys.argv) > 1 else "13323"
    
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    
    session = load_session()
    if not session:
        print("❌ No saved session")
        return
    
    print("✅ Session loaded!\n")
    
    # Analyze the page
    analyze_swimming_disciplines_page(session, league_id)
    
    # Test export endpoints
    results = explore_export_endpoints(session, league_id)
    
    # Summary
    print("\n\n" + "=" * 70)
    print("📊 SUMMARY: Working Export Endpoints")
    print("=" * 70)
    
    for endpoint, desc, filename in results:
        print(f"\n   ✅ {desc}")
        print(f"      Endpoint: {endpoint}")
        print(f"      Filename: {filename}")
    
    print("\n💾 Analysis complete!")


if __name__ == "__main__":
    main()

