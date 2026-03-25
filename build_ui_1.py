<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Trellix Exception Console</title>
    <style>
        :root {
            --bg: #0d1117;
            --surface: #161b22;
            --surface-hover: #21262d;
            --border: rgba(255,255,255,0.08);
            --border-hover: rgba(255,255,255,0.15);
            --text-main: #c9d1d9;
            --text-muted: #8b949e;
            --accent: #6366f1;
            --accent-hover: #4f46e5;
            --danger: transparent;
            --danger-border: #f85149;
            --success: #238636;
            --warning: #d29922;
            --teal: #1D9E75;
            --purple: #8b5cf6;
            --amber: #f59e0b;
        }
        body { margin: 0; background: var(--bg); color: var(--text-main); font-family: system-ui, -apple-system, sans-serif; }
        * { box-sizing: border-box; }
        
        /* Layout */
        .header { background: var(--bg); border-bottom: 1px solid var(--border); padding: 0 24px; display: flex; align-items: center; justify-content: space-between; height: 60px; position: sticky; top: 0; z-index: 100; }
        .logo { font-weight: 600; font-size: 16px; display: flex; align-items: center; gap: 8px; }
        .logo svg { width: 18px; fill: var(--accent); }
        .tabs { display: flex; gap: 4px; height: 100%; }
        .tab { display: flex; align-items: center; padding: 0 16px; cursor: pointer; color: var(--text-muted); font-size: 14px; font-weight: 500; border-bottom: 2px solid transparent; transition: all 0.2s; }
        .tab:hover { color: var(--text-main); background: var(--surface); }
        .tab.active { color: var(--text-main); border-bottom-color: var(--accent); }
        
        .container { max-width: 1400px; margin: 0 auto; padding: 32px 24px; display: none; }
        .container.active { display: flex; flex-direction: column; gap: 24px; }
        
        /* Cards & Widgets */
        .card { background: var(--surface); border: 1px solid var(--border); border-radius: 12px; padding: 20px; }
        .card-title { font-size: 14px; font-weight: 600; margin: 0 0 16px 0; color: var(--text-main); display: flex; justify-content: space-between; align-items: center; }
        
        /* Grid Layouts */
        .grid-3 { display: grid; grid-template-columns: repeat(3, 1fr); gap: 24px; }
        .grid-2-asym { display: grid; grid-template-columns: 2fr 1fr; gap: 24px; }
        .grid-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 24px; }
        @media (max-width: 900px) { .grid-3, .grid-2-asym, .grid-2 { grid-template-columns: 1fr; } }
        
        /* Stat Cards */
        .stat-label { font-size: 11px; text-transform: uppercase; color: var(--text-muted); font-weight: 600; margin-bottom: 8px; }
        .stat-value { font-size: 28px; font-weight: 500; margin-bottom: 4px; display: flex; align-items: center; gap: 12px; }
        .stat-sub { font-size: 12px; color: var(--text-muted); }
        .badge { padding: 2px 8px; border-radius: 12px; font-size: 12px; font-weight: 600; display: inline-flex; align-items: center; justify-content: center; }
        .badge.amber { background: rgba(245,158,11,0.1); color: var(--amber); }
        .badge.green { background: rgba(35,134,54,0.1); color: var(--success); }
        
        /* Form & Buttons */
        input, select { background: var(--bg); border: 1px solid rgba(255,255,255,0.12); color: var(--text-main); padding: 8px 12px; border-radius: 8px; outline: none; transition: border-color 0.2s; font-family: inherit; font-size: 14px; }
        input:focus, select:focus { border-color: var(--accent); }
        button { background: var(--accent); color: #fff; border: none; padding: 8px 16px; border-radius: 8px; font-size: 14px; font-weight: 500; cursor: pointer; transition: opacity 0.2s; display: inline-flex; align-items: center; justify-content: center; gap: 8px; font-family: inherit; }
        button:hover { opacity: 0.9; }
        button:disabled { opacity: 0.5; cursor: not-allowed; }
        button.danger { background: var(--danger); border: 1px solid var(--danger-border); color: var(--danger-border); }
        button.danger:hover { background: rgba(248,81,73,0.1); }
        button.secondary { background: transparent; border: 1px solid var(--border); color: var(--text-main); }
        button.secondary:hover { background: var(--surface-hover); }
        
        .spinner { width: 14px; height: 14px; border: 2px solid rgba(255,255,255,0.3); border-radius: 50%; border-top-color: #fff; animation: spin 1s linear infinite; display: none; }
        button:disabled .spinner { display: inline-block; }
        @keyframes spin { to { transform: rotate(360deg); } }
        
        /* Tables */
        .table-wrap { overflow-x: auto; }
        table { width: 100%; border-collapse: collapse; font-size: 13px; text-align: left; }
        th { color: var(--text-muted); font-weight: 500; padding: 12px; border-bottom: 1px solid var(--border); white-space: nowrap; }
        td { padding: 12px; border-bottom: 0.5px solid var(--border); color: var(--text-main); }
        tr:hover td { background: var(--surface-hover); }
        .mono { font-family: monospace; }
        
        /* Badges for CMD */
        .cmd-pill { padding: 2px 8px; border-radius: 4px; font-size: 11px; font-weight: 600; font-family: monospace; display: inline-block; }
        .cmd-select { background: rgba(29,158,117,0.1); color: var(--teal); border: 1px solid rgba(29,158,117,0.4); }
        .cmd-insert { background: rgba(245,158,11,0.1); color: var(--amber); border: 1px solid rgba(245,158,11,0.4); }
        .cmd-delete { background: rgba(248,81,73,0.1); color: var(--danger-border); border: 1px solid rgba(248,81,73,0.4); }
        .cmd-update { background: rgba(139,92,246,0.1); color: var(--purple); border: 1px solid rgba(139,92,246,0.4); }
        .cmd-default { background: var(--border); color: var(--text-main); border: 1px solid var(--border-hover); }
        
        /* Login Screen */
        #login-screen { position: fixed; inset: 0; background: var(--bg); display: flex; align-items: center; justify-content: center; z-index: 1000; }
        .login-box { background: var(--surface); border: 1px solid var(--border); width: 360px; padding: 32px; border-radius: 12px; box-shadow: 0 24px 48px rgba(0,0,0,0.5); }
        
        /* Expandable Table Row */
        .row-expandable { cursor: pointer; }
        .row-expanded { display: none; background: #0f131a; }
        .row-expanded.open { display: table-row; }
        .sql-box { font-family: monospace; background: var(--bg); padding: 12px; border: 1px solid var(--border); border-radius: 6px; overflow-x: auto; color: var(--success); font-size: 12px; white-space: pre-wrap; }
        
        /* Map Cards */
        .map-card { background: var(--surface); border: 1px solid var(--border); border-radius: 12px; overflow: hidden; margin-bottom: 16px; }
        .map-header { padding: 12px 16px; border-bottom: 1px solid var(--border); display: flex; justify-content: space-between; align-items: center; background: rgba(255,255,255,0.02); }
        .map-body { padding: 16px; }
        .map-tr.checked { border-left: 3px solid var(--accent); background: rgba(99,102,241,0.05); }
        
        /* Floating CTA */
        .floating-cta { position: fixed; bottom: 32px; right: 32px; padding: 16px 32px; font-size: 16px; box-shadow: 0 12px 24px rgba(0,0,0,0.4); z-index: 50; display: none; }
        
        /* Checkbox styling */
        input[type="checkbox"] { appearance: none; width: 16px; height: 16px; border: 1px solid var(--border-hover); border-radius: 4px; background: var(--bg); cursor: pointer; position: relative; }
        input[type="checkbox"]:checked { background: var(--accent); border-color: var(--accent); }
        input[type="checkbox"]:checked::after { content: ''; position: absolute; left: 5px; top: 1px; width: 4px; height: 10px; border: solid white; border-width: 0 2px 2px 0; transform: rotate(45deg); }
        
        /* Fallback select vs input */
        .ro-target-box { display: flex; flex-direction: column; gap: 8px; }
        .ro-preview-pane { font-size: 11px; color: var(--text-muted); display: none; margin-top: 4px; padding: 8px; background: rgba(0,0,0,0.2); border-radius: 4px; font-family: monospace; white-space: pre-wrap; word-break: break-all;}
        
        /* Exec Terminal */
        .terminal { background: #0a0c10; border: 1px solid var(--border); border-radius: 8px; padding: 16px; font-family: monospace; font-size: 13px; height: 300px; overflow-y: auto; }
        .term-success { color: var(--success); }
        .term-error { color: var(--danger-border); }
        
        /* Toast */
        #toast-container { position: fixed; bottom: 20px; left: 50%; transform: translateX(-50%); display: flex; flex-direction: column; gap: 8px; z-index: 2000; }
        .toast { background: var(--surface-hover); border: 1px solid var(--border); color: var(--text-main); padding: 12px 24px; border-radius: 8px; font-size: 14px; box-shadow: 0 8px 16px rgba(0,0,0,0.3); opacity: 1; transition: opacity 0.3s; }
        
        /* Modal */
        .modal-overlay { position: fixed; inset: 0; background: rgba(0,0,0,0.8); z-index: 2000; display: none; align-items: center; justify-content: center; backdrop-filter: blur(4px); }
        .modal-overlay.active { display: flex; }
    </style>
</head>
<body>

<div id="login-screen">
    <div class="login-box">
        <div style="text-align:center; margin-bottom:24px;">
            <svg style="width:32px; fill:var(--accent); margin-bottom:16px;" viewBox="0 0 24 24"><path d="M12 2L2 7l10 5 10-5-10-5zM2 17l10 5 10-5M2 12l10 5 10-5"/></svg>
            <h2 style="margin:0; font-size:20px;">Trellix Controller</h2>
            <p style="color:var(--text-muted); font-size:13px; margin-top:8px;">Authenticate to DAM proxy</p>
        </div>
        <input type="text" id="login-url" placeholder="https://localhost:8443" style="width:100%; margin-bottom:12px;" value="https://localhost:8443">
        <input type="text" id="login-username" placeholder="Username" style="width:100%; margin-bottom:12px;" value="admin">
        <input type="password" id="login-password" placeholder="Password" style="width:100%; margin-bottom:24px;">
        <div id="login-error" style="color:var(--danger-border); font-size:13px; margin-bottom:12px; display:none;"></div>
        <button id="btn-connect" style="width:100%;" onclick="connect()">
            <span class="spinner" id="login-spin"></span> Connect via API
        </button>
    </div>
</div>

<div class="header" id="app-header" style="display:none;">
    <div class="logo">
        <svg viewBox="0 0 24 24"><path d="M12 2L2 7l10 5 10-5-10-5zM2 17l10 5 10-5M2 12l10 5 10-5"/></svg>
        Exception Console
    </div>
    <div class="tabs">
        <div class="tab active" onclick="switchTab('tab-dash')">Dashboard</div>
        <div class="tab" onclick="switchTab('tab-fetch')">Fetch Alerts</div>
        <div class="tab" onclick="switchTab('tab-map')">Approve & Map <span id="nav-map-badge" class="badge amber" style="margin-left:8px; display:none;">0</span></div>
        <div class="tab" onclick="switchTab('tab-exec')">Execute <span id="nav-exec-badge" class="badge green" style="margin-left:8px; display:none;">0</span></div>
        <div class="tab" onclick="switchTab('tab-hist')">History</div>
    </div>
    <div style="font-size:13px; color:var(--text-muted); display:flex; align-items:center; gap:16px;">
        <span id="conn-status"></span>
        <button class="secondary" style="padding:4px 12px;" onclick="disconnect()">Logout</button>
    </div>
</div>
