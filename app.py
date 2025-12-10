#!/usr/bin/env python3
"""
SD3 Converter - Modern Web-based GUI Application
Uses Eel for Python + Web interface that runs offline.
"""

import eel
import os
import sys
import tempfile
import base64
from pathlib import Path

# Import the conversion logic
from converter_core import convert_meet

# Initialize Eel with the web folder
eel.init('web')

# Store uploaded files temporarily
uploaded_files = {}


@eel.expose
def upload_file(file_type, file_name, file_content_base64):
    """
    Handle file upload from the web interface.
    
    Args:
        file_type: 'lstconc', 'lstrace', or 'lststart'
        file_name: Original filename
        file_content_base64: Base64 encoded file content
    
    Returns:
        dict with success status and message
    """
    try:
        # Decode the file content
        file_content = base64.b64decode(file_content_base64)
        
        # Create a temp file
        temp_dir = tempfile.gettempdir()
        temp_path = os.path.join(temp_dir, f"sd3_{file_type}_{file_name}")
        
        with open(temp_path, 'wb') as f:
            f.write(file_content)
        
        uploaded_files[file_type] = {
            'path': temp_path,
            'name': file_name
        }
        
        return {
            'success': True,
            'message': f'הקובץ {file_name} הועלה בהצלחה',
            'file_type': file_type
        }
    except Exception as e:
        return {
            'success': False,
            'message': f'שגיאה בהעלאת הקובץ: {str(e)}'
        }


@eel.expose
def convert_files(meet_name, facility, city, meet_date, course_type):
    """
    Convert the uploaded files to SD3 format.
    
    Args:
        meet_name: Name of the competition
        facility: Pool/Facility name
        city: City name
        meet_date: Date in DD/MM/YYYY format
        course_type: 'S' for SCM (25m), 'L' for LCM (50m)
    
    Returns:
        dict with success status, message, and file content
    """
    try:
        # Check all files are uploaded
        required = ['lstconc', 'lstrace', 'lststart']
        missing = [f for f in required if f not in uploaded_files]
        
        if missing:
            file_names = {
                'lstconc': 'מתחרים (Lstconc)',
                'lstrace': 'מקצים (Lstrace)',
                'lststart': 'סדר הזנקה (Lststart)'
            }
            missing_names = [file_names[f] for f in missing]
            return {
                'success': False,
                'message': f'חסרים קבצים: {", ".join(missing_names)}'
            }
        
        # Create output file in temp directory with English-only filename
        temp_dir = tempfile.gettempdir()
        # Use date-based filename (English only for Hy-Tek compatibility)
        import datetime
        if meet_date:
            # Convert DD/MM/YYYY to YYYYMMDD
            try:
                parts = meet_date.split('/')
                if len(parts) == 3:
                    date_str = f"{parts[2]}{parts[1]}{parts[0]}"
                else:
                    date_str = datetime.datetime.now().strftime('%Y%m%d')
            except:
                date_str = datetime.datetime.now().strftime('%Y%m%d')
        else:
            date_str = datetime.datetime.now().strftime('%Y%m%d')
        
        output_filename = f"meet_{date_str}.sd3"
        output_path = os.path.join(temp_dir, output_filename)
        
        # Run conversion
        record_count = convert_meet(
            lstconc_path=uploaded_files['lstconc']['path'],
            lstrace_path=uploaded_files['lstrace']['path'],
            lststart_path=uploaded_files['lststart']['path'],
            output_path=output_path,
            meet_name=meet_name,
            facility=facility,
            city=city,
            start_date=meet_date,
            end_date=meet_date,
            course=course_type
        )
        
        # Read the output file and encode for download
        with open(output_path, 'rb') as f:
            file_content = f.read()
        
        file_content_base64 = base64.b64encode(file_content).decode('utf-8')
        
        return {
            'success': True,
            'message': f'ההמרה הושלמה! נוצרו {record_count} רשומות',
            'filename': output_filename,
            'content': file_content_base64,
            'record_count': record_count
        }
        
    except FileNotFoundError as e:
        return {
            'success': False,
            'message': f'קובץ לא נמצא: {str(e)}'
        }
    except Exception as e:
        return {
            'success': False,
            'message': f'שגיאה בהמרה: {str(e)}'
        }


@eel.expose
def clear_files():
    """Clear all uploaded files."""
    global uploaded_files
    
    # Delete temp files
    for file_info in uploaded_files.values():
        try:
            os.remove(file_info['path'])
        except:
            pass
    
    uploaded_files = {}
    return {'success': True}


@eel.expose
def get_uploaded_files():
    """Get list of currently uploaded files."""
    return {
        file_type: info['name'] 
        for file_type, info in uploaded_files.items()
    }


@eel.expose
def validate_files():
    """
    Validate uploaded files for consistency and potential issues.
    
    Returns detailed validation data with specific IDs for highlighting.
    """
    issues = []
    
    try:
        # Check all files are uploaded
        required = ['lstconc', 'lstrace', 'lststart']
        missing = [f for f in required if f not in uploaded_files]
        
        if missing:
            return {
                'success': False,
                'issues': [{'type': 'error', 'code': 'missing_files', 'message': 'חסרים קבצים לבדיקה', 'details': [], 'tab': None}]
            }
        
        from converter_core import load_csv
        
        # Load data
        swimmers = load_csv(uploaded_files['lstconc']['path'], encoding='windows-1255')
        events = load_csv(uploaded_files['lstrace']['path'], encoding='windows-1255')
        starts = load_csv(uploaded_files['lststart']['path'], encoding='windows-1255')
        
        # Build lookup maps
        swimmer_map = {s.get('id', ''): s for s in swimmers}
        swimmer_ids = set(swimmer_map.keys())
        event_ids = set(e.get('event', '') for e in events)
        
        # Check 1: Swimmers in start list but not in competitors
        missing_swimmers_details = []
        for start in starts:
            swimmer_id = start.get('idBib', '')
            if swimmer_id and swimmer_id not in swimmer_ids:
                missing_swimmers_details.append({
                    'swimmer_id': swimmer_id,
                    'event': start.get('event', ''),
                    'heat': start.get('heat', ''),
                    'lane': start.get('lane', '')
                })
        
        if missing_swimmers_details:
            issues.append({
                'type': 'warning',
                'code': 'missing_swimmers',
                'message': f"נמצאו {len(missing_swimmers_details)} שחיינים בסדר הזנקה שלא קיימים בקובץ המתחרים",
                'details': missing_swimmers_details[:20],
                'total': len(missing_swimmers_details),
                'tab': 'swimmers',
                'highlight_field': 'swimmer_id'
            })
        
        # Check 2: Events in start list but not in events file
        missing_events_details = []
        for start in starts:
            event_id = start.get('event', '')
            if event_id and event_id not in event_ids:
                swimmer = swimmer_map.get(start.get('idBib', ''), {})
                missing_events_details.append({
                    'event': event_id,
                    'swimmer_id': start.get('idBib', ''),
                    'swimmer_name': f"{swimmer.get('firstname', '')} {swimmer.get('lastname', '')}"
                })
        
        if missing_events_details:
            issues.append({
                'type': 'warning',
                'code': 'missing_events',
                'message': f"נמצאו {len(missing_events_details)} רישומים למקצים שלא קיימים",
                'details': missing_events_details[:20],
                'total': len(missing_events_details),
                'tab': 'events',
                'highlight_field': 'event'
            })
        
        # Check 3: Swimmers with no entries
        swimmers_with_entries = set(s.get('idBib', '') for s in starts)
        swimmers_no_entries_ids = swimmer_ids - swimmers_with_entries - {''}
        
        if len(swimmers_no_entries_ids) > 0:
            swimmers_no_entries_details = []
            for sid in list(swimmers_no_entries_ids)[:20]:
                s = swimmer_map.get(sid, {})
                swimmers_no_entries_details.append({
                    'swimmer_id': sid,
                    'name': f"{s.get('firstname', '')} {s.get('lastname', '')}",
                    'team': s.get('Code', '')
                })
            
            issues.append({
                'type': 'info',
                'code': 'no_entries',
                'message': f"נמצאו {len(swimmers_no_entries_ids)} שחיינים רשומים ללא מקצים",
                'details': swimmers_no_entries_details,
                'total': len(swimmers_no_entries_ids),
                'tab': 'swimmers',
                'highlight_ids': list(swimmers_no_entries_ids)
            })
        
        # Check 4: Events with no entries
        events_with_entries = set(s.get('event', '') for s in starts)
        events_no_entries = event_ids - events_with_entries - {''}
        
        if events_no_entries:
            issues.append({
                'type': 'info',
                'code': 'empty_events',
                'message': f"נמצאו {len(events_no_entries)} מקצים ללא משתתפים",
                'details': [{'event': e} for e in list(events_no_entries)[:10]],
                'total': len(events_no_entries),
                'tab': 'events',
                'highlight_ids': list(events_no_entries)
            })
        
        # Check 5: Duplicate entries (same swimmer, same event) - exclude relays
        # Build event lookup to check for relays
        event_map = {e.get('event', ''): e for e in events}
        relay_events = set()
        for e in events:
            if e.get('idLen', '').strip() in ['8', '9', '10']:
                relay_events.add(e.get('event', ''))
        
        entry_counts = {}
        for start in starts:
            event_id = start.get('event', '')
            # Skip relay events - duplicates are expected (team members)
            if event_id in relay_events:
                continue
            key = (start.get('idBib', ''), event_id)
            if key[0] and key[1]:
                entry_counts[key] = entry_counts.get(key, 0) + 1
        
        duplicate_details = []
        for (swimmer_id, event_id), count in entry_counts.items():
            if count > 1:
                swimmer = swimmer_map.get(swimmer_id, {})
                duplicate_details.append({
                    'swimmer_id': swimmer_id,
                    'name': f"{swimmer.get('firstname', '')} {swimmer.get('lastname', '')}",
                    'event': event_id,
                    'count': count
                })
        
        if duplicate_details:
            issues.append({
                'type': 'info',
                'code': 'duplicates',
                'message': f"נמצאו {len(duplicate_details)} רישומים כפולים",
                'details': duplicate_details[:20],
                'total': len(duplicate_details),
                'tab': 'swimmers',
                'highlight_ids': [d['swimmer_id'] for d in duplicate_details]
            })
        
        # Check 6: Empty or missing critical fields
        empty_names_details = []
        for s in swimmers:
            if not s.get('lastname') or not s.get('firstname'):
                empty_names_details.append({
                    'swimmer_id': s.get('id', ''),
                    'lastname': s.get('lastname', '(חסר)'),
                    'firstname': s.get('firstname', '(חסר)'),
                    'team': s.get('Code', '')
                })
        
        if empty_names_details:
            issues.append({
                'type': 'warning',
                'code': 'empty_names',
                'message': f"נמצאו {len(empty_names_details)} שחיינים עם שם חסר",
                'details': empty_names_details[:20],
                'total': len(empty_names_details),
                'tab': 'swimmers',
                'highlight_ids': [d['swimmer_id'] for d in empty_names_details]
            })
        
        # Check 7: Verify file sizes are reasonable
        if len(swimmers) == 0:
            issues.append({'type': 'error', 'code': 'empty_swimmers', 'message': 'קובץ המתחרים ריק', 'details': [], 'tab': None})
        if len(events) == 0:
            issues.append({'type': 'error', 'code': 'empty_events_file', 'message': 'קובץ המקצים ריק', 'details': [], 'tab': None})
        if len(starts) == 0:
            issues.append({'type': 'error', 'code': 'empty_starts', 'message': 'קובץ סדר ההזנקה ריק', 'details': [], 'tab': None})
        
        return {
            'success': True,
            'issues': issues
        }
        
    except Exception as e:
        return {
            'success': False,
            'issues': [{'type': 'error', 'code': 'validation_error', 'message': f'שגיאה בבדיקת הקבצים: {str(e)}', 'details': [], 'tab': None}]
        }


@eel.expose
def get_preview(meet_name, facility, city, meet_date, course_type):
    """
    Generate preview data from uploaded files.
    
    Returns stats, sample data, and raw SD3 preview.
    """
    try:
        # Check all files are uploaded
        required = ['lstconc', 'lstrace', 'lststart']
        missing = [f for f in required if f not in uploaded_files]
        
        if missing:
            return {
                'success': False,
                'message': 'חסרים קבצים להצגת תצוגה מקדימה'
            }
        
        # Run validation first
        validation = validate_files()
        validation_issues = validation.get('issues', [])
        
        # Import the core module functions
        from converter_core import load_csv, create_a0_record, create_b1_record, create_c1_record
        
        # Load data
        swimmers = load_csv(uploaded_files['lstconc']['path'], encoding='windows-1255')
        events = load_csv(uploaded_files['lstrace']['path'], encoding='windows-1255')
        starts = load_csv(uploaded_files['lststart']['path'], encoding='windows-1255')
        
        # Build team list
        teams = {}
        for swimmer in swimmers:
            team_code = swimmer.get('abNat', 'UNK')
            team_name = swimmer.get('Code', team_code)
            if team_code not in teams:
                teams[team_code] = {'name': team_name, 'count': 0}
            teams[team_code]['count'] += 1
        
        # Map style codes
        style_names = {
            '0': 'חופשי',
            '1': 'גב',
            '2': 'חזה',
            '3': 'פרפר',
            '4': 'מעורב אישי'
        }
        
        # Map distance codes
        dist_map = {
            '0': '50', '1': '100', '2': '200',
            '3': '400', '4': '800', '5': '1500',
            '8': '4x50', '9': '4x100', '10': '4x200'
        }
        
        # Process events for preview
        events_preview = []
        for evt in events:
            raw_len = evt.get('idLen', '0').strip()
            raw_style = evt.get('idStyle', '0')
            
            distance = dist_map.get(raw_len, raw_len)
            style = style_names.get(raw_style, raw_style)
            
            # Check if relay
            if raw_len in ['8', '9', '10']:
                if raw_style == '0':
                    style = 'שליח חופשי'
                elif raw_style == '4':
                    style = 'שליח מעורב'
            
            # Count heats for this event
            heats = len(set(s['heat'] for s in starts if s['event'] == evt['event']))
            
            events_preview.append({
                'event_num': evt.get('event', ''),
                'distance': distance,
                'style': style,
                'category': evt.get('abCat', ''),
                'heats': heats
            })
        
        # Swimmers preview
        swimmers_preview = [
            {
                'id': s.get('id', ''),
                'lastname': s.get('lastname', ''),
                'firstname': s.get('firstname', ''),
                'birthyear': s.get('birthyear', ''),
                'team': s.get('Code', '')
            }
            for s in swimmers
        ]
        
        # Teams preview
        teams_preview = [
            {'code': code, 'name': info['name'], 'count': info['count']}
            for code, info in teams.items()
        ]
        
        # Generate raw SD3 preview - show actual conversion output
        from converter_core import convert_meet
        import tempfile
        
        # Convert date
        sdif_date = ''
        if meet_date and '/' in meet_date:
            parts = meet_date.split('/')
            if len(parts) == 3:
                sdif_date = f"{parts[1]}{parts[0]}{parts[2]}"
        
        # Create a temporary file to get actual SD3 output
        temp_preview = os.path.join(tempfile.gettempdir(), 'sd3_preview.sd3')
        try:
            convert_meet(
                lstconc_path=uploaded_files['lstconc']['path'],
                lstrace_path=uploaded_files['lstrace']['path'],
                lststart_path=uploaded_files['lststart']['path'],
                output_path=temp_preview,
                meet_name=meet_name or "Preview",
                facility=facility,
                city=city,
                start_date=meet_date,
                end_date=meet_date,
                course=course_type
            )
            
            # Read the actual SD3 file
            with open(temp_preview, 'r', encoding='windows-1255') as f:
                all_lines = f.readlines()
            
            # Show first 25 lines and last 5 lines
            if len(all_lines) > 35:
                preview_lines = all_lines[:25]
                preview_lines.append(f"... ({len(all_lines) - 30} שורות נוספות) ...\n")
                preview_lines.extend(all_lines[-5:])
            else:
                preview_lines = all_lines
            
            raw_preview = ''.join(preview_lines)
            
        except Exception as e:
            raw_preview = f"שגיאה ביצירת תצוגה מקדימה: {str(e)}"
        
        return {
            'success': True,
            'stats': {
                'swimmers': len(swimmers),
                'events': len(events),
                'teams': len(teams),
                'entries': len(starts)
            },
            'swimmers': swimmers_preview,
            'events': events_preview,
            'teams': teams_preview,
            'raw_preview': raw_preview,
            'issues': validation_issues
        }
        
    except Exception as e:
        return {
            'success': False,
            'message': f'שגיאה בטעינת התצוגה המקדימה: {str(e)}'
        }


def main():
    """Start the application."""
    # Determine window size
    window_size = (700, 800)
    
    try:
        # Try to start with Chrome/Edge in app mode
        eel.start(
            'index.html',
            size=window_size,
            position=(100, 50),
            port=0,  # Random available port
            mode='chrome',
            cmdline_args=['--disable-gpu']  # Helps with some display issues
        )
    except EnvironmentError:
        # If Chrome not found, try default browser
        try:
            eel.start(
                'index.html',
                size=window_size,
                port=0,
                mode='edge'
            )
        except:
            # Last resort - use default browser
            eel.start(
                'index.html',
                size=window_size,
                port=0,
                mode='default'
            )


if __name__ == '__main__':
    main()

