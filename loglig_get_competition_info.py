#!/usr/bin/env python3
"""
🔒 SAFE READ-ONLY: Get competition name, location, dates from Loglig

Usage: python3 loglig_get_competition_info.py <league_id> [season_id]

⚠️ SAFETY: Only GET requests
"""

import requests
from bs4 import BeautifulSoup
import sys
import os
import pickle
import json
import re
from datetime import datetime

BASE_URL = "https://loglig.com"
HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36',
    'Accept': 'text/html, */*',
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


def get_competition_info(session, league_id, season_id):
    """Extract competition info from the Edit page."""
    
    print("=" * 70)
    print(f"🔒 READ-ONLY: Getting Competition Info for {league_id}")
    print("=" * 70)
    
    url = f"{BASE_URL}/Leagues/Edit/{league_id}?seasonId={season_id}&roleType=leaguemgr"
    print(f"URL: {url}\n")
    
    response = session.get(url, headers=HEADERS, timeout=15)
    
    if 'login' in response.url.lower():
        print("❌ Session expired")
        return None
    
    soup = BeautifulSoup(response.text, 'html.parser')
    
    info = {}
    
    # Look for input fields with values
    print("📋 Form Fields with Values:")
    print("-" * 50)
    
    for inp in soup.find_all('input'):
        name = inp.get('name') or inp.get('id') or ''
        value = inp.get('value') or ''
        inp_type = inp.get('type', 'text')
        
        # Skip hidden tokens, empty values, buttons
        if inp_type in ['hidden', 'submit', 'button', 'checkbox', 'radio']:
            if name and value and 'token' not in name.lower() and len(value) > 2:
                if inp_type == 'hidden':
                    info[name] = value
        elif value:
            info[name] = value
            print(f"   {name}: {value[:60]}")
    
    # Look for select elements with selected values
    print("\n📋 Selected Dropdowns:")
    print("-" * 50)
    
    for select in soup.find_all('select'):
        name = select.get('name') or select.get('id') or ''
        selected = select.find('option', selected=True)
        if selected:
            value = selected.get_text(strip=True)
            if value and value != '- בחר -':
                info[name] = value
                print(f"   {name}: {value[:60]}")
    
    # Look for specific labeled sections
    print("\n📋 Looking for labeled data:")
    print("-" * 50)
    
    # Common labels in Hebrew
    labels_to_find = [
        ('שם תחרות', 'competition_name'),
        ('שם הליגה', 'league_name'),
        ('שם', 'name'),
        ('מיקום', 'location'),
        ('כתובת', 'address'),
        ('עיר', 'city'),
        ('תאריך', 'date'),
        ('תאריך התחלה', 'start_date'),
        ('תאריך סיום', 'end_date'),
        ('בריכה', 'pool'),
        ('מתקן', 'facility'),
        ('מרכז ספורט', 'sports_center'),
    ]
    
    for label_text, key in labels_to_find:
        # Find label element
        label = soup.find(['label', 'span', 'div'], string=re.compile(label_text, re.I))
        if label:
            # Look for adjacent input or value
            parent = label.parent
            if parent:
                inp = parent.find(['input', 'select', 'textarea'])
                if inp:
                    if inp.name == 'select':
                        selected = inp.find('option', selected=True)
                        value = selected.get_text(strip=True) if selected else ''
                    else:
                        value = inp.get('value', '')
                    
                    if value and value != '- בחר -':
                        info[key] = value
                        print(f"   {label_text} → {value[:60]}")
    
    # Try to get data from page structure
    print("\n📋 Page Structure Analysis:")
    print("-" * 50)
    
    # Look for h1, h2, h3 that might contain the name
    for heading in soup.find_all(['h1', 'h2', 'h3', 'h4']):
        text = heading.get_text(strip=True)
        if text and len(text) > 3 and len(text) < 100:
            if 'ליגה' in text or 'תחרות' in text or 'אליפות' in text:
                info['heading'] = text
                print(f"   Heading: {text}")
    
    # Look for date patterns in the page
    date_pattern = r'\d{1,2}[/.-]\d{1,2}[/.-]\d{2,4}'
    dates_found = re.findall(date_pattern, response.text)
    unique_dates = list(set(dates_found))[:10]
    if unique_dates:
        info['dates_found'] = unique_dates
        print(f"   Dates found: {unique_dates}")
    
    # Summary
    print("\n" + "=" * 70)
    print("📊 Extracted Competition Info:")
    print("=" * 70)
    
    for key, value in info.items():
        if not key.startswith('__') and 'token' not in key.lower():
            print(f"   {key}: {str(value)[:80]}")
    
    return info


def get_from_worker_home(session):
    """Get competition list with names from WorkerHome."""
    
    print("\n" + "=" * 70)
    print("📋 Getting Competition List from WorkerHome")
    print("=" * 70)
    
    response = session.get(f"{BASE_URL}/WorkerHome", headers=HEADERS, timeout=15)
    soup = BeautifulSoup(response.text, 'html.parser')
    
    # Find the competitions table
    table = soup.find('table')
    if not table:
        return []
    
    competitions = []
    rows = table.find_all('tr')
    
    # Get headers
    headers = []
    header_row = table.find('tr')
    if header_row:
        headers = [th.get_text(strip=True) for th in header_row.find_all(['th', 'td'])]
    
    print(f"Headers: {headers}")
    
    for row in rows[1:]:  # Skip header
        cells = row.find_all(['td', 'th'])
        if len(cells) >= 6:
            # Try to find the league link
            link = row.find('a', href=re.compile(r'/Leagues/Edit/\d+'))
            
            comp = {
                'federation': cells[0].get_text(strip=True) if len(cells) > 0 else '',
                'sports_center': cells[1].get_text(strip=True) if len(cells) > 1 else '',
                'branch': cells[2].get_text(strip=True) if len(cells) > 2 else '',
                'association': cells[3].get_text(strip=True) if len(cells) > 3 else '',
                'club': cells[4].get_text(strip=True) if len(cells) > 4 else '',
                'competition_name': cells[5].get_text(strip=True) if len(cells) > 5 else '',
                'start_date': cells[6].get_text(strip=True) if len(cells) > 6 else '',
                'end_date': cells[7].get_text(strip=True) if len(cells) > 7 else '',
            }
            
            if link:
                href = link.get('href', '')
                match = re.search(r'/Leagues/Edit/(\d+)\?seasonId=(\d+)', href)
                if match:
                    comp['league_id'] = match.group(1)
                    comp['season_id'] = match.group(2)
            
            # Only include if it has a name
            if comp['competition_name']:
                competitions.append(comp)
                print(f"\n   📋 {comp['competition_name']}")
                print(f"      ID: {comp.get('league_id', 'N/A')}, Dates: {comp['start_date']} - {comp['end_date']}")
    
    return competitions


def main():
    league_id = sys.argv[1] if len(sys.argv) > 1 else "13323"
    season_id = sys.argv[2] if len(sys.argv) > 2 else "1715"
    
    session = load_session()
    if not session:
        print("❌ No saved session")
        return
    
    print("✅ Session loaded!\n")
    
    # Get competition list first
    competitions = get_from_worker_home(session)
    
    # Get specific competition info
    info = get_competition_info(session, league_id, season_id)
    
    # Save results
    output = {
        'league_id': league_id,
        'season_id': season_id,
        'competition_info': info,
        'all_competitions': competitions
    }
    
    output_file = os.path.join(SCRIPT_DIR, 'loglig_competition_info.json')
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(output, f, ensure_ascii=False, indent=2, default=str)
    
    print(f"\n💾 Saved to: {output_file}")


if __name__ == "__main__":
    main()

