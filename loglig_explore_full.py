#!/usr/bin/env python3
"""
🔒 SAFE READ-ONLY: Full exploration of Loglig database for a competition

Usage: python3 loglig_explore_full.py <league_id> [season_id]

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
    'Accept': 'application/json, text/html, */*',
    'Accept-Language': 'he-IL,he;q=0.9,en-US;q=0.8,en;q=0.7',
    'X-Requested-With': 'XMLHttpRequest',
}

SCRIPT_DIR = os.path.dirname(__file__)
SESSION_FILE = os.path.join(SCRIPT_DIR, '.loglig_session.pkl')
OUTPUT_FILE = os.path.join(SCRIPT_DIR, 'loglig_full_data.json')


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


def safe_get(session, url):
    """Safe GET request."""
    try:
        response = session.get(url, headers=HEADERS, timeout=15)
        if response.status_code == 200 and 'login' not in response.url.lower():
            return response
        return None
    except:
        return None


def extract_form_data(soup):
    """Extract data from form inputs."""
    data = {}
    for inp in soup.find_all(['input', 'select', 'textarea']):
        name = inp.get('name') or inp.get('id')
        if name:
            if inp.name == 'select':
                # Get selected option
                selected = inp.find('option', selected=True)
                if selected:
                    data[name] = {
                        'value': selected.get('value', ''),
                        'text': selected.get_text(strip=True)
                    }
            else:
                data[name] = inp.get('value', '')
    return data


def main():
    if len(sys.argv) < 2:
        print("Usage: python3 loglig_explore_full.py <league_id> [season_id]")
        sys.exit(1)
    
    league_id = sys.argv[1]
    season_id = sys.argv[2] if len(sys.argv) > 2 else "1715"
    union_id = "67"
    
    print("=" * 70)
    print("🔒 FULL DATABASE EXPLORATION")
    print("=" * 70)
    print(f"League: {league_id}, Season: {season_id}")
    
    session = load_session()
    if not session:
        print("❌ No saved session")
        return
    
    print("✅ Session loaded!\n")
    
    all_data = {
        'league_id': league_id,
        'season_id': season_id,
        'extracted_at': datetime.now().isoformat()
    }
    
    # 1. Get League Edit Page (has all details)
    print("📋 1. Fetching League Details Page...")
    url = f"{BASE_URL}/Leagues/Edit/{league_id}?seasonId={season_id}&roleType=leaguemgr"
    response = safe_get(session, url)
    
    if response:
        soup = BeautifulSoup(response.text, 'html.parser')
        
        # Extract form data (contains all league info)
        form_data = extract_form_data(soup)
        
        # Look for specific fields
        interesting_fields = {}
        for name, value in form_data.items():
            if any(kw in name.lower() for kw in 
                   ['name', 'title', 'date', 'location', 'address', 'city', 'venue', 
                    'pool', 'facility', 'start', 'end', 'תאריך', 'שם', 'מיקום', 'בריכה']):
                interesting_fields[name] = value
        
        all_data['form_fields'] = interesting_fields
        print(f"   Found {len(interesting_fields)} interesting fields")
        for k, v in list(interesting_fields.items())[:10]:
            print(f"      {k}: {v}")
    
    # 2. Get Details View
    print("\n📋 2. Fetching Details View...")
    url = f"{BASE_URL}/Leagues/Details/{league_id}?isTennisCompetition=0&sectionAliasRead=Swimming"
    response = safe_get(session, url)
    
    if response:
        soup = BeautifulSoup(response.text, 'html.parser')
        
        # Look for labeled fields (label + value pairs)
        details = {}
        
        # Find all text that looks like labels
        for label in soup.find_all(['label', 'span', 'div'], class_=re.compile('label|title|field', re.I)):
            text = label.get_text(strip=True)
            if text and len(text) < 50:
                # Try to find adjacent value
                next_el = label.find_next_sibling()
                if next_el:
                    value = next_el.get_text(strip=True)[:100]
                    if value:
                        details[text] = value
        
        # Also extract from display elements
        for el in soup.find_all(class_=re.compile('display|value|content', re.I)):
            text = el.get_text(strip=True)[:100]
            if text:
                # Try to get label from previous sibling or parent
                parent_text = ''
                if el.previous_sibling:
                    parent_text = str(el.previous_sibling).strip()[:30]
                details[f"display_{len(details)}"] = text
        
        all_data['details'] = details
        print(f"   Found {len(details)} detail fields")
    
    # 3. Get Swimming Disciplines (events list)
    print("\n📋 3. Fetching Swimming Disciplines...")
    url = f"{BASE_URL}/Leagues/SwimmingDisciplines?leagueId={league_id}"
    response = safe_get(session, url)
    
    if response:
        soup = BeautifulSoup(response.text, 'html.parser')
        
        # Parse the events table
        events = []
        tables = soup.find_all('table')
        
        for table in tables:
            rows = table.find_all('tr')
            headers = []
            
            for row in rows:
                cells = row.find_all(['th', 'td'])
                if row.find('th'):
                    headers = [c.get_text(strip=True) for c in cells]
                else:
                    if cells:
                        event_data = {}
                        for i, cell in enumerate(cells):
                            key = headers[i] if i < len(headers) else f'col_{i}'
                            event_data[key] = cell.get_text(strip=True)
                            
                            # Also get any links
                            link = cell.find('a', href=True)
                            if link:
                                event_data[f'{key}_link'] = link.get('href')
                        
                        if event_data and any(v for v in event_data.values()):
                            events.append(event_data)
        
        all_data['events'] = events
        print(f"   Found {len(events)} events")
        
        # Show sample
        for event in events[:5]:
            print(f"      {event}")
    
    # 4. Get Workers/Officials
    print("\n📋 4. Fetching Workers/Officials...")
    url = f"{BASE_URL}/Jobs/WorkerList/{league_id}?logicalName=League&seasonId={season_id}"
    response = safe_get(session, url)
    
    if response:
        soup = BeautifulSoup(response.text, 'html.parser')
        
        workers = []
        table = soup.find('table')
        if table:
            rows = table.find_all('tr')
            headers = []
            
            for row in rows:
                cells = row.find_all(['th', 'td'])
                if row.find('th'):
                    headers = [c.get_text(strip=True) for c in cells]
                else:
                    worker = {}
                    for i, cell in enumerate(cells):
                        key = headers[i] if i < len(headers) else f'col_{i}'
                        worker[key] = cell.get_text(strip=True)
                    if worker and any(v for v in worker.values() if v and v != '-'):
                        workers.append(worker)
        
        all_data['workers'] = workers
        print(f"   Found {len(workers)} workers/officials")
    
    # 5. Get Registered Clubs
    print("\n📋 5. Fetching Registered Clubs...")
    url = f"{BASE_URL}/Clubs/AthleticsRegistrationList?leagueId={league_id}&seasonId={season_id}&initSelectForm=False"
    response = safe_get(session, url)
    
    if response:
        soup = BeautifulSoup(response.text, 'html.parser')
        
        clubs = []
        # Look for club entries
        for el in soup.find_all(['option', 'a', 'div'], class_=re.compile('club|team', re.I)):
            text = el.get_text(strip=True)
            if text and len(text) > 2:
                clubs.append(text)
        
        # Also check select options
        for select in soup.find_all('select'):
            for option in select.find_all('option'):
                value = option.get('value', '')
                text = option.get_text(strip=True)
                if value and text and 'בחר' not in text:
                    clubs.append({'id': value, 'name': text})
        
        all_data['clubs'] = clubs[:50]  # Limit
        print(f"   Found {len(clubs)} club references")
    
    # 6. Try to get raw league data via API
    print("\n📋 6. Looking for API data...")
    
    api_endpoints = [
        f"/api/leagues/{league_id}",
        f"/Leagues/GetLeague/{league_id}",
        f"/Leagues/GetLeagueDetails/{league_id}",
        f"/Swimming/GetCompetition/{league_id}",
    ]
    
    for endpoint in api_endpoints:
        url = BASE_URL + endpoint
        response = safe_get(session, url)
        if response:
            try:
                data = response.json()
                all_data['api_data'] = data
                print(f"   ✅ Got JSON from {endpoint}")
                print(f"      Keys: {list(data.keys()) if isinstance(data, dict) else 'array'}")
                break
            except:
                pass
    
    # Summary
    print("\n" + "=" * 70)
    print("📊 SUMMARY - Data Found")
    print("=" * 70)
    
    for key, value in all_data.items():
        if isinstance(value, list):
            print(f"   {key}: {len(value)} items")
        elif isinstance(value, dict):
            print(f"   {key}: {len(value)} fields")
        else:
            print(f"   {key}: {value}")
    
    # Save all data
    with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
        json.dump(all_data, f, ensure_ascii=False, indent=2, default=str)
    
    print(f"\n💾 Full data saved to: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()

