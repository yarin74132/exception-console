
// Global State
let currentAlerts = [];
let selectedMapping = [];
let execQueue = [];
let ruleObjectsList = [];

const CHART_COLORS = ['#6366f1', '#1D9E75', '#EF9F27', '#D85A30', '#AFA9EC', '#06b6d4', '#ec4899'];

function $(id) { return document.getElementById(id); }

function showToast(msg, isErr=false) {
    const t = document.createElement('div');
    t.className = 'toast'; t.innerText = msg;
    if(isErr) t.style.borderLeftColor = 'var(--danger-border)';
    $('toast-container').appendChild(t);
    setTimeout(()=> { t.style.opacity = '0'; setTimeout(()=>t.remove(), 300); }, 3000);
}

function switchTab(tId) {
    document.querySelectorAll('.tab').forEach(t=>t.classList.remove('active'));
    document.querySelectorAll('.container').forEach(c=>c.classList.remove('active'));
    
    // Find tab header and activate it
    const tabs = document.querySelectorAll('.tab');
    for(let t of tabs) {
        if(t.getAttribute('onclick').includes(tId)) { t.classList.add('active'); }
    }
    
    $(tId).classList.add('active');
    if(tId === 'tab-hist') fetchHistory();
}

// Connection
async function connect() {
    const url = $('login-url').value; const u = $('login-username').value; const p = $('login-password').value;
    if(!url || !u || !p) return;
    $('login-spin').style.display = 'inline-block'; $('btn-connect').disabled = true; $('login-error').style.display='none';
    
    try {
        const r = await fetch('/api/connect', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({url:url, username:u, password:p}) });
        const d = await r.json();
        if(d.success) {
            $('login-screen').style.display = 'none';
            $('app-header').style.display = 'flex';
            $('conn-status').innerText = url;
            await fetchRuleObjects();
            fetchDashboardData();
        } else {
            $('login-error').innerText = d.message; $('login-error').style.display = 'block';
        }
    } catch(e) { $('login-error').innerText = "Network Error"; $('login-error').style.display = 'block'; }
    $('login-spin').style.display = 'none'; $('btn-connect').disabled = false;
}

async function disconnect() {
    await fetch('/api/disconnect', {method:'POST'});
    location.reload();
}

async function fetchRuleObjects() {
    try {
        const r = await fetch('/api/rule-objects'); const d = await r.json();
        if(d.success) ruleObjectsList = d.rule_objects.sort((a,b) => a.name.localeCompare(b.name));
    } catch(e) { console.error(e); }
}

// Custom Pure Canvas Charts
function drawDonut(cId, data) {
    const cvs = $(cId); if(!cvs) return;
    const p = cvs.parentElement; cvs.width = p.clientWidth; cvs.height = p.clientHeight;
    const ctx = cvs.getContext('2d'); ctx.clearRect(0,0,cvs.width,cvs.height);
    if(data.length===0) return;
    
    const cx = cvs.width/2 - 40, cy = cvs.height/2, r = Math.min(cx,cy)-10;
    let total = data.reduce((s,i)=>s+i.val,0); let start = -0.5*Math.PI;
    
    data.forEach((item,i) => {
        let slice = (item.val/total)*2*Math.PI;
        ctx.beginPath(); ctx.moveTo(cx,cy); ctx.arc(cx,cy,r,start,start+slice); ctx.closePath();
        ctx.fillStyle = CHART_COLORS[i%CHART_COLORS.length]; ctx.fill();
        start += slice;
    });
    ctx.beginPath(); ctx.arc(cx,cy,r*0.65,0,2*Math.PI); ctx.fillStyle = '#161b22'; ctx.fill();
    
    // Legend
    let ly = 30;
    data.forEach((item,i) => {
        ctx.fillStyle = CHART_COLORS[i%CHART_COLORS.length]; ctx.fillRect(cx+r+20, ly-8, 10, 10);
        ctx.fillStyle = '#8b949e'; ctx.font = '10px sans-serif'; ctx.fillText(item.label.substring(0,10), cx+r+36, ly);
        ly+=18;
    });
}

function drawHBar(cId, data) {
    const cvs = $(cId); if(!cvs) return;
    const p = cvs.parentElement; cvs.width = p.clientWidth; cvs.height = p.clientHeight;
    const ctx = cvs.getContext('2d'); ctx.clearRect(0,0,cvs.width,cvs.height);
    if(data.length===0) return;
    
    const barH = Math.min(20, (cvs.height-20)/data.length - 10);
    const maxVal = Math.max(...data.map(d=>d.val));
    const padL = 120, padR = 20;
    let y = 10;
    
    data.forEach(item => {
        ctx.fillStyle = '#8b949e'; ctx.font = '11px sans-serif';
        ctx.fillText(item.label.length>18 ? item.label.substring(0,16)+'...' : item.label, 10, y+barH/2+4);
        
        let barW = (item.val/maxVal)*(cvs.width-padL-padR);
        ctx.fillStyle = '#6366f1'; ctx.beginPath(); ctx.roundRect(padL, y, Math.max(2,barW), barH, 4); ctx.fill();
        y += barH + 10;
    });
}

function drawLine(cId, data) {
    const cvs = $(cId); if(!cvs) return;
    const p = cvs.parentElement; cvs.width = p.clientWidth; cvs.height = p.clientHeight;
    const ctx = cvs.getContext('2d'); ctx.clearRect(0,0,cvs.width,cvs.height);
    if(data.length===0) return;
    
    const padL=30, padB=20, w=cvs.width-padL-10, h=cvs.height-padB-10;
    const maxVal = Math.max(...data.map(d=>d.val));
    const stepX = w/Math.max(1, data.length-1);
    
    ctx.strokeStyle='#30363d'; ctx.beginPath();
    for(let i=0; i<4; i++) { let yy = 10 + i*(h/3); ctx.moveTo(padL,yy); ctx.lineTo(padL+w,yy); }
    ctx.stroke();
    
    ctx.beginPath(); ctx.strokeStyle='#6366f1'; ctx.lineWidth=2;
    data.forEach((item,i) => {
        let px = padL + i*stepX, py = 10 + h - (item.val/maxVal)*h;
        if(i===0) ctx.moveTo(px,py); else ctx.lineTo(px,py);
    });
    ctx.stroke();
    
    ctx.fillStyle='rgba(99,102,241,0.1)';
    ctx.lineTo(padL+w, 10+h); ctx.lineTo(padL, 10+h); ctx.fill();
}

// Dashboard
async function fetchDashboardData() {
    try {
        await fetchRuleObjects();
        const r = await fetch('/api/fetch-alerts', {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({timeRange:'24h', maxResults:10000})});
        const d = await r.json();
        if(d.success) renderDash(d.alerts);
    } catch(e) { console.error('dash err'); }
}

function renderDash(alerts) {
    $('dash-total').innerText = alerts.reduce((s,a)=>s+(a.count||1), 0).toLocaleString();
    $('dash-unique').innerText = alerts.length.toLocaleString();
    
    let uc={}, hc={}, cmds={}, t={};
    alerts.forEach(a => {
        let c = a.count||1;
        if(a.execUser) uc[a.execUser] = (uc[a.execUser]||0)+c;
        if(a.ruleName) hc[a.ruleName] = (hc[a.ruleName]||0)+c;
        let ctype = a.cmdType||'UNKNOWN'; cmds[ctype] = (cmds[ctype]||0)+c;
        if(a.executionTime) {
            let dk = a.executionTime.substring(0,13); t[dk] = (t[dk]||0)+c;
        }
    });
    
    let tu = Object.entries(uc).sort((a,b)=>b[1]-a[1])[0];
    $('dash-top-user').innerText = tu ? tu[0] : 'N/A';
    
    // Draw charts
    let cmdData = Object.entries(cmds).sort((a,b)=>b[1]-a[1]).slice(0,5).map(x=>({label:x[0], val:x[1]}));
    drawDonut('chart-cmd', cmdData);
    
    let ruleData = Object.entries(hc).sort((a,b)=>b[1]-a[1]).slice(0,8).map(x=>({label:x[0], val:x[1]}));
    drawHBar('chart-rule', ruleData);
    
    let timeData = Object.entries(t).sort((a,b)=>a[0].localeCompare(b[0])).map(x=>({label:x[0], val:x[1]}));
    drawLine('chart-timeline', timeData);
    
    // Table
    const tb = $('dash-table-body'); tb.innerHTML='';
    let sorted = [...alerts].sort((a,b)=>b.count-a.count).slice(0,6);
    sorted.forEach(a=>{
        tb.innerHTML += `<tr>
            <td><span class="cmd-pill cmd-${(a.cmdType||'').toLowerCase()}">${a.cmdType||'UNK'}</span></td>
            <td>${a.execUser||'N/A'}</td>
            <td>${a.hostname||'N/A'}</td>
            <td style="font-weight:600;">${a.count}</td>
        </tr>`;
    });
}

// Fetch Alerts Tab
async function fetchAlerts() {
    $('fetch-spin').style.display='inline-block'; $('btn-fetch').disabled=true;
    try {
        const payload = { timeRange: $('fetch-timeRange').value, resolution: $('fetch-res').value, maxResults: parseInt($('fetch-max').value) };
        const r = await fetch('/api/fetch-alerts', {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(payload)});
        const d = await r.json();
        if(d.success) { currentAlerts=d.alerts; renderAlertsTable(); } else showToast(d.message, true);
    } catch(e) { showToast("Error",true); }
    $('fetch-spin').style.display='none'; $('btn-fetch').disabled=false;
}

function renderAlertsTable() {
    const tb = $('fetch-tbody'); tb.innerHTML='';
    if(currentAlerts.length===0) { tb.innerHTML='<tr><td colspan="9" style="text-align:center; padding:32px;">No matches</td></tr>'; return; }
    
    let tot=0;
    currentAlerts.forEach((a,i) => {
        tot+=a.count;
        tb.innerHTML += `<tr class="row-expandable" onclick="document.getElementById('exp-${i}').classList.toggle('open')">
            <td onclick="event.stopPropagation()"><input type="checkbox" class="a-chk" data-i="${i}" onchange="chkSel()"></td>
            <td>${a.execUser}</td><td>${a.osUser}</td><td>${a.application}</td><td>${a.hostname}</td><td>${a.ip}</td>
            <td><span class="cmd-pill cmd-${(a.cmdType||'').toLowerCase()}">${a.cmdType}</span></td>
            <td>${a.ruleName}</td>
            <td style="text-align:right; font-weight:600;">${a.count}</td>
        </tr>
        <tr id="exp-${i}" class="row-expanded"><td colspan="9" style="padding:16px;">
            <div class="sql-box">${a.database ? `DB: ${a.database}
` : ''}${a.sqlStatement||'No SQL'}</div>
        </td></tr>`;
    });
    $('fetch-summary').innerText = `Showing ${currentAlerts.length} unique from ${tot} raw.`;
    chkSel();
}
function toggleAll() { const ch = $('chk-all').checked; document.querySelectorAll('.a-chk').forEach(c=>c.checked=ch); chkSel(); }
function chkSel() {
    const sl = document.querySelectorAll('.a-chk:checked').length;
    const fl = $('btn-float-map');
    if(sl>0) { fl.style.display='block'; fl.innerText=`Proceed to Map (${sl}) →`; } else fl.style.display='none';
}

// Approve & Map
window.switchTabToMap = function() {
    selectedMapping = [...document.querySelectorAll('.a-chk:checked')].map(c=>currentAlerts[parseInt(c.dataset.i)]);
    $('nav-map-badge').innerText = selectedMapping.length; $('nav-map-badge').style.display='inline-flex';
    renderMapCards(); switchTab('tab-map'); $('btn-float-map').style.display='none';
}
// Override float btn
$('btn-float-map').onclick = switchTabToMap;

function renderMapCards() {
    const mc = $('map-container'); mc.innerHTML='';
    if(selectedMapping.length===0) { mc.innerHTML = `<div class="card" style="text-align:center; padding:48px; color:var(--text-muted);">No selections</div>`; return; }
    
    selectedMapping.forEach((a,idx) => {
        if(!a) return;
        
        const buildSel = (t) => {
            const lsKey = `ro_p_${t}`; const s = localStorage.getItem(lsKey)||'';
            const fList = ruleObjectsList.filter(ro => {
                if(!ro.type) return true;
                let rt = ro.type.toLowerCase();
                if(t==='User' || t==='OS User') return rt.includes('user');
                if(t==='Host') return rt.includes('host')||rt.includes('machine');
                if(t==='IP Address') return rt.includes('ip')||rt.includes('network');
                if(t==='Application') return rt.includes('app')||rt.includes('program');
                return true;
            });
            if(fList.length === 0) {
                // FALLBACK TO TEXT INPUT IF NO RULES OR API FAIL
                return `<input type="text" class="ro-sel fallback" data-type="${t}" value="${s}" placeholder="Type name..." oninput="updRow(this)">`;
            }
            let opts = `<option value="">-- Skip --</option>`;
            fList.forEach(ro => { opts += `<option value="${ro.name}" ${ro.name===s?'selected':''}>${ro.name}</option>`; });
            if(s && !fList.some(r=>r.name===s)) opts += `<option value="${s}" selected>${s} (Custom)</option>`;
            return `<select class="ro-sel" data-type="${t}" onchange="updRow(this)">${opts}</select>`;
        };
        
        const buildR = (lbl, val, typ) => {
            if(!val) return '';
            let s = localStorage.getItem(`ro_p_${typ}`);
            return `<tr class="map-tr ${s?'checked':''}">
                <td style="width:40px;"><input type="checkbox" class="m-chk" ${s?'checked':''} onchange="togRow(this)"></td>
                <td><div style="font-weight:600; font-size:12px;">${lbl}</div><div class="mono" style="color:var(--text-muted); font-size:11px;" data-v="${val}">${val}</div></td>
                <td><div class="ro-target-box">${buildSel(typ)}<div class="ro-preview-pane"></div></div></td>
                <td style="text-align:right;"><button class="secondary" style="padding:4px 8px; font-size:11px;" onclick="prevObj(this)">Preview Data</button></td>
            </tr>`;
        };
        
        mc.innerHTML += `<div class="map-card" id="mc-${idx}">
            <div class="map-header">
                <div class="mono text-muted" style="font-size:12px;">${a.execUser} | ${a.osUser} | ${a.application} | ${a.hostname} | ${a.ip}</div>
                <div><button class="danger" style="padding:4px 8px" onclick="skipCard(${idx})">Skip Card</button></div>
            </div>
            <div class="map-body">
                <div class="sql-box" style="margin-bottom:16px;">Rule: ${a.ruleName}

${a.sqlStatement}</div>
                <table>
                    <thead><tr><th>Include</th><th>Alert Value</th><th>Target Rule Object</th><th></th></tr></thead>
                    <tbody>${buildR('User',a.execUser,'User')}${buildR('OS User',a.osUser,'OS User')}${buildR('App',a.application,'Application')}
                    ${buildR('Host',a.hostname,'Host')}${buildR('IP',a.ip,'IP Address')}${buildR('CmdType',a.cmdType,'CmdType')}</tbody>
                </table>
                <div style="margin-top:16px; text-align:right;"><button onclick="prepExec()">Proceed To Execute Tab →</button></div>
            </div>
        </div>`;
    });
}
window.updRow = function(el) { const tr = el.closest('.map-tr'); const chk = tr.querySelector('.m-chk'); if(el.value){chk.checked=true; tr.classList.add('checked'); localStorage.setItem(`ro_p_${el.dataset.type}`, el.value);}else{chk.checked=false; tr.classList.remove('checked');} }
window.togRow = function(chk) { const tr = chk.closest('.map-tr'); if(chk.checked){tr.classList.add('checked'); const s=tr.querySelector('.ro-sel'); if(s.value) localStorage.setItem(`ro_p_${s.dataset.type}`, s.value);}else{tr.classList.remove('checked');} }
window.skipCard = function(i) { $(`mc-${i}`).remove(); selectedMapping[i]=null; $('nav-map-badge').innerText=selectedMapping.filter(x=>x).length; }
window.prevObj = async function(btn) {
    const tr = btn.closest('tr'); const sel = tr.querySelector('.ro-sel'); const pane = tr.querySelector('.ro-preview-pane');
    if(!sel.value) return;
    pane.style.display='block'; pane.innerText='Loading...';
    try { const r = await fetch(`/api/rule-object?name=${sel.value}`); const d=await r.json(); pane.innerText = d.success ? d.values_raw : 'Err or empty'; } catch(e){ pane.innerText='Err API'; }
}

// Execute Set
window.prepExec = function() {
    execQueue = [];
    selectedMapping.forEach((a,i) => {
        if(!a) return;
        const c = $(`mc-${i}`); if(!c) return;
        c.querySelectorAll('.m-chk:checked').forEach(chk => {
            const tr = chk.closest('.map-tr'); const vEl = tr.querySelector('.mono[data-v]'); const sel = tr.querySelector('.ro-sel');
            if(sel.value && vEl) execQueue.push({ object_name: sel.value, value: vEl.getAttribute('data-v'), type: sel.dataset.type, alert_ids: a.alertIds });
        });
    });
    $('nav-exec-badge').innerText = execQueue.length; $('nav-exec-badge').style.display='inline-flex';
    
    const tb = $('exec-tbody'); tb.innerHTML='';
    if(execQueue.length===0){ tb.innerHTML='<tr><td colspan="4">No actions.</td></tr>'; $('btn-exec').disabled=true; }
    else {
        execQueue.forEach(q => { tb.innerHTML+=`<tr><td class="mono" style="color:var(--accent)">${q.object_name}</td><td class="mono">${q.value}</td><td>${q.type}</td><td style="color:var(--success)">${q.alert_ids.length} alerts</td></tr>`; });
        $('exec-summary').innerText = `${execQueue.length} discrete payloads queued.`; $('btn-exec').disabled=false;
    }
    switchTab('tab-exec');
}

window.startExecution = async function() {
    $('btn-exec').disabled=true; $('exec-log').innerHTML='';
    const log = (m,t) => { const d=document.createElement('div'); d.innerText=`[${new Date().toLocaleTimeString('en-US',{hour12:false})}] ${m}`; if(t) d.className=`term-${t}`; $('exec-log').appendChild(d); $('exec-log').scrollTop=$('exec-log').scrollHeight; };
    
    log('Sequence Started...', 'info');
    let s=0, f=0;
    for(let i=0; i<execQueue.length; i++) {
        let q = execQueue[i]; log(`Pinging /api/execute for ${q.object_name} (+${q.value})...`, 'info');
        try {
            const r = await fetch('/api/execute', {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(q)});
            const d = await r.json();
            if(d.success){ log(`> SUCCESS. Resolved ${q.alert_ids.length} raw alerts.`, 'success'); s++; } else { log(`> FAILED. ${d.error_message}`, 'error'); f++; }
        } catch(e) { log('> FATAL. Connection drop.', 'error'); f++; }
    }
    log(`COMPLETED: ${s} OK | ${f} ERRORS`, f>0?'error':'success');
    $('nav-exec-badge').style.display='none'; $('nav-map-badge').style.display='none'; selectedMapping=[]; execQueue=[]; currentAlerts=[];
}

// History & Rollback
async function fetchHistory() {
    const tb = $('hist-tbody'); tb.innerHTML='<tr><td>Loading...</td></tr>';
    try {
        const r = await fetch('/api/history'); const d = await r.json(); tb.innerHTML='';
        if(d.history.length===0) { tb.innerHTML='<tr><td colspan="6">No records.</td></tr>'; return; }
        
        d.history.forEach(h => {
            let ac = ''; let sc = 'class="text-muted"';
            if(h.status==='SUCCESS') { sc='style="color:var(--success); font-weight:600;"'; ac = `<button class="secondary" style="padding:4px 8px; font-size:11px;" onclick="openRollback(${h.id}, '${h.object_name}')">Rollback</button>`; }
            if(h.status==='FAILED') sc='style="color:var(--danger-border); font-weight:600;"';
            
            tb.innerHTML += `<tr class="row-expandable" onclick="document.getElementById('hx-${h.id}').classList.toggle('open')">
                <td style="font-size:12px; white-space:nowrap;">${h.timestamp}</td>
                <td class="mono" style="color:var(--accent)">${h.object_name}</td>
                <td class="mono">${h.value_added}</td><td>${h.value_type}</td>
                <td ${sc}>${h.status}</td><td style="text-align:right;">${ac}</td>
            </tr>
            <tr id="hx-${h.id}" class="row-expanded"><td colspan="6" style="padding:16px;"><div class="sql-box" style="color:var(--warning)">Previous State:
${h.values_before||'Empty Drop'}</div></td></tr>`;
        });
    } catch(e) { tb.innerHTML=`<tr><td>Err</td></tr>`; }
}

let rb_id = null;
window.openRollback = function(id, name) { rb_id=id; $('rb-modal').classList.add('active'); };
$('btn-confirm-rb').onclick = async function() {
    if(!rb_id) return;
    $('btn-confirm-rb').disabled=true;
    try {
        const r = await fetch('/api/rollback', {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({history_id:rb_id})});
        const d = await r.json();
        if(d.success) showToast("Rollback Success!"); else showToast("Rollback Failed: "+d.message, true);
    } catch(e){ showToast("Err Networking",true); }
    $('rb-modal').classList.remove('active'); $('btn-confirm-rb').disabled=false;
    fetchHistory();
}

// Init
window.addEventListener('resize', () => { if($('tab-dash').classList.contains('active')) fetchDashboardData(); });
</script>
</body>
</html>
