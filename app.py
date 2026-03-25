import os
import sqlite3
import datetime
import configparser
import requests
import xml.etree.ElementTree as ET
from functools import wraps
from flask import Flask, request, jsonify, session, send_from_directory, render_template, make_response, send_file
import openpyxl
from io import BytesIO

app = Flask(__name__)
try:
    with open('.secret_key', 'rb') as f:
        app.secret_key = f.read()
except FileNotFoundError:
    app.secret_key = os.urandom(24)
    with open('.secret_key', 'wb') as f:
        f.write(app.secret_key)

# Paths
BASE_DIR = os.path.dirname(os.path.abspath(__name__))
SNAPSHOTS_DIR = os.path.join(BASE_DIR, 'snapshots')
DB_PATH = os.path.join(BASE_DIR, 'history.db')
CONFIG_PATH = os.path.join(BASE_DIR, 'config.ini')

# Ensure snapshots dir exists
os.makedirs(SNAPSHOTS_DIR, exist_ok=True)

# Load config
config = configparser.ConfigParser()
if not os.path.exists(CONFIG_PATH):
    with open(CONFIG_PATH, 'w') as f:
        f.write("[server]\nurl = https://localhost:8443\n[app]\nport = 5000\nverify_ssl = false\n")
config.read(CONFIG_PATH)

VERIFY_SSL = config.getboolean('app', 'verify_ssl', fallback=False)

import ssl
from requests.adapters import HTTPAdapter
from urllib3.util.ssl_ import create_urllib3_context
import urllib3

urllib3.disable_warnings()

class UnsafeLegacyAdapter(HTTPAdapter):
    def init_poolmanager(self, *args, **kwargs):
        ctx = create_urllib3_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
        ctx.options |= ssl.OP_LEGACY_SERVER_CONNECT
        try:
            ctx.minimum_version = ssl.TLSVersion.TLSv1
            ctx.set_ciphers('ALL:@SECLEVEL=0')
        except Exception:
            try:
                ctx.set_ciphers('DEFAULT')
                ctx.options &= ~ssl.OP_NO_TLSv1
                ctx.options &= ~ssl.OP_NO_TLSv1_1
            except Exception:
                pass
        kwargs['ssl_context'] = ctx
        return super(UnsafeLegacyAdapter, self).init_poolmanager(*args, **kwargs)

api_session = requests.Session()
api_session.mount("https://", UnsafeLegacyAdapter())
api_session.mount("http://", HTTPAdapter())


def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''
        CREATE TABLE IF NOT EXISTS history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT NOT NULL,
            object_name TEXT NOT NULL,
            value_added TEXT NOT NULL,
            value_type TEXT NOT NULL,
            values_before TEXT,
            snapshot_path TEXT,
            status TEXT NOT NULL,
            error_message TEXT,
            rollback_of_id INTEGER
        )
    ''')
    conn.commit()
    conn.close()

init_db()


def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'url' not in session or 'username' not in session or 'password' not in session:
            return jsonify({'success': False, 'message': 'Not authenticated'}), 401
        return f(*args, **kwargs)
    return decorated_function


def strip_ns(tag):
    return tag.split('}')[-1] if '}' in tag else tag

def get_val(elem, target_tag):
    for child in elem.iter():
        if strip_ns(child.tag) == target_tag:
            return child.text or ''
    return ''


@app.route('/')
def index():
    return render_template('index.html', server_url=config.get('server', 'url', fallback='https://localhost:8443'))


@app.route('/api/connect', methods=['POST'])
def connect():
    data = request.json
    url = data.get('url')
    username = data.get('username')
    password = data.get('password')

    try:
        # Test connection by making a lightweight API call
        resp = api_session.get(
            f"{url}/xmlapi.svc?service=sensor&HH$pageSize=1",
            auth=(username, password),
            verify=VERIFY_SSL,
            timeout=10
        )
        if resp.status_code == 200:
            session['url'] = url
            session['username'] = username
            session['password'] = password
            return jsonify({'success': True, 'message': 'Connected successfully'})
        elif resp.status_code == 401:
            return jsonify({'success': False, 'message': 'Authentication failed — check credentials'}), 401
        else:
            return jsonify({'success': False, 'message': f'Server returned status code {resp.status_code}'}), 500
    except requests.exceptions.Timeout:
        return jsonify({'success': False, 'message': 'Connection timed out'}), 504
    except Exception as e:
        return jsonify({'success': False, 'message': f'Connection error: {str(e)}'}), 500


@app.route('/api/disconnect', methods=['POST'])
def disconnect():
    session.clear()
    return jsonify({'success': True})


@app.route('/api/fetch-alerts', methods=['POST'])
@login_required
def fetch_alerts():
    data = request.json
    params = {'service': 'alert'}
    
    if data.get('timeRange') == 'custom':
         if data.get('fromTime'): params['HH$ExecutionTimeFrom'] = data.get('fromTime')
         if data.get('toTime'): params['HH$ExecutionTimeTo'] = data.get('toTime')
    elif data.get('timeRange'):
        params['HH$TimeBackPeriod'] = data.get('timeRange') # e.g., 3600000

    if data.get('ruleName'):
        params['HH$RuleName'] = data.get('ruleName')
        
    if data.get('resolution') and data.get('resolution') != 'All':
        params['HH$ResolveNames'] = data.get('resolution')
        
    params['HH$pageSize'] = data.get('maxResults', 5000)

    try:
        url = session['url']
        resp = api_session.get(
            f"{url}/xmlapi.svc",
            params=params,
            auth=(session['username'], session['password']),
            verify=VERIFY_SSL,
            timeout=30
        )
        if resp.status_code != 200:
            return jsonify({'success': False, 'message': f'Failed to fetch alerts (HTTP {resp.status_code})'}), 500

        root = ET.fromstring(resp.content)
        if root.get('state') == 'error': return jsonify({'success': False, 'message': 'Session expired or API error'}), 401
        
        with open("debug_alerts.xml", "wb") as f: f.write(resp.content)
        
        alerts = []
        
        # We need to deduplicate them based on: ExecUser + OSUser + ExecProgram + SourceHost + SourceIP + CmdType + RuleName + Severity
        # But we also want to keep track of alert IDs to resolve them later
        dedup_map = {}
        
        priority = {'high': 5, 'medium': 4, 'low': 3, 'notice': 2, 'info': 1, 'unknown': 0}
        display_sev = {'high': 'High', 'medium': 'Medium', 'low': 'Low', 'notice': 'Notice', 'info': 'Info', 'unknown': 'Unknown'}

        for alert in root.findall('.//*'):
            if strip_ns(alert.tag) == 'alert':
                # Extract fields using recursive namespace-agnostic helper
                exec_user = get_val(alert, 'execUser')
                os_user = get_val(alert, 'osUser')
                app_name = get_val(alert, 'execProgram')
                host = get_val(alert, 'sourceHost')
                ip = get_val(alert, 'sourceIP')
                cmd_type = get_val(alert, 'cmdType')
                severity = get_val(alert, 'severity') or get_val(alert, 'level') or 'Unknown'
                
                rule_name = ''
                rules = None
                for child in alert.iter():
                    if strip_ns(child.tag) == 'rules':
                        rules = child
                        break
                if rules is not None:
                     rule_name = get_val(rules, 'name')
                
                sql = get_val(alert, 'operation')
                db_name = ''
                for child in alert.iter():
                    if strip_ns(child.tag) == 'database':
                        db_name = get_val(child, 'name')
                        break
                        
                alert_id = get_val(alert, 'id')
                exec_time = get_val(alert, 'executionTime')
                
                
                raw_sev = (severity or 'unknown').lower()
                new_sev = raw_sev if raw_sev in priority else 'unknown'
                
                key = f"{exec_user}|{os_user}|{app_name}|{host}|{ip}|{cmd_type}|{rule_name}|{new_sev}"
                
                if key not in dedup_map:
                    dedup_map[key] = {
                        'execUser': exec_user,
                        'osUser': os_user,
                        'application': app_name,
                        'hostname': host,
                        'ip': ip,
                        'cmdType': cmd_type,
                        'ruleName': rule_name,
                        'sqlStatement': sql,
                        'database': db_name,
                        'executionTime': exec_time,
                        'count': 0,
                        'alertIds': [],
                        'severity': display_sev[new_sev]
                    }
                
                dedup_map[key]['count'] += 1
                if alert_id:
                     dedup_map[key]['alertIds'].append(alert_id)
        
        return jsonify({'success': True, 'alerts': list(dedup_map.values())})

    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500


@app.route('/api/rule-objects', methods=['GET'])
@login_required
def get_rule_objects():
    try:
        url = session['url']
        resp = api_session.get(
            f"{url}/xmlapi.svc?service=ruleobject&action=list",
            auth=(session['username'], session['password']),
            verify=VERIFY_SSL,
            timeout=10
        )
        if resp.status_code != 200:
            return jsonify({'success': False, 'message': 'Failed to fetch rule objects'}), 500
            
        with open("debug_rule_objects.xml", "w", encoding="utf-8") as f:
            f.write(resp.text)
            
        root = ET.fromstring(resp.content)
        if root.get('state') == 'error': return jsonify({'success': False, 'message': 'Session expired or API error'}), 401
        
        objects = []
        for obj in root.findall('.//*'):
            if strip_ns(obj.tag) == 'ruleObject':
                 name = get_val(obj, 'name')
                 if name:
                     objects.append({'name': name, 'type': get_val(obj, 'type')})
        
        return jsonify({'success': True, 'rule_objects': objects})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500


@app.route('/api/rule-object', methods=['GET'])
@login_required
def get_rule_object():
    name = request.args.get('name')
    try:
        url = session['url']
        resp = api_session.get(
            f"{url}/xmlapi.svc?service=ruleobject&object-name={name}",
            auth=(session['username'], session['password']),
            verify=VERIFY_SSL,
            timeout=10
        )
        if resp.status_code != 200:
            return jsonify({'success': False, 'message': f'Failed to fetch {name}'}), 500
            
        root = ET.fromstring(resp.content)
        
        # Extract raw values
        values_raw = ""
        # The structure is tricky, sentrigo API lists values
        parameter = root.find('.//*{*}parameter[{*}name="value"]')
        if parameter is not None:
             values_raw = parameter.findtext('.//*{*}value', '')
        elif '<error>' in resp.text.lower():
             return jsonify({'success': False, 'message': f'Rule Object {name} not found'})
             
        return jsonify({'success': True, 'object_name': name, 'values_raw': values_raw})
    except Exception as e:
         return jsonify({'success': False, 'message': str(e)}), 500


@app.route('/api/execute', methods=['POST'])
@login_required
def execute():
    data = request.json
    object_name = data.get('object_name')
    value_to_add = data.get('value')
    val_type = data.get('type')
    alert_ids = data.get('alert_ids', [])
    
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    timestamp_fs = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    
    snapshot_filename = f"{object_name}_{timestamp_fs}.txt"
    snapshot_path = os.path.join(SNAPSHOTS_DIR, snapshot_filename)
    
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    
    url = session['url']
    auth = (session['username'], session['password'])
    
    try:
        # 1. Read current values
        resp_read = api_session.get(
            f"{url}/xmlapi.svc?service=ruleobject&object-name={object_name}",
            auth=auth,
            verify=VERIFY_SSL,
            timeout=10
        )
        if resp_read.status_code != 200 or '<error>' in resp_read.text.lower():
            raise Exception(f"Rule Object '{object_name}' not found or error reading.")
            
        root_read = ET.fromstring(resp_read.content)
        values_raw = ""
        parameter = root_read.find('.//*{*}parameter[{*}name="value"]')
        if parameter is not None:
             values_raw = parameter.findtext('.//*{*}value', '')
             
        # Format the value to add
        formatted_value = value_to_add
             
        # 2. Save snapshot log
        with open(snapshot_path, 'w') as f:
            f.write("====================================================\n")
            f.write(" TRELLIX DAM - RULE OBJECT SNAPSHOT\n")
            f.write("====================================================\n")
            f.write(f"Object Name : {object_name}\n")
            f.write(f"Captured At : {timestamp}\n")
            f.write(f"Action Type : APPEND\n")
            f.write(f"Value Added : {formatted_value}\n")
            f.write(f"Value Type  : {val_type}\n\n")
            f.write("--- VALUES BEFORE THIS CHANGE ---\n")
            f.write(values_raw + "\n")
            f.write("====================================================\n")
            
        # 3. Insert PENDING into history.db
        c.execute('''
            INSERT INTO history (timestamp, object_name, value_added, value_type, values_before, snapshot_path, status, error_message, rollback_of_id)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (timestamp, object_name, value_to_add, val_type, values_raw, f"snapshots/{snapshot_filename}", 'PENDING', '', None))
        history_id = c.lastrowid
        conn.commit()
        
        # 4. Execute API write (APPEND)
        resp_write = api_session.get(
            f"{url}/xmlapi.svc",
            params={
                'service': 'ruleobject',
                'action': 'set',
                'object-name': object_name,
                'value-append': formatted_value
            },
             auth=auth,
             verify=VERIFY_SSL,
             timeout=30
        )
        
        if resp_write.status_code != 200 or '<error>' in resp_write.text.lower():
             error_msg = "Unknown error"
             if '<message>' in resp_write.text:
                 root_err = ET.fromstring(resp_write.content)
                 error_msg = root_err.findtext('.//*{*}message', 'API Error')
             raise Exception(error_msg)
             
        # 5. Determine if we should Auto-Resolve Alerts
        if alert_ids:
             # We can resolve alerts by ID. The API accepts one ID or multiple?
             # Let's resolve each alert ID by doing a bulk resolve if the API supports it, 
             # wait, it says HH$Id is long. Can we do comma separated? We might have to loop 
             # or just pass them. To be safe, we loop if it doesn't take CSV.
             # Wait, section 11 Resolve Alerts says: "QUERY parameters are used to select which alerts will be resolved: HH$Id - long"
             # Since it says 'long' and not 'CSV list of longs', we might have to resolve them individually, or we can just send multiple HH$Id parameters.
             # Let's try to resolve using the same filters if possible? But we deduplicated them.
             # Actually, if we just update the rule object, the alerts are handled. Auto-resolving by ID is best.
             try:
                 for aid in alert_ids:
                     # Only pass HH$Id. Note that we should probably just send a few to not overwhelm it.
                     api_session.get(
                         f"{url}/xmlapi.svc",
                         params={
                             'service': 'resolve-alerts',
                             'HH$Id': aid,
                             'HH$$resolveName': 'False Alarm',
                             'HH$$resolveReason': f'Updated via Automation Tool (Object: {object_name})'
                         },
                         auth=auth,
                         verify=VERIFY_SSL,
                         timeout=5
                     )
             except Exception as e:
                 print(f"Warning: Failed to auto-resolve some alerts: {e}")
                 pass # We don't fail the append if auto-resolve fails


        # 6. Mark SUCCESS
        c.execute('UPDATE history SET status = "SUCCESS" WHERE id = ?', (history_id,))
        conn.commit()
        conn.close()
        
        return jsonify({
            'success': True, 
            'object_name': object_name, 
            'value_added': formatted_value, 
            'snapshot_path': f"snapshots/{snapshot_filename}", 
            'error_message': None
        })
        
    except Exception as e:
        c.execute('UPDATE history SET status = "FAILED", error_message = ? WHERE id = ?', (str(e), history_id))
        conn.commit()
        conn.close()
        return jsonify({
             'success': False, 
             'object_name': object_name,
             'value_added': formatted_value if 'formatted_value' in locals() else value_to_add,
             'snapshot_path': f"snapshots/{snapshot_filename}" if 'snapshot_filename' in locals() else "",
             'error_message': str(e)
        })


@app.route('/api/history', methods=['GET'])
@login_required
def get_history():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute('SELECT * FROM history ORDER BY id DESC')
    rows = [dict(r) for r in c.fetchall()]
    conn.close()
    return jsonify({'success': True, 'history': rows})


@app.route('/api/rollback', methods=['POST'])
@login_required
def rollback():
    data = request.json
    history_id = data.get('history_id')
    
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    
    c.execute('SELECT * FROM history WHERE id = ?', (history_id,))
    orig = c.fetchone()
    
    if not orig:
        conn.close()
        return jsonify({'success': False, 'message': 'History entry not found'}), 404
        
    if orig['status'] != 'SUCCESS':
         conn.close()
         return jsonify({'success': False, 'message': 'Only SUCCESS entries can be rolled back'}), 400
         
    object_name = orig['object_name']
    val_type = orig['value_type']
    value_to_remove = orig['value_added']
    
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    timestamp_fs = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    snapshot_filename = f"{object_name}_RB_{timestamp_fs}.txt"
    snapshot_path = os.path.join(SNAPSHOTS_DIR, snapshot_filename)
    
    url = session['url']
    auth = (session['username'], session['password'])
    
    try:
        # Read current
        resp_read = api_session.get(
            f"{url}/xmlapi.svc?service=ruleobject&object-name={object_name}",
            auth=auth,
            verify=VERIFY_SSL,
            timeout=10
        )
        values_raw = ""
        if resp_read.status_code == 200:
             root_read = ET.fromstring(resp_read.content)
             parameter = root_read.find('.//*{*}parameter[{*}name="value"]')
             if parameter is not None: values_raw = parameter.findtext('.//*{*}value', '')
             
        formatted_value = value_to_remove
        with open(snapshot_path, 'w') as f:
            f.write("====================================================\n")
            f.write(" TRELLIX DAM - RULE OBJECT ROLLBACK SNAPSHOT\n")
            f.write("====================================================\n")
            f.write(f"Object Name : {object_name}\n")
            f.write(f"Captured At : {timestamp}\n")
            f.write(f"Action Type : DELETE\n")
            f.write(f"Value Remov : {formatted_value}\n")
            f.write(f"Value Type  : {val_type}\n\n")
            f.write("--- VALUES BEFORE THIS CHANGE ---\n")
            f.write(values_raw + "\n")
            f.write("====================================================\n")
            
        c.execute('''
            INSERT INTO history (timestamp, object_name, value_added, value_type, values_before, snapshot_path, status, error_message, rollback_of_id)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (timestamp, object_name, value_to_remove, val_type, values_raw, f"snapshots/{snapshot_filename}", 'PENDING', '', history_id))
        new_history_id = c.lastrowid
        conn.commit()
            
        resp_write = api_session.get(
            f"{url}/xmlapi.svc",
            params={
                'service': 'ruleobject',
                'action': 'set',
                'object-name': object_name,
                'value-delete': formatted_value
            },
             auth=auth,
             verify=VERIFY_SSL,
             timeout=30
        )
        
        if resp_write.status_code != 200 or '<error>' in resp_write.text.lower():
             error_msg = "Unknown error"
             if '<message>' in resp_write.text:
                 root_err = ET.fromstring(resp_write.content)
                 error_msg = root_err.findtext('.//*{*}message', 'API Error')
             raise Exception(error_msg)
             
        c.execute('UPDATE history SET status = "SUCCESS" WHERE id = ?', (new_history_id,))
        c.execute('UPDATE history SET status = "ROLLED_BACK" WHERE id = ?', (history_id,))
        conn.commit()
        conn.close()
        
        return jsonify({'success': True})
        
    except Exception as e:
        c.execute('UPDATE history SET status = "FAILED", error_message = ? WHERE id = ?', (str(e), new_history_id))
        conn.commit()
        conn.close()
        return jsonify({'success': False, 'message': str(e)}), 500


@app.route('/api/inventory/sensors', methods=['GET'])
@login_required
def get_sensors():
    url = session['url']
    auth = (session['username'], session['password'])
    try:
        resp = api_session.get(f"{url}/xmlapi.svc", params={'service': 'sensor'}, auth=auth, verify=VERIFY_SSL, timeout=30)
        if resp.status_code != 200: 
            with open(os.path.join(BASE_DIR, 'api_error.log'), 'wb') as f: f.write(str(resp.status_code).encode() + b'\n' + resp.content)
            return jsonify({'success': False, 'message': 'API Error'}), 500
        
        with open(os.path.join(BASE_DIR, 'sensors_debug.xml'), 'wb') as f: f.write(resp.content)
        root = ET.fromstring(resp.content)
        if root.get('state') == 'error': return jsonify({'success': False, 'message': 'Session expired or API error'}), 401
        sensors = []
        for sensor in root.findall('.//*'):
            tname = strip_ns(sensor.tag).lower()
            if tname == 'sensor':
                sensors.append({
                    'id': get_val(sensor, 'id'),
                    'name': get_val(sensor, 'name'),
                    'hostName': get_val(sensor, 'hostName') or get_val(sensor, 'hostname'),
                    'ip': get_val(sensor, 'ip'),
                    'status': get_val(sensor, 'status'),
                    'approved': get_val(sensor, 'approved')
                })
        return jsonify({'success': True, 'sensors': sensors})
    except Exception as e:
        with open(os.path.join(BASE_DIR, 'api_error.log'), 'a') as f: f.write("Exception SENSORS: " + str(e) + "\n")
        return jsonify({'success': False, 'message': str(e)}), 500


@app.route('/api/inventory/dbms', methods=['GET'])
@login_required
def get_dbms():
    url = session['url']
    auth = (session['username'], session['password'])
    try:
        # Use service=sensor since the API nests database information there, bypassing unsupported service endpoints
        resp = api_session.get(f"{url}/xmlapi.svc", params={'service': 'sensor'}, auth=auth, verify=VERIFY_SSL, timeout=30)
        if resp.status_code != 200: 
            with open(os.path.join(BASE_DIR, 'api_error.log'), 'wb') as f: f.write(str(resp.status_code).encode() + b'\n' + resp.content)
            return jsonify({'success': False, 'message': 'API Error'}), 500
        
        root = ET.fromstring(resp.content)
        if root.get('state') == 'error': return jsonify({'success': False, 'message': 'Session expired or API error'}), 401
        dbs = []
        for db in root.findall('.//*'):
            tname = strip_ns(db.tag).lower()
            if tname == 'database':
                import re
                raw_name = get_val(db, 'name') or ''
                m_inst = re.match(r'^([^(]+)', raw_name)
                instance = m_inst.group(1).strip() if m_inst else raw_name
                m_ip = re.search(r'Hostname:\s*([^)]+)', raw_name)
                ip = m_ip.group(1).strip() if m_ip else ''
                db_type = 'MSSQL' if '\\' in instance else 'Oracle' if 'SID' in raw_name else 'Unknown'
                dbs.append({
                    'id': get_val(db, 'id'),
                    'name': raw_name,
                    'instance': instance,
                    'host': ip,
                    'ip': ip,
                    'status': get_val(db, 'status'),
                    'approved': get_val(db, 'approved'),
                    'type': db_type,
                    'version': 'Unknown',
                    'cluster': 'False'
                })
        return jsonify({'success': True, 'dbms': dbs})
    except Exception as e:
        with open(os.path.join(BASE_DIR, 'api_error.log'), 'a') as f: f.write("Exception DBMS: " + str(e) + "\n")
        return jsonify({'success': False, 'message': str(e)}), 500


@app.route('/api/export-inventory', methods=['GET'])
@login_required
def export_inventory():
    url = session['url']
    auth = (session['username'], session['password'])
    try:
        wb = openpyxl.Workbook()
        ws_sensors = wb.active
        ws_sensors.title = "Sensors"
        ws_sensors.append(["Name", "Status"])
        
        ws_dbms = wb.create_sheet(title="DBMSs")
        ws_dbms.append(["Name", "IP", "Instance Name", "Status", "Type", "Version", "Cluster Mention"])

        # Fetch SENSORS
        try:
             s_resp = api_session.get(f"{url}/xmlapi.svc", params={'service': 'sensor'}, auth=auth, verify=VERIFY_SSL, timeout=30)
             if s_resp.status_code == 200:
                  root = ET.fromstring(s_resp.content)
                  for sensor in root.findall('.//*'):
                       tname = strip_ns(sensor.tag).lower()
                       if tname == 'sensor':
                            appr = get_val(sensor, 'approved')
                            stat = get_val(sensor, 'status')
                            name = get_val(sensor, 'name')
                            if appr and 'PENDING' not in appr.upper() and stat and 'DELETED' not in stat.upper():
                                ws_sensors.append([name, stat])
        except Exception: pass

        # Fetch DBMS via sensor service
        try:
             d_resp = api_session.get(f"{url}/xmlapi.svc", params={'service': 'sensor'}, auth=auth, verify=VERIFY_SSL, timeout=30)
             if d_resp.status_code == 200:
                  root = ET.fromstring(d_resp.content)
                  for db in root.findall('.//*'):
                       tname = strip_ns(db.tag).lower()
                       if tname == 'database':
                            appr = get_val(db, 'approved')
                            stat = get_val(db, 'status')
                            if appr and 'PENDING' not in appr.upper() and stat and 'DELETED' not in stat.upper():
                                import re
                                raw_name = get_val(db, 'name') or ''
                                m_inst = re.match(r'^([^(]+)', raw_name)
                                instance = m_inst.group(1).strip() if m_inst else raw_name
                                m_ip = re.search(r'Hostname:\s*([^)]+)', raw_name)
                                ip = m_ip.group(1).strip() if m_ip else ''
                                db_type = 'MSSQL' if '\\' in instance else 'Oracle' if 'SID' in raw_name else 'Unknown'
                                
                                ws_dbms.append([
                                    raw_name,
                                    ip,
                                    instance,
                                    stat,
                                    db_type,
                                    'Unknown',
                                    ''
                                ])
        except Exception: pass

        stream = BytesIO()
        wb.save(stream)
        stream.seek(0)
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        return send_file(stream, download_name=f'Trellix_Inventory_{timestamp}.xlsx', as_attachment=True)

    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500


@app.route('/snapshots/<path:filename>')
@login_required
def serve_snapshot(filename):
    return send_from_directory(SNAPSHOTS_DIR, filename)


if __name__ == '__main__':
    port = int(config.get('app', 'port', fallback=5000))
    print(f"Starting Trellix Exception Console on http://localhost:{port}")
    app.run(host='0.0.0.0', port=port, debug=True)
