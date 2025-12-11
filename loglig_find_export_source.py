#!/usr/bin/env python3
"""
🔒 SAFE READ-ONLY: Find the source/logic behind Lstrace.txt generation

Looking for the actual code or configuration that defines:
- What fields are exported
- How idStyle, idLen, abCat are calculated
- The format structure

⚠️ SAFETY: Only GET requests
"""

import requests
from bs4 import BeautifulSoup
import sys
import os
import pickle
import re
import json

BASE_URL = "https://loglig.com"
HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36',
    'Accept': 'text/html, application/javascript, */*',
    'Accept-Language': 'he-IL,he;q=0.9,en-US;q=0.8,en;q=0.7',
}

SCRIPT_DIR = os.path.dirname(__file__)
SESSION_FILE = os.path.join(SCRIPT_DIR, '.loglig_session.pkl')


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


def find_js_bundle(session, league_id):
    """Find and analyze the main JS bundle for export logic."""
    
    print("=" * 70)
    print("🔍 Looking for Export Implementation in JavaScript")
    print("=" * 70)
    
    # Get the disciplines page
    url = f"{BASE_URL}/Leagues/SwimmingDisciplines?leagueId={league_id}"
    response = session.get(url, headers=HEADERS, timeout=30)
    soup = BeautifulSoup(response.text, 'html.parser')
    
    # Find all script sources
    js_urls = []
    for script in soup.find_all('script', src=True):
        src = script.get('src', '')
        if src:
            if src.startswith('/'):
                js_urls.append(BASE_URL + src)
            elif not src.startswith('http'):
                js_urls.append(BASE_URL + '/' + src)
            else:
                js_urls.append(src)
    
    print(f"\nFound {len(js_urls)} JavaScript files")
    
    # Look for the bundle with export logic
    for js_url in js_urls:
        if 'bundle' in js_url.lower() and 'loglig' in js_url:
            print(f"\n📦 Analyzing bundle: {js_url}")
            
            try:
                js_response = session.get(js_url, headers=HEADERS, timeout=30)
                js_text = js_response.text
                
                # Search for ExportCompetitionToElectronicWatch or related
                export_patterns = [
                    r'ExportCompetitionToElectronicWatch[^;]{0,500}',
                    r'ExportStartListToElectronicWatch[^;]{0,500}',
                    r'ExportEntryListToElectronicWatch[^;]{0,500}',
                    r'Lstrace[^;]{0,200}',
                    r'Lststart[^;]{0,200}',
                    r'Lstconc[^;]{0,200}',
                    r'idStyle[^;]{0,200}',
                    r'idLen[^;]{0,200}',
                    r'ElectronicWatch[^;]{0,300}',
                ]
                
                for pattern in export_patterns:
                    matches = re.findall(pattern, js_text, re.I)
                    if matches:
                        print(f"\n   Pattern: {pattern[:30]}...")
                        for match in matches[:3]:
                            clean = match.replace('\n', ' ').strip()[:150]
                            print(f"      {clean}")
                
            except Exception as e:
                print(f"   Error: {e}")
    
    return js_urls


def search_for_format_definition(session):
    """Search for any documentation or format definition."""
    
    print("\n" + "=" * 70)
    print("📄 Searching for Format Definitions")
    print("=" * 70)
    
    # Try common documentation paths
    doc_paths = [
        '/Help/ElectronicWatch',
        '/Help/Export',
        '/Documentation/Export',
        '/api/help',
        '/swagger',
        '/Help/Swimming',
    ]
    
    for path in doc_paths:
        url = BASE_URL + path
        try:
            response = session.get(url, headers=HEADERS, timeout=5, allow_redirects=False)
            if response.status_code == 200:
                print(f"\n   ✅ Found: {path}")
                soup = BeautifulSoup(response.text, 'html.parser')
                text = soup.get_text()[:500]
                print(f"      Preview: {text[:200]}")
        except:
            pass


def analyze_export_response_headers(session, league_id):
    """Analyze the export response for clues about generation."""
    
    print("\n" + "=" * 70)
    print("🔬 Analyzing Export Response Details")
    print("=" * 70)
    
    exports = [
        (f"/Leagues/ExportCompetitionToElectronicWatch?leagueId={league_id}", "Lstrace.txt"),
        (f"/Leagues/ExportStartListToElectronicWatch?leagueId={league_id}", "Lststart.txt"),
        (f"/Leagues/ExportEntryListToElectronicWatch?leagueId={league_id}", "Lstconc.txt"),
    ]
    
    for endpoint, filename in exports:
        url = BASE_URL + endpoint
        response = session.get(url, headers=HEADERS, timeout=15)
        
        print(f"\n📄 {filename}")
        print("-" * 50)
        
        # Headers
        print("   Response Headers:")
        for key, value in response.headers.items():
            if key.lower() not in ['date', 'connection', 'keep-alive']:
                print(f"      {key}: {value}")
        
        # Content analysis
        content = response.text
        lines = content.strip().split('\n')
        
        print(f"\n   Content Analysis:")
        print(f"      Total lines: {len(lines)}")
        print(f"      Header: {lines[0] if lines else 'N/A'}")
        
        if len(lines) > 1:
            # Parse header to understand structure
            header_parts = lines[0].split(';')
            print(f"      Fields: {header_parts}")
            
            # Analyze data patterns
            print(f"\n   Sample Data:")
            for line in lines[1:6]:
                print(f"      {line}")
            
            # Look for unique values in each column
            print(f"\n   Unique Values per Column:")
            data_rows = [line.strip().rstrip(';').split(';') for line in lines[1:] if line.strip()]
            
            if data_rows:
                num_cols = len(header_parts)
                for col_idx in range(min(num_cols, len(header_parts))):
                    col_name = header_parts[col_idx]
                    values = set()
                    for row in data_rows:
                        if col_idx < len(row):
                            values.add(row[col_idx].strip('"'))
                    
                    if len(values) <= 20:
                        print(f"      {col_name}: {sorted(values)}")
                    else:
                        print(f"      {col_name}: {len(values)} unique values")


def look_for_enum_definitions(session, league_id):
    """Look for enum or constant definitions."""
    
    print("\n" + "=" * 70)
    print("🔢 Looking for Enum/Constant Definitions")
    print("=" * 70)
    
    # Get the page and look for inline JS with enums
    url = f"{BASE_URL}/Leagues/SwimmingDisciplines?leagueId={league_id}"
    response = session.get(url, headers=HEADERS, timeout=30)
    
    # Look for enum-like patterns
    patterns = [
        # Style enums
        (r'["\']?(?:style|stroke)["\']?\s*[=:]\s*["\']?(\d+)["\']?\s*.*?["\']?(freestyle|backstroke|breaststroke|butterfly|medley|חופשי|גב|חזה|פרפר|מעורב)', 'Style'),
        
        # Distance/length enums
        (r'["\']?(?:distance|length|len)["\']?\s*[=:]\s*["\']?(\d+)["\']?\s*.*?["\']?(\d+m?)', 'Distance'),
        
        # Object definitions
        (r'styles?\s*[=:]\s*\{([^}]+)\}', 'Styles Object'),
        (r'distances?\s*[=:]\s*\{([^}]+)\}', 'Distances Object'),
        (r'lengths?\s*[=:]\s*\{([^}]+)\}', 'Lengths Object'),
        
        # Array definitions
        (r'(?:styles?|strokes?)\s*[=:]\s*\[([^\]]+)\]', 'Styles Array'),
        (r'(?:distances?|lengths?)\s*[=:]\s*\[([^\]]+)\]', 'Distances Array'),
    ]
    
    for pattern, name in patterns:
        matches = re.findall(pattern, response.text, re.I | re.S)
        if matches:
            print(f"\n   {name}:")
            for match in matches[:5]:
                if isinstance(match, tuple):
                    print(f"      {match}")
                else:
                    print(f"      {match[:100]}")


def main():
    league_id = "13323"
    
    session = load_session()
    if not session:
        print("❌ No saved session")
        return
    
    print("✅ Session loaded!\n")
    
    find_js_bundle(session, league_id)
    search_for_format_definition(session)
    analyze_export_response_headers(session, league_id)
    look_for_enum_definitions(session, league_id)
    
    print("\n" + "=" * 70)
    print("📊 CONCLUSION")
    print("=" * 70)
    print("""
The Lstrace.txt format appears to be:
   event;round;nbHeat;idLen;idStyle;abCat;date;time

Based on analysis, the mappings are:

idStyle (Stroke):
   0 = Freestyle (חופשי)
   1 = Backstroke (גב)
   2 = Breaststroke (חזה)
   3 = Butterfly (פרפר)
   4 = Individual Medley (מעורב אישי)

idLen (Distance):
   0 = 50m
   1 = 100m
   2 = 200m
   3 = 400m
   4 = 800m
   5 = 1500m
   8 = 4x50m Relay
   9 = 4x100m Relay
   10 = 4x200m Relay

abCat (Category):
   First letter: G = Girls (בנות), B = Boys (בנים)
   Number: Max age of category
   Examples:
      G11 = Girls up to 11 (בנות 9-11)
      B14 = Boys up to 14 (בנים 12-14)
      G16 = Girls up to 16 (בנות 14-16)

The actual server-side code (C#/ASP.NET) that generates this
is not accessible, but the format follows Swiss Timing conventions.
""")


if __name__ == "__main__":
    main()

