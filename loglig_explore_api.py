#!/usr/bin/env python3
"""
🔒 SAFE READ-ONLY: Explore Loglig API endpoints for swimming data

Usage: python3 loglig_explore_api.py <league_id> [season_id]

⚠️ SAFETY: Only GET requests, never modifies data
"""

import requests
from bs4 import BeautifulSoup
import sys
import re
import os
import pickle
import json
from datetime import datetime

BASE_URL = "https://loglig.com"
HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36',
    'Accept': 'application/json, text/html, */*',
    'Accept-Language': 'he-IL,he;q=0.9,en-US;q=0.8,en;q=0.7',
    'X-Requested-With': 'XMLHttpRequest',  # For AJAX requests
}

SCRIPT_DIR = os.path.dirname(__file__)
SESSION_FILE = os.path.join(SCRIPT_DIR, '.loglig_session.pkl')
LOG_FILE = os.path.join(SCRIPT_DIR, 'loglig_api_results.txt')

log_buffer = []

def log(msg=""):
    print(msg)
    log_buffer.append(str(msg))

def save_log():
    with open(LOG_FILE, 'w', encoding='utf-8') as f:
        f.write('\n'.join(log_buffer))
    print(f"\n💾 Results saved to: {LOG_FILE}")


def load_session():
    """Load saved session."""
    if not os.path.exists(SESSION_FILE):
        return None
    try:
        with open(SESSION_FILE, 'rb') as f:
            data = pickle.load(f)
        session = requests.Session()
        session.cookies = data['cookies']
        return session
    except Exception as e:
        log(f"Error loading session: {e}")
        return None


def safe_get(session, url, desc=""):
    """Safe GET request with logging."""
    log(f"\n{'='*70}")
    log(f"🔍 {desc}")
    log(f"{'='*70}")
    log(f"URL: {url}")
    
    try:
        response = session.get(url, headers=HEADERS, timeout=15)
        log(f"Status: {response.status_code}")
        log(f"Content-Type: {response.headers.get('Content-Type', 'N/A')}")
        log(f"Size: {len(response.content)} bytes")
        
        if 'login' in response.url.lower() and response.url != url:
            log("❌ Redirected to login")
            return None
        
        return response
    except Exception as e:
        log(f"❌ Error: {e}")
        return None


def explore_json_response(response, max_depth=3):
    """Parse and display JSON response."""
    try:
        data = response.json()
        log("\n📦 JSON Response:")
        
        if isinstance(data, list):
            log(f"   Type: Array with {len(data)} items")
            if data:
                log(f"   First item keys: {list(data[0].keys()) if isinstance(data[0], dict) else 'N/A'}")
                # Show first 3 items
                for i, item in enumerate(data[:3]):
                    log(f"\n   Item {i}:")
                    if isinstance(item, dict):
                        for key, value in list(item.items())[:10]:
                            val_str = str(value)[:60]
                            log(f"      {key}: {val_str}")
                if len(data) > 3:
                    log(f"\n   ... and {len(data) - 3} more items")
                    
        elif isinstance(data, dict):
            log(f"   Type: Object with {len(data)} keys")
            log(f"   Keys: {list(data.keys())[:15]}")
            for key, value in list(data.items())[:10]:
                if isinstance(value, (list, dict)):
                    log(f"   {key}: {type(value).__name__} ({len(value)} items)")
                else:
                    log(f"   {key}: {str(value)[:60]}")
        
        return data
    except:
        log("   (Not valid JSON)")
        return None


def explore_html_response(response):
    """Parse and display HTML response."""
    soup = BeautifulSoup(response.text, 'html.parser')
    
    # Tables
    tables = soup.find_all('table')
    log(f"\n📊 Tables: {len(tables)}")
    
    for i, table in enumerate(tables[:3]):
        rows = table.find_all('tr')
        log(f"\n   Table {i+1} ({len(rows)} rows):")
        for j, row in enumerate(rows[:5]):
            cells = row.find_all(['td', 'th'])
            cell_texts = [c.get_text(strip=True)[:20] for c in cells[:8]]
            log(f"      Row {j}: {cell_texts}")
    
    # Forms
    forms = soup.find_all('form')
    log(f"\n📝 Forms: {len(forms)}")
    
    # Links
    links = soup.find_all('a', href=True)
    log(f"\n🔗 Links: {len(links)}")
    
    interesting_links = []
    for a in links[:30]:
        href = a.get('href', '')
        text = a.get_text(strip=True)[:30]
        if href and not href.startswith('#') and not href.startswith('javascript:'):
            interesting_links.append((text, href))
    
    for text, href in interesting_links[:15]:
        log(f"   {text}: {href}")
    
    return soup


def main():
    if len(sys.argv) < 2:
        print("Usage: python3 loglig_explore_api.py <league_id> [season_id]")
        sys.exit(1)
    
    league_id = sys.argv[1]
    season_id = sys.argv[2] if len(sys.argv) > 2 else "1715"
    union_id = "67"  # Israeli Swimming Association
    
    log("=" * 70)
    log("🔒 SAFE READ-ONLY API EXPLORER")
    log("=" * 70)
    log(f"League: {league_id}, Season: {season_id}")
    log(f"📅 Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    log("=" * 70)
    
    # Load session
    session = load_session()
    if not session:
        log("❌ No saved session. Run loglig_explore_all.py first.")
        return
    
    log("✅ Session loaded!")
    
    # API endpoints to explore
    endpoints = [
        (f"/Leagues/SwimmingDisciplines?leagueId={league_id}", 
         "Swimming Disciplines (Events/Categories)"),
        
        (f"/Leagues/Details/{league_id}?isTennisCompetition=0&sectionAliasRead=Swimming", 
         "League Details"),
        
        (f"/LeagueRank/SwimmingRankedStandings/{league_id}?seasonId={season_id}&unionId={union_id}", 
         "Swimming Rankings"),
        
        (f"/LeagueRank/LoadPositionSettings?leagueId={league_id}&seasonId={season_id}",
         "Position Settings (may have heat/lane info)"),
        
        (f"/Jobs/WorkerList/{league_id}?logicalName=League&seasonId={season_id}",
         "Worker List"),
        
        (f"/Leagues/LeagueGalleries?leagueId={league_id}",
         "League Galleries"),
        
        (f"/Schedules/List",
         "Schedules List"),
    ]
    
    all_data = {}
    
    for endpoint, desc in endpoints:
        url = BASE_URL + endpoint
        response = safe_get(session, url, desc)
        
        if response and response.status_code == 200:
            content_type = response.headers.get('Content-Type', '')
            
            if 'json' in content_type:
                data = explore_json_response(response)
                all_data[desc] = data
            else:
                explore_html_response(response)
    
    # Try the external link (public results page)
    log("\n" + "=" * 70)
    log("🌐 Trying External Results Page")
    log("=" * 70)
    
    external_url = f"https://loglig.com:2053/LeagueTable/Index?id={league_id}&seasonId={season_id}&union={union_id}"
    log(f"URL: {external_url}")
    
    try:
        response = session.get(external_url, headers=HEADERS, timeout=15)
        log(f"Status: {response.status_code}")
        if response.status_code == 200:
            explore_html_response(response)
    except Exception as e:
        log(f"Error: {e}")
    
    # Summary
    log("\n" + "=" * 70)
    log("📊 Summary")
    log("=" * 70)
    
    for desc, data in all_data.items():
        if data:
            if isinstance(data, list):
                log(f"   {desc}: {len(data)} items")
            elif isinstance(data, dict):
                log(f"   {desc}: {len(data)} keys")
    
    save_log()


if __name__ == "__main__":
    main()

