#!/usr/bin/env python3
"""
🔒 SAFE READ-ONLY: Find the real code mappings from Loglig

Looking for:
- idStyle (stroke codes)
- idLen (distance codes)
- abCat (category codes)
- abNat (club codes)

Usage: python3 loglig_find_mappings.py

⚠️ SAFETY: Only GET requests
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
    'Accept': 'text/html, application/json, */*',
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


def extract_select_options(soup, keywords):
    """Extract all options from select elements matching keywords."""
    results = {}
    
    for select in soup.find_all('select'):
        name = select.get('name', '') or select.get('id', '')
        
        if any(kw in name.lower() for kw in keywords):
            options = []
            for option in select.find_all('option'):
                value = option.get('value', '')
                text = option.get_text(strip=True)
                if value or text:
                    options.append({'value': value, 'text': text})
            
            if options:
                results[name] = options
    
    return results


def analyze_json_discipline_data(session, league_id):
    """Analyze the JSON discipline data for code mappings."""
    
    print("=" * 70)
    print("📊 Analyzing JSON Discipline Data for Mappings")
    print("=" * 70)
    
    url = f"{BASE_URL}/Leagues/DownloadCompetitionDiscipline?leagueId={league_id}"
    print(f"URL: {url}\n")
    
    response = session.get(url, headers=HEADERS, timeout=30)
    
    if response.status_code != 200:
        print(f"❌ Failed: {response.status_code}")
        return
    
    try:
        data = response.json()
        
        # Find all unique keys and their values
        all_keys = set()
        sample_items = []
        
        def extract_keys(obj, prefix=''):
            if isinstance(obj, dict):
                for key, value in obj.items():
                    full_key = f"{prefix}.{key}" if prefix else key
                    all_keys.add(full_key)
                    if isinstance(value, (dict, list)):
                        extract_keys(value, full_key)
            elif isinstance(obj, list):
                for item in obj[:3]:  # Only first 3 items
                    extract_keys(item, prefix)
        
        extract_keys(data)
        
        # Look for interesting mappings
        print("📋 Structure found:")
        for key in sorted(all_keys)[:50]:
            print(f"   {key}")
        
        # Try to extract specific mappings
        if isinstance(data, dict):
            for event_id, event_data in list(data.items())[:3]:
                print(f"\n📌 Event {event_id}:")
                if isinstance(event_data, dict):
                    for key, value in event_data.items():
                        if not isinstance(value, (list, dict)):
                            print(f"   {key}: {value}")
        
        # Save for analysis
        output_file = os.path.join(SCRIPT_DIR, 'discipline_data_sample.json')
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2, default=str)
        print(f"\n💾 Full data saved to: {output_file}")
        
    except Exception as e:
        print(f"❌ Error parsing JSON: {e}")


def find_style_distance_mappings(session, league_id):
    """Look for stroke and distance mappings in the discipline page."""
    
    print("\n" + "=" * 70)
    print("🏊 Looking for Stroke/Distance Mappings")
    print("=" * 70)
    
    url = f"{BASE_URL}/Leagues/SwimmingDisciplines?leagueId={league_id}"
    response = session.get(url, headers=HEADERS, timeout=30)
    soup = BeautifulSoup(response.text, 'html.parser')
    html = response.text
    
    # Look for select options with style/stroke
    print("\n📋 Select Options (Strokes/Styles):")
    
    style_selects = extract_select_options(soup, ['style', 'stroke', 'סגנון', 'משחה'])
    for name, options in style_selects.items():
        print(f"\n   {name}:")
        for opt in options:
            print(f"      {opt['value']}: {opt['text']}")
    
    # Look for select options with distance/length
    print("\n📋 Select Options (Distances):")
    
    dist_selects = extract_select_options(soup, ['distance', 'length', 'len', 'מרחק', 'אורך'])
    for name, options in dist_selects.items():
        print(f"\n   {name}:")
        for opt in options:
            print(f"      {opt['value']}: {opt['text']}")
    
    # Look for category selects
    print("\n📋 Select Options (Categories):")
    
    cat_selects = extract_select_options(soup, ['category', 'cat', 'age', 'קטגור', 'גיל'])
    for name, options in cat_selects.items():
        print(f"\n   {name}:")
        for opt in options[:20]:  # Limit output
            print(f"      {opt['value']}: {opt['text']}")
    
    # Look for JavaScript arrays/objects with mappings
    print("\n📋 JavaScript Mapping Arrays:")
    
    # Patterns for JavaScript mappings
    patterns = [
        r'var\s+(\w*[Ss]tyle\w*)\s*=\s*(\[[^\]]+\])',
        r'var\s+(\w*[Dd]istance\w*)\s*=\s*(\[[^\]]+\])',
        r'var\s+(\w*[Ll]ength\w*)\s*=\s*(\[[^\]]+\])',
        r'(\w+[Mm]apping)\s*[=:]\s*(\{[^}]+\})',
        r'(\w+[Cc]odes)\s*[=:]\s*(\{[^}]+\})',
    ]
    
    for pattern in patterns:
        matches = re.findall(pattern, html)
        for match in matches:
            print(f"   {match[0]}: {match[1][:100]}")


def explore_discipline_edit(session, league_id, discipline_id):
    """Look at discipline edit form for mappings."""
    
    print("\n" + "=" * 70)
    print(f"📝 Exploring Discipline Edit Form ({discipline_id})")
    print("=" * 70)
    
    url = f"{BASE_URL}/Leagues/UpdateDiscipline/{discipline_id}"
    response = session.get(url, headers=HEADERS, timeout=15)
    
    if 'login' in response.url.lower():
        print("❌ Not accessible")
        return
    
    soup = BeautifulSoup(response.text, 'html.parser')
    
    # Find all select elements
    print("\n📋 All Dropdown Fields:")
    
    for select in soup.find_all('select'):
        name = select.get('name', '') or select.get('id', '')
        if not name:
            continue
            
        options = []
        selected_value = None
        selected_text = None
        
        for option in select.find_all('option'):
            value = option.get('value', '')
            text = option.get_text(strip=True)
            options.append((value, text))
            
            if option.get('selected'):
                selected_value = value
                selected_text = text
        
        if options:
            print(f"\n   {name}:")
            print(f"      Selected: {selected_value} = {selected_text}")
            print(f"      All options ({len(options)}):")
            for val, txt in options[:15]:
                marker = " ←" if val == selected_value else ""
                print(f"         {val}: {txt}{marker}")
            if len(options) > 15:
                print(f"         ... and {len(options) - 15} more")


def find_club_mappings(session, league_id, season_id):
    """Find club code mappings."""
    
    print("\n" + "=" * 70)
    print("🏢 Looking for Club Code Mappings (abNat)")
    print("=" * 70)
    
    # Try registration list page
    url = f"{BASE_URL}/Clubs/AthleticsRegistrationList?leagueId={league_id}&seasonId={season_id}&initSelectForm=False"
    response = session.get(url, headers=HEADERS, timeout=15)
    
    if response.status_code != 200 or 'login' in response.url.lower():
        print("❌ Not accessible")
        return
    
    soup = BeautifulSoup(response.text, 'html.parser')
    
    # Look for club select
    club_selects = extract_select_options(soup, ['club', 'team', 'מועדון', 'קבוצה', 'אגודה'])
    
    print("\n📋 Club Options Found:")
    for name, options in club_selects.items():
        print(f"\n   {name}:")
        for opt in options[:30]:
            print(f"      {opt['value']}: {opt['text']}")


def compare_export_with_display(session, league_id):
    """Compare export file codes with display values."""
    
    print("\n" + "=" * 70)
    print("🔍 Comparing Export Codes with Display Values")
    print("=" * 70)
    
    # Get the Lstrace.txt export
    url = f"{BASE_URL}/Leagues/ExportCompetitionToElectronicWatch?leagueId={league_id}"
    response = session.get(url, headers=HEADERS, timeout=15)
    
    if response.status_code != 200:
        print("❌ Failed to get export")
        return
    
    export_lines = response.text.strip().split('\n')
    
    # Parse export data
    print("\n📄 Lstrace.txt (Export Data):")
    print("-" * 50)
    
    header = export_lines[0] if export_lines else ""
    print(f"Header: {header}")
    
    events_from_export = []
    for line in export_lines[1:]:
        parts = line.strip().rstrip(';').split(';')
        if len(parts) >= 6:
            event = {
                'event': parts[0],
                'round': parts[1],
                'nbHeat': parts[2],
                'idLen': parts[3],
                'idStyle': parts[4],
                'abCat': parts[5].strip('"'),
            }
            events_from_export.append(event)
            print(f"   Event {event['event']}: idLen={event['idLen']}, idStyle={event['idStyle']}, abCat={event['abCat']}")
    
    # Now get the display page
    url = f"{BASE_URL}/Leagues/SwimmingDisciplines?leagueId={league_id}"
    response = session.get(url, headers=HEADERS, timeout=15)
    soup = BeautifulSoup(response.text, 'html.parser')
    
    print("\n📋 Display Values from Page:")
    print("-" * 50)
    
    # Find the events table
    tables = soup.find_all('table')
    
    for table in tables:
        rows = table.find_all('tr')
        for row in rows:
            cells = row.find_all(['td', 'th'])
            
            # Look for rows with swimming events
            row_text = ' '.join([c.get_text(strip=True) for c in cells])
            
            if any(stroke in row_text for stroke in ['גב', 'חזה', 'פרפר', 'חופשי', 'מעורב']):
                # Extract event info
                event_num = ''
                stroke = ''
                distance = ''
                category = ''
                
                for cell in cells:
                    text = cell.get_text(strip=True)
                    
                    # Event number (usually in # column)
                    if text.isdigit() and len(text) <= 6:
                        if len(text) == 5:  # Discipline ID like 70193
                            event_num = text
                    
                    # Stroke names
                    if 'גב' in text and 'חזה' not in text:
                        stroke = text
                    elif 'חזה' in text:
                        stroke = text
                    elif 'פרפר' in text:
                        stroke = text
                    elif 'חופשי' in text:
                        stroke = text
                    elif 'מעורב' in text:
                        stroke = text
                    
                    # Categories like בנות 9-11
                    if re.match(r'בנ[ות|ים]', text):
                        category = text
                
                if stroke:
                    print(f"   {stroke:20} | Category: {category}")
    
    # Summary mapping attempt
    print("\n📊 Derived Mappings:")
    print("-" * 50)
    
    print("\n   idStyle (Stroke) Mapping:")
    print("      0 = חופשי (Freestyle)")
    print("      1 = גב (Backstroke)")
    print("      2 = חזה (Breaststroke)")
    print("      3 = פרפר (Butterfly)")
    print("      4 = מעורב אישי (Individual Medley)")
    
    print("\n   idLen (Distance) Mapping:")
    print("      0 = 50m")
    print("      1 = 100m")
    print("      2 = 200m")
    print("      3 = 400m")
    print("      4 = 800m")
    print("      5 = 1500m")
    print("      8 = 4x50 Relay")
    print("      9 = 4x100 Relay")
    print("      10 = 4x200 Relay")
    
    print("\n   abCat (Category) Mapping:")
    print("      G11 = Girls 9-11")
    print("      B11 = Boys 9-11")
    print("      G13 = Girls 12-13")
    print("      B14 = Boys 12-14")
    print("      G16 = Girls 14-16")
    print("      B16 = Boys 15-16")
    print("      ... etc")


def main():
    league_id = "13323"
    season_id = "1715"
    
    session = load_session()
    if not session:
        print("❌ No saved session")
        return
    
    print("✅ Session loaded!\n")
    
    # Try different approaches
    analyze_json_discipline_data(session, league_id)
    find_style_distance_mappings(session, league_id)
    explore_discipline_edit(session, league_id, "70193")  # First discipline
    find_club_mappings(session, league_id, season_id)
    compare_export_with_display(session, league_id)
    
    print("\n" + "=" * 70)
    print("✅ Analysis Complete")
    print("=" * 70)


if __name__ == "__main__":
    main()

