#!/usr/bin/env python3
"""
🔒 SAFE READ-ONLY: Download export files from Loglig

Usage: python3 loglig_get_exports.py <league_id>

⚠️ SAFETY: Only GET requests, downloads files to examine
"""

import requests
from bs4 import BeautifulSoup
import sys
import os
import pickle
from datetime import datetime

BASE_URL = "https://loglig.com"
HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36',
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
    'Accept-Language': 'he-IL,he;q=0.9,en-US;q=0.8,en;q=0.7',
}

SCRIPT_DIR = os.path.dirname(__file__)
SESSION_FILE = os.path.join(SCRIPT_DIR, '.loglig_session.pkl')
OUTPUT_DIR = os.path.join(SCRIPT_DIR, 'loglig_exports')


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


def download_file(session, url, filename, desc):
    """Download a file and save it."""
    print(f"\n{'='*60}")
    print(f"📥 {desc}")
    print(f"{'='*60}")
    print(f"URL: {url}")
    
    try:
        response = session.get(url, headers=HEADERS, timeout=30)
        print(f"Status: {response.status_code}")
        print(f"Content-Type: {response.headers.get('Content-Type', 'N/A')}")
        print(f"Content-Disposition: {response.headers.get('Content-Disposition', 'N/A')}")
        print(f"Size: {len(response.content)} bytes")
        
        if response.status_code == 200 and len(response.content) > 0:
            # Check if it's a redirect to login
            if 'login' in response.url.lower() and response.url != url:
                print("❌ Redirected to login")
                return None
            
            # Save the file
            filepath = os.path.join(OUTPUT_DIR, filename)
            
            # Detect content type
            content_type = response.headers.get('Content-Type', '')
            
            if 'html' in content_type:
                # It's HTML - probably a page, not a file download
                print("   Content is HTML (not a direct file download)")
                
                # Try to find download links in the HTML
                soup = BeautifulSoup(response.text, 'html.parser')
                
                # Show preview
                print(f"\n   HTML Preview (first 500 chars):")
                text = soup.get_text()[:500]
                print(f"   {text}")
                
                # Look for download forms or links
                forms = soup.find_all('form')
                if forms:
                    print(f"\n   Found {len(forms)} form(s)")
                    for form in forms[:3]:
                        action = form.get('action', '')
                        print(f"      Form action: {action}")
                
                # Save HTML for analysis
                filepath = filepath + '.html'
                with open(filepath, 'w', encoding='utf-8') as f:
                    f.write(response.text)
                print(f"\n   💾 Saved HTML to: {filepath}")
                
            else:
                # Binary or text file
                with open(filepath, 'wb') as f:
                    f.write(response.content)
                print(f"\n   💾 Saved to: {filepath}")
                
                # Show preview if text
                if 'text' in content_type or len(response.content) < 10000:
                    try:
                        # Try different encodings
                        for encoding in ['utf-8', 'windows-1255', 'iso-8859-8']:
                            try:
                                text = response.content.decode(encoding)
                                print(f"\n   Preview (encoding: {encoding}):")
                                lines = text.split('\n')[:10]
                                for line in lines:
                                    print(f"      {line[:80]}")
                                break
                            except:
                                continue
                    except:
                        pass
            
            return filepath
        else:
            print("❌ Empty or error response")
            return None
            
    except Exception as e:
        print(f"❌ Error: {e}")
        return None


def main():
    if len(sys.argv) < 2:
        print("Usage: python3 loglig_get_exports.py <league_id>")
        print("\nExample: python3 loglig_get_exports.py 13323")
        sys.exit(1)
    
    league_id = sys.argv[1]
    
    print("=" * 60)
    print("🔒 SAFE READ-ONLY EXPORT DOWNLOADER")
    print("=" * 60)
    print(f"League: {league_id}")
    print(f"📅 Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60)
    
    # Create output directory
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    print(f"📁 Output directory: {OUTPUT_DIR}")
    
    # Load session
    session = load_session()
    if not session:
        print("❌ No saved session. Run loglig_explore_all.py first.")
        return
    print("✅ Session loaded!")
    
    # Export URLs to try
    exports = [
        (f"/Leagues/ExportStartListToElectronicWatch?leagueId={league_id}",
         f"startlist_{league_id}.txt",
         "Export Start List to Electronic Watch"),
        
        (f"/Leagues/ExportEntryListToElectronicWatch?leagueId={league_id}",
         f"entrylist_{league_id}.txt",
         "Export Entry List to Electronic Watch"),
        
        (f"/Leagues/ExportCompetitionToElectronicWatch?leagueId={league_id}",
         f"competition_{league_id}.txt",
         "Export Competition to Electronic Watch"),
        
        (f"/Leagues/DownloadCompetitionDiscipline?leagueId={league_id}",
         f"disciplines_{league_id}.txt",
         "Download Competition Disciplines"),
        
        (f"/Leagues/GenerateSwimmingAllStartList?competitionId={league_id}",
         f"swimming_startlist_{league_id}.txt",
         "Generate Swimming Start List"),
    ]
    
    downloaded = []
    
    for url, filename, desc in exports:
        full_url = BASE_URL + url
        result = download_file(session, full_url, filename, desc)
        if result:
            downloaded.append(result)
    
    # Summary
    print("\n" + "=" * 60)
    print("📊 Summary")
    print("=" * 60)
    print(f"Downloaded {len(downloaded)} file(s):")
    for f in downloaded:
        print(f"   📄 {f}")
    
    print(f"\n📁 Files saved to: {OUTPUT_DIR}")


if __name__ == "__main__":
    main()

