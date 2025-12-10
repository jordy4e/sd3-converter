"""
SD3 Converter Core Module
Converts Loglig swim meet files (Lstconc, Lstrace, Lststart) to Hy-Tek SD3/SDIF format.
"""

import csv

# --- Configuration ---
DEFAULT_COURSE = 'S'  # S=SCM (25m), L=LCM (50m)


def load_csv(filename, encoding='windows-1255'):
    """Load a CSV file with the specified encoding."""
    data = []
    try:
        with open(filename, 'r', encoding=encoding) as f:
            line = f.readline()
            f.seek(0)
            delimiter = ';' if ';' in line else ','
            reader = csv.DictReader(f, delimiter=delimiter)
            for row in reader:
                data.append(row)
    except FileNotFoundError:
        raise FileNotFoundError(f"קובץ לא נמצא: {filename}")
    except Exception as e:
        raise Exception(f"שגיאה בקריאת הקובץ {filename}: {e}")
    return data


def pad_str(s, length):
    """Pad string to specified length, left-aligned."""
    return (str(s)[:length]).ljust(length)


def pad_num(s, length):
    """Pad number to specified length, right-aligned with zeros."""
    return (str(s)[:length]).rjust(length, '0')


def create_a0_record():
    """Create A0 File Header record."""
    line = "A0" + pad_str("Loglig", 8) + "SDIFV3  " + "001" + pad_str("Meet Import", 30)
    line = line.ljust(158)
    return line + "00"


def create_b1_record(meet_name, facility="", city="", start_date="", end_date="", course="S"):
    """
    Create B1 Meet Record.
    
    Args:
        meet_name: Name of the meet (max 30 chars)
        facility: Pool/Facility name (max 22 chars)
        city: City name (max 20 chars)
        start_date: Start date in MMDDYYYY format
        end_date: End date in MMDDYYYY format
        course: L=LCM (50m), S=SCM (25m)
    """
    line = "B1"
    line += pad_str("ISA", 8)        # Org code (Israel Swimming Association)
    line += pad_str("", 8)           # Future use
    line += pad_str(meet_name, 30)   # Meet name
    line += pad_str(facility, 22)    # Facility/Pool
    line += pad_str(city, 20)        # City
    line += pad_str("", 2)           # State (N/A for Israel)
    line += pad_str("ISR", 3)        # Country
    line += course                   # Course: L=LCM, S=SCM
    line += pad_str(start_date, 8)   # Start date MMDDYYYY
    line += pad_str(end_date, 8)     # End date MMDDYYYY
    line += pad_str("0", 4)          # Altitude
    line = line.ljust(158)
    return line + "00"


def create_c1_record(team_code, team_name):
    """Create C1 Team ID Record."""
    line = "C1"
    line += pad_str(team_code, 6)    # Team Code
    line += pad_str(team_name, 30)   # Team Full Name
    line += pad_str(team_name[:30], 30)  # Team Abbreviation
    line += pad_str("", 30)          # Address
    line += pad_str("", 20)          # City
    line += pad_str("", 2)           # State
    line += pad_str("", 10)          # Zip
    line += pad_str("ISR", 3)        # Country
    line = line.ljust(158)
    return line + "00"


def get_gender(swimmer_id, starts, events):
    """Determine swimmer gender based on event category."""
    for start in starts:
        if start['idBib'] == swimmer_id:
            evt_id = start['event']
            for evt in events:
                if evt['event'] == evt_id:
                    cat = evt.get('abCat', '')
                    if 'G' in cat or 'Girls' in cat:
                        return 'F'
                    if 'B' in cat or 'Boys' in cat:
                        return 'M'
                    if 'W' in cat:
                        return 'F'
                    if 'M' in cat and 'Mixed' not in cat:
                        return 'M'
    return 'M'  # Default


def process_data(swimmers, events, starts, output_lines, course_code):
    """Process swimmer and event data to create D1 and D0 records."""
    event_map = {e['event']: e for e in events}
    
    processed_relays = set()
    relay_teams_count = {}
    
    swimmer_starts = {}
    for s in starts:
        sid = s['idBib']
        if sid not in swimmer_starts:
            swimmer_starts[sid] = []
        swimmer_starts[sid].append(s)
    
    for swimmer in swimmers:
        sid = swimmer['id']
        s_starts = swimmer_starts.get(sid, [])
        if not s_starts:
            continue
        
        gender = get_gender(sid, s_starts, events)
        
        # D1 Record (Individual Swimmer)
        team = pad_str(swimmer.get('abNat', 'UNAT'), 4)
        reg_id = pad_str(sid, 14)
        last = pad_str(swimmer['lastname'], 20)
        first = pad_str(swimmer['firstname'], 15)
        dob = f"0101{swimmer['birthyear']}"
        sex = gender
        
        d1 = f"D1{team}ISR{reg_id}{last}{first} {dob}  {sex}"
        d1 = d1.ljust(158) + "00"
        output_lines.append(d1)
        
        # D0 Records (Entries)
        for start in s_starts:
            evt = event_map.get(start['event'])
            if not evt:
                continue
            
            raw_style = evt['idStyle']
            raw_len = evt['idLen'].strip()
            
            # Map Style
            style_map = {'0': 'A', '1': 'D', '2': 'B', '3': 'C', '4': 'E'}
            style_code = style_map.get(raw_style, 'A')
            
            # Map Distance
            dist_map = {
                '0': '50', '1': '100', '2': '200',
                '3': '400', '4': '800', '5': '1500',
                '8': '200',   # 4x50
                '9': '400',   # 4x100
                '10': '800'   # 4x200
            }
            dist_val = dist_map.get(raw_len, '50')
            dist_code = dist_val.rjust(4)
            
            # Check Relay
            is_relay = False
            if raw_len in ['8', '9', '10']:
                is_relay = True
                if raw_style == '4':
                    style_code = 'G'
                elif raw_style == '0':
                    style_code = 'F'
            
            evt_num = pad_str(evt['event'], 4)
            heat = pad_num(start['heat'], 2)
            lane = pad_num(start['lane'], 2)
            
            if is_relay:
                relay_key = (evt_num, heat, lane)
                if relay_key in processed_relays:
                    continue
                
                team_evt_key = (evt_num, team)
                count = relay_teams_count.get(team_evt_key, 0)
                relay_letter = chr(65 + count)
                relay_teams_count[team_evt_key] = count + 1
                
                d0 = f"D0{team}{pad_str('', 14)}{sex}{sex}{dist_code}{style_code}    {pad_str('99',4)}        {evt_num}"
                d0 += "    "
                d0 += "        "
                d0 += course_code
                d0 += course_code
                d0 += heat
                d0 += lane
                d0 += relay_letter
                
                d0 = d0.ljust(158) + "00"
                output_lines.append(d0)
                processed_relays.add(relay_key)
            else:
                d0 = f"D0{team}{reg_id}{sex}{sex}{dist_code}{style_code}    {pad_str('99',4)}        {evt_num}"
                d0 += "    "
                d0 += "        "
                d0 += course_code
                d0 += course_code
                d0 += heat
                d0 += lane
                d0 += " "
                
                d0 = d0.ljust(158) + "00"
                output_lines.append(d0)


def convert_meet(
    lstconc_path,
    lstrace_path,
    lststart_path,
    output_path,
    meet_name="",
    facility="",
    city="",
    start_date="",
    end_date="",
    course="S"
):
    """
    Convert Loglig files to SD3 format.
    
    Args:
        lstconc_path: Path to Lstconc.txt (competitors)
        lstrace_path: Path to Lstrace.txt (events)
        lststart_path: Path to Lststart.txt (start list)
        output_path: Path for output .sd3 file
        meet_name: Name of the competition
        facility: Pool/Facility name
        city: City name
        start_date: Start date (DD/MM/YYYY format, will be converted)
        end_date: End date (DD/MM/YYYY format, will be converted)
        course: 'S' for SCM (25m), 'L' for LCM (50m)
    
    Returns:
        int: Number of records generated
    
    Raises:
        FileNotFoundError: If input file not found
        Exception: On other errors
    """
    # Convert date format from DD/MM/YYYY to MMDDYYYY
    def convert_date(date_str):
        if not date_str or '/' not in date_str:
            return ""
        try:
            parts = date_str.split('/')
            if len(parts) == 3:
                return f"{parts[1]}{parts[0]}{parts[2]}"
        except:
            pass
        return ""
    
    sdif_start_date = convert_date(start_date)
    sdif_end_date = convert_date(end_date) or sdif_start_date
    
    # Load data
    swimmers = load_csv(lstconc_path, encoding='windows-1255')
    events = load_csv(lstrace_path, encoding='windows-1255')
    starts = load_csv(lststart_path, encoding='windows-1255')
    
    if not swimmers:
        raise Exception("לא נמצאו מתחרים בקובץ")
    if not events:
        raise Exception("לא נמצאו מקצים בקובץ")
    if not starts:
        raise Exception("לא נמצא סדר הזנקה בקובץ")
    
    output_lines = []
    
    # A0: File header
    output_lines.append(create_a0_record())
    
    # B1: Meet info
    output_lines.append(create_b1_record(
        meet_name or "Imported Meet",
        facility,
        city,
        sdif_start_date,
        sdif_end_date,
        course
    ))
    
    # C1: Team records
    teams = {}
    for swimmer in swimmers:
        team_code = swimmer.get('abNat', 'UNK')
        team_name = swimmer.get('Code', team_code)
        if team_code not in teams:
            teams[team_code] = team_name
    
    for team_code, team_name in teams.items():
        output_lines.append(create_c1_record(team_code, team_name))
    
    # D1 and D0: Swimmers and entries
    course_code = 'M' if course == 'S' else 'L'
    process_data(swimmers, events, starts, output_lines, course_code)
    
    # Z0: File terminator
    output_lines.append("Z0".ljust(158) + "00")
    
    # Write output
    with open(output_path, 'w', encoding='windows-1255') as f:
        for line in output_lines:
            f.write(line + "\n")
    
    return len(output_lines)

