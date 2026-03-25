
<!-- DASHBOARD TAB -->
<div id="tab-dash" class="container active">
    <!-- Row 1 -->
    <div class="grid-3">
        <div class="card">
            <div class="stat-label">Total Volume</div>
            <div class="stat-value"><span id="dash-total">0</span> <span class="badge amber" style="margin-left:auto">+12%</span></div>
            <div class="stat-sub">Raw alerts generated</div>
        </div>
        <div class="card">
            <div class="stat-label">Unique Patterns</div>
            <div class="stat-value"><span id="dash-unique">0</span> <span class="badge green" style="margin-left:auto">-4%</span></div>
            <div class="stat-sub">Distinct combos needing review</div>
        </div>
        <div class="card">
            <div class="stat-label">Top Offender</div>
            <div class="stat-value"><span id="dash-top-user">N/A</span></div>
            <div class="stat-sub">Most active executing user</div>
        </div>
    </div>
    
    <!-- Row 2 -->
    <div class="grid-2-asym">
        <div class="card">
            <div class="card-title">Alert Volume Over Time (Last 24h)</div>
            <div style="height: 250px; position:relative;">
                <canvas id="chart-timeline"></canvas>
            </div>
        </div>
        <div class="card">
            <div class="card-title">Command Type Breakdown</div>
            <div style="height: 250px; position:relative; display:flex; justify-content:center;">
                <canvas id="chart-cmd"></canvas>
            </div>
        </div>
    </div>
    
    <!-- Row 3 -->
    <div class="grid-2">
        <div class="card">
            <div class="card-title">Volume by Rule Name (Top 8)</div>
            <div style="height: 300px; position:relative;">
                <canvas id="chart-rule"></canvas>
            </div>
        </div>
        <div class="card" style="display:flex; flex-direction:column;">
            <div class="card-title">Top Batched Alert Patterns</div>
            <div class="table-wrap" style="flex:1;">
                <table>
                    <thead>
                        <tr><th>SQL Op</th><th>Exec User</th><th>Hostname</th><th>Count</th></tr>
                    </thead>
                    <tbody id="dash-table-body">
                        <tr><td colspan="4" style="text-align:center; color:var(--text-muted); padding:32px;">No data</td></tr>
                    </tbody>
                </table>
            </div>
        </div>
    </div>
</div>

<!-- FETCH ALERTS TAB -->
<div id="tab-fetch" class="container">
    <div class="card" style="margin-bottom:0;">
        <div class="card-title">Query Criteria</div>
        <div class="grid-3" style="align-items:end;">
            <div>
                <label style="font-size:12px; color:var(--text-muted); display:block; margin-bottom:6px;">Time Range</label>
                <select id="fetch-timeRange" style="width:100%;">
                    <option value="1h">Last 1 Hour</option>
                    <option value="6h">Last 6 Hours</option>
                    <option value="24h" selected>Last 24 Hours</option>
                    <option value="7d">Last 7 Days</option>
                </select>
            </div>
            <div>
                <label style="font-size:12px; color:var(--text-muted); display:block; margin-bottom:6px;">Resolution State</label>
                <select id="fetch-res" style="width:100%;">
                    <option value="unresolved" selected>Unresolved</option>
                    <option value="all">All</option>
                    <option value="resolved">Resolved</option>
                </select>
            </div>
            <div>
                <label style="font-size:12px; color:var(--text-muted); display:block; margin-bottom:6px;">Max Results</label>
                <input type="number" id="fetch-max" value="5000" style="width:100%;">
            </div>
            <div style="grid-column: span 3; text-align:right;">
                <button onclick="fetchAlerts()" id="btn-fetch" style="min-width:140px;">
                    <span class="spinner" id="fetch-spin"></span> Fetch Alerts
                </button>
            </div>
        </div>
    </div>
    
    <div style="display:flex; justify-content:space-between; align-items:center; font-size:13px; color:var(--text-muted);">
        <span id="fetch-summary"></span>
        <label style="cursor:pointer; display:flex; align-items:center; gap:8px;">
            <input type="checkbox" id="chk-all" onchange="toggleAll()"> Select All
        </label>
    </div>
    
    <div class="card" style="padding:0; overflow:hidden;">
        <div class="table-wrap" style="max-height:600px; overflow-y:auto;">
            <table style="border-collapse:separate; border-spacing:0;">
                <thead style="position:sticky; top:0; background:var(--surface); z-index:10; box-shadow:0 1px 0 var(--border);">
                    <tr>
                        <th style="width:40px;"></th>
                        <th>User</th>
                        <th>OS User</th>
                        <th>App</th>
                        <th>Host</th>
                        <th>IP</th>
                        <th>Op</th>
                        <th>Rule Name</th>
                        <th style="text-align:right;">Count</th>
                    </tr>
                </thead>
                <tbody id="fetch-tbody">
                    <tr><td colspan="9" style="text-align:center; padding:48px; color:var(--text-muted);">
                        <svg style="width:48px; fill:var(--border-hover); margin-bottom:16px; display:block; margin-left:auto; margin-right:auto;" viewBox="0 0 24 24"><path d="M15.5 14h-.79l-.28-.27A6.471 6.471 0 0 0 16 9.5 6.5 6.5 0 1 0 9.5 16c1.61 0 3.09-.59 4.23-1.57l.27.28v.79l5 4.99L20.49 19l-4.99-5zm-6 0C7.01 14 5 11.99 5 9.5S7.01 5 9.5 5 14 7.01 14 9.5 11.99 14 9.5 14z"/></svg>
                        No alerts fetched yet.
                    </td></tr>
                </tbody>
            </table>
        </div>
    </div>
</div>

<!-- APPROVE & MAP TAB -->
<div id="tab-map" class="container">
    <div style="margin-bottom:8px;">
        <h2 style="margin:0; font-size:20px; font-weight:600;">Approve & Map Values</h2>
        <p style="color:var(--text-muted); font-size:14px; margin-top:4px;">Assign extracted values to Trellix Rule Objects automatically.</p>
    </div>
    <div id="map-container">
        <div class="card" style="text-align:center; padding:48px; color:var(--text-muted);">Select alerts from the Fetch tab to map them.</div>
    </div>
</div>

<!-- EXECUTE TAB -->
<div id="tab-exec" class="container">
    <div class="grid-2-asym">
        <div class="card" style="display:flex; flex-direction:column;">
            <div class="card-title">Pre-Execution Plan</div>
            <div class="table-wrap" style="flex:1;">
                <table>
                    <thead><tr><th>Rule Object</th><th>Value</th><th>Type</th><th>Alerts Resolved</th></tr></thead>
                    <tbody id="exec-tbody">
                        <tr><td colspan="4" style="text-align:center; padding:32px; color:var(--text-muted);">No execution planned.</td></tr>
                    </tbody>
                </table>
            </div>
            <div style="margin-top:24px; display:flex; justify-content:space-between; align-items:center;">
                <span id="exec-summary" style="font-size:14px; color:var(--text-muted);">0 updates pending.</span>
                <button id="btn-exec" onclick="startExecution()" disabled>Execute Sequence →</button>
            </div>
        </div>
        <div class="card" style="display:flex; flex-direction:column;">
            <div class="card-title">Live Terminal</div>
            <div class="terminal" id="exec-log">
                <div style="color:var(--text-muted);">Awaiting execution command...</div>
            </div>
        </div>
    </div>
</div>

<!-- HISTORY TAB -->
<div id="tab-hist" class="container">
    <div class="card" style="padding:0; overflow:hidden;">
        <div class="table-wrap" style="max-height:800px; overflow-y:auto;">
            <table style="border-collapse:separate; border-spacing:0;">
                <thead style="position:sticky; top:0; background:var(--surface); z-index:10; box-shadow:0 1px 0 var(--border);">
                    <tr>
                        <th>Timestamp</th>
                        <th>Rule Object</th>
                        <th>Value Added</th>
                        <th>Type</th>
                        <th>Status</th>
                        <th style="text-align:right;">Action</th>
                    </tr>
                </thead>
                <tbody id="hist-tbody">
                    <tr><td colspan="6" style="text-align:center; padding:48px; color:var(--text-muted);">Loading history...</td></tr>
                </tbody>
            </table>
        </div>
    </div>
</div>

<button class="floating-cta" id="btn-float-map" onclick="switchTab('tab-map')">Proceed to Check & Map →</button>

<div class="modal-overlay" id="rb-modal">
    <div class="card" style="width:400px; text-align:center; position:relative;">
        <svg style="width:48px; fill:var(--warning); margin-bottom:16px;" viewBox="0 0 24 24"><path d="M1 21h22L12 2 1 21zm12-3h-2v-2h2v2zm0-4h-2v-4h2v4z"/></svg>
        <h3 style="margin:0 0 8px 0; font-size:18px;">Confirm Rollback</h3>
        <p style="color:var(--text-muted); font-size:13px; margin:0 0 24px 0;">This will revert the addition to the Rule Object in Trellix. It will <b>not</b> un-resolve any alerts.</p>
        <div style="display:flex; gap:12px; justify-content:center;">
            <button class="secondary" onclick="document.getElementById('rb-modal').classList.remove('active')">Cancel</button>
            <button class="danger" id="btn-confirm-rb">Proceed with Rollback</button>
        </div>
    </div>
</div>

<div id="toast-container"></div>

<script>
