// ----------------------------------------------------
// PIIMasker Developer Console — Client Logic
// ----------------------------------------------------

document.addEventListener('DOMContentLoaded', () => {
    // App State
    let supportedEntities = [];
    let entityGroups = {};
    let batchQueue = [];
    let activeTab = 'tab-sandbox';
    let activeSandboxView = 'redacted'; // 'redacted' or 'highlights'

    // Preset Data
    const PRESETS = {
        ticket: `Subject: Urgent: Request to update account details
From: rahul.sharma@nbfc-loans.in
Date: 2026-06-10 09:15:00

Dear Support Team,

My name is Rahul Sharma. I recently noticed that my contact details on my active loans are outdated. 
Could you please update my phone number to +91 98765 43210 and link my official email address: rahul.sharma@nbfc-loans.in?

For verification, my Permanent Account Number (PAN) is ABCDE1234F. 
Please let me know once this is updated.

Regards,
Rahul Sharma
Loans Department`,
        
        logs: `2026-06-10T09:20:11.453Z [INFO] Connection established from IP 192.168.1.105
2026-06-10T09:20:12.110Z [WARN] Request from user unauthorized. Bearer token invalid.
Token: eyJhbGciOiJIUzI1NiJ9.eyJ1c2VyIjoiYWRtaW4iLCJyb2xlIjoic3VwZXJfdXNlciJ9.SflKxwRJSMeKKF2QT4fwpMeJf36POk6yJV_adQssw5c
2026-06-10T09:20:13.002Z [ERROR] Failed to load configuration template. File not found at internal server path: /etc/nginx/nginx.conf.
2026-06-10T09:20:13.003Z [ERROR] System stack trace logged to: /var/log/nginx/error.log`,
        
        db: `# Production Database Configuration
DB_URL=postgresql://app_user:db-secr3t-p@ssword-99@prod-db.internal.net:5432/loans_db
BACKUP_DB_URL=mysql://admin:my-sql-root-password@10.0.4.15:3306/backup_db

# AWS Storage Settings
AWS_ACCESS_KEY_ID=AKIAIOSFODNN7EXAMPLE
AWS_SECRET_ACCESS_KEY=wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY
S3_BUCKET_NAME=nbfc-customer-documents-prod`
    };

    // DOM Elements
    const elements = {
        // Status
        statusDot: document.querySelector('#system-status .status-dot'),
        statusText: document.querySelector('#system-status .status-text'),
        
        // Sidebar
        entitiesContainer: document.getElementById('entities-container'),
        btnSelectAll: document.getElementById('btn-select-all'),
        btnClearAll: document.getElementById('btn-clear-all'),
        
        // Navigation
        tabLinks: document.querySelectorAll('.tab-link'),
        tabContents: document.querySelectorAll('.tab-content'),
        
        // Sandbox Inputs
        btnPresets: document.getElementById('btn-presets'),
        presetsList: document.getElementById('presets-list'),
        sandboxInput: document.getElementById('sandbox-input'),
        btnAnalyze: document.getElementById('btn-analyze'),
        btnRedact: document.getElementById('btn-redact'),
        
        // Sandbox Outputs
        viewToggles: document.querySelectorAll('.view-toggle'),
        outputRedacted: document.getElementById('sandbox-output-text'),
        outputHighlights: document.getElementById('sandbox-output-highlights'),
        
        // Sandbox Stats
        statCount: document.getElementById('stat-count'),
        statLatency: document.getElementById('stat-latency'),
        statBreakdown: document.getElementById('stat-breakdown-tags'),
        
        // Batch
        batchDropZone: document.getElementById('batch-drop-zone'),
        batchFileInput: document.getElementById('batch-file-input'),
        batchWorkspace: document.getElementById('batch-workspace'),
        btnProcessBatch: document.getElementById('btn-process-batch'),
        batchQueueList: document.getElementById('batch-queue-list'),
        batchItemTitle: document.getElementById('batch-item-title'),
        batchOriginalView: document.getElementById('batch-original-view'),
        batchRedactedView: document.getElementById('batch-redacted-view'),
        batchQueueCount: document.getElementById('batch-queue-count'),
        
        // Auditor
        auditOriginal: document.getElementById('audit-original'),
        auditRedacted: document.getElementById('audit-redacted'),
        btnAudit: document.getElementById('btn-audit'),
        auditReportArea: document.getElementById('audit-report-area')
    };

    // Initialize App
    function init() {
        fetchEntities();
        startHealthCheck();
        setupEventListeners();
    }

    // ----------------------------------------------------
    // API Connections
    // ----------------------------------------------------
    
    // Fetch supported entities
    async function fetchEntities() {
        try {
            const response = await fetch('/entities');
            if (!response.ok) throw new Error("Failed to fetch entities");
            const data = await response.json();
            
            entityGroups = data.groups;
            supportedEntities = [];
            
            elements.entitiesContainer.innerHTML = '';
            
            const groupMetadata = {
                standard_pii: { label: 'Standard PII', class: 'std' },
                security: { label: 'Security & IT', class: 'sec' },
                financial_india: { label: 'Financial (India)', class: 'fin' }
            };
            
            for (const [groupName, groupList] of Object.entries(entityGroups)) {
                const meta = groupMetadata[groupName] || { label: groupName, class: 'std' };
                
                const widget = document.createElement('div');
                widget.className = 'entity-group-widget';
                
                widget.innerHTML = `
                    <div class="entity-group-header ${meta.class}">
                        <i class="fa-solid fa-folder-open"></i> ${meta.label}
                    </div>
                    <div class="entity-checkboxes"></div>
                `;
                
                const checkboxContainer = widget.querySelector('.entity-checkboxes');
                
                groupList.forEach(ent => {
                    supportedEntities.push(ent.entity_type);
                    
                    const label = document.createElement('label');
                    label.className = 'checkbox-label';
                    label.innerHTML = `
                        <input type="checkbox" value="${ent.entity_type}" checked>
                        <span title="${ent.description} (${ent.method})">${ent.entity_type}</span>
                    `;
                    checkboxContainer.appendChild(label);
                });
                
                elements.entitiesContainer.appendChild(widget);
            }
        } catch (error) {
            console.error("Error loading entities:", error);
            elements.entitiesContainer.innerHTML = `<span class="no-detections-msg">Error loading entities. Backend offline?</span>`;
        }
    }

    // Health Checks
    async function startHealthCheck() {
        const check = async () => {
            try {
                const response = await fetch('/health');
                const data = await response.json();
                if (data.status === 'ok') {
                    elements.statusDot.className = 'status-dot ok';
                    elements.statusText.textContent = `Online (${data.spacy_model} · ${data.total_recognizers} Recognizers)`;
                } else {
                    elements.statusDot.className = 'status-dot degraded';
                    elements.statusText.textContent = 'Degraded: ' + (data.error || 'Check offline');
                }
            } catch (error) {
                elements.statusDot.className = 'status-dot degraded';
                elements.statusText.textContent = 'Offline';
            }
        };
        check();
        setInterval(check, 8000);
    }

    // Get selected entities in sidebar
    function getSelectedEntities() {
        const checked = elements.entitiesContainer.querySelectorAll('input[type="checkbox"]:checked');
        return Array.from(checked).map(cb => cb.value);
    }

    // ----------------------------------------------------
    // Event Listeners
    // ----------------------------------------------------
    function setupEventListeners() {
        // Sidebar checkboxes helpers
        elements.btnSelectAll.addEventListener('click', () => {
            elements.entitiesContainer.querySelectorAll('input[type="checkbox"]').forEach(cb => cb.checked = true);
        });
        elements.btnClearAll.addEventListener('click', () => {
            elements.entitiesContainer.querySelectorAll('input[type="checkbox"]').forEach(cb => cb.checked = false);
        });

        // Tab Switching
        elements.tabLinks.forEach(link => {
            link.addEventListener('click', () => {
                elements.tabLinks.forEach(l => l.classList.remove('active'));
                elements.tabContents.forEach(c => c.classList.remove('active'));
                
                link.classList.add('active');
                activeTab = link.dataset.tab;
                document.getElementById(activeTab).classList.add('active');
            });
        });

        // Presets Loading
        elements.presetsList.querySelectorAll('a').forEach(item => {
            item.addEventListener('click', (e) => {
                e.preventDefault();
                const presetKey = item.dataset.preset;
                if (PRESETS[presetKey]) {
                    elements.sandboxInput.value = PRESETS[presetKey];
                }
            });
        });

        // Sandbox Actions
        elements.btnRedact.addEventListener('click', redactSandbox);
        elements.btnAnalyze.addEventListener('click', analyzeSandbox);

        // View Toggles
        elements.viewToggles.forEach(toggle => {
            toggle.addEventListener('click', () => {
                elements.viewToggles.forEach(t => t.classList.remove('active'));
                toggle.classList.add('active');
                activeSandboxView = toggle.dataset.view;
                
                if (activeSandboxView === 'redacted') {
                    elements.outputRedacted.classList.remove('hidden');
                    elements.outputHighlights.classList.add('hidden');
                } else {
                    elements.outputRedacted.classList.add('hidden');
                    elements.outputHighlights.classList.remove('hidden');
                }
            });
        });

        // Batch File drag-and-drop
        elements.batchDropZone.addEventListener('click', () => elements.batchFileInput.click());
        elements.batchFileInput.addEventListener('change', handleBatchFilesSelected);
        elements.batchDropZone.addEventListener('dragover', (e) => {
            e.preventDefault();
            elements.batchDropZone.classList.add('hover');
        });
        elements.batchDropZone.addEventListener('dragleave', () => elements.batchDropZone.classList.remove('hover'));
        elements.batchDropZone.addEventListener('drop', (e) => {
            e.preventDefault();
            elements.batchDropZone.classList.remove('hover');
            if (e.dataTransfer.files.length > 0) {
                loadBatchFiles(e.dataTransfer.files);
            }
        });

        elements.btnProcessBatch.addEventListener('click', processBatchQueue);

        // Auditor action
        elements.btnAudit.addEventListener('click', runAuditorCheck);
    }

    // ----------------------------------------------------
    // Sandbox Logic
    // ----------------------------------------------------
    async function redactSandbox() {
        const text = elements.sandboxInput.value.trim();
        if (!text) return;
        
        elements.outputRedacted.innerHTML = '<div class="empty-state"><i class="fa-solid fa-circle-notch fa-spin"></i><p>Redacting PII data...</p></div>';
        elements.outputHighlights.innerHTML = '';
        
        try {
            const entities = getSelectedEntities();
            const response = await fetch('/redact', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    text: text,
                    entities: entities.length > 0 ? entities : null
                })
            });
            
            const data = await response.json();
            if (!response.ok) {
                throw new Error(data.detail?.detail || "Redaction failed");
            }
            
            // Render redacted text
            elements.outputRedacted.textContent = data.redacted_text;
            
            // Build Highlights view in the background
            renderHighlightsMap(text, data.detections);
            
            // Update Stats
            updateStatsUI(data.stats);
            
        } catch (error) {
            elements.outputRedacted.innerHTML = `<div class="empty-state text-danger"><i class="fa-solid fa-triangle-exclamation"></i><p>${error.message}</p></div>`;
        }
    }

    async function analyzeSandbox() {
        const text = elements.sandboxInput.value.trim();
        if (!text) return;
        
        elements.outputRedacted.innerHTML = '<div class="empty-state"><i class="fa-solid fa-circle-notch fa-spin"></i><p>Scanning text segments...</p></div>';
        elements.outputHighlights.innerHTML = '';
        
        try {
            const entities = getSelectedEntities();
            const response = await fetch('/analyze', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    text: text,
                    entities: entities.length > 0 ? entities : null
                })
            });
            
            const data = await response.json();
            if (!response.ok) {
                throw new Error(data.detail?.detail || "Analysis failed");
            }
            
            // Set view to highlights tab automatically
            elements.viewToggles.forEach(t => {
                if (t.dataset.view === 'highlights') t.classList.add('active');
                else t.classList.remove('active');
            });
            activeSandboxView = 'highlights';
            elements.outputRedacted.classList.add('hidden');
            elements.outputHighlights.classList.remove('hidden');
            
            // Populate output views
            elements.outputRedacted.textContent = text;
            renderHighlightsMap(text, data.detections);
            
            // Update Stats
            updateStatsUI(data.stats);
            
        } catch (error) {
            elements.outputHighlights.innerHTML = `<div class="empty-state text-danger"><i class="fa-solid fa-triangle-exclamation"></i><p>${error.message}</p></div>`;
        }
    }

    // Helper to render inline highlighted mark tags
    function renderHighlightsMap(text, detections) {
        if (detections.length === 0) {
            elements.outputHighlights.textContent = text;
            return;
        }
        
        // Sort detections right-to-left to safely splice placeholders
        const sorted = [...detections].sort((a, b) => b.start - a.start);
        
        // Map entity types to visual classes
        const classMap = {
            // Standard
            PERSON: 'std', EMAIL_ADDRESS: 'std', PHONE_NUMBER: 'std', CREDIT_CARD: 'std',
            IP_ADDRESS: 'std', US_SSN: 'std', LOCATION: 'std', DATE_TIME: 'std', URL: 'std', IBAN_CODE: 'std',
            // Security
            JWT_TOKEN: 'sec', AWS_ACCESS_KEY: 'sec', AWS_SECRET_KEY: 'sec',
            DB_CONNECTION_STRING: 'sec', INTERNAL_SERVER_PATH: 'sec',
            // India
            PAN_CARD: 'fin', AADHAAR_NUMBER: 'fin', BANK_ACCOUNT_NUMBER: 'fin'
        };

        let resultHTML = text;
        
        sorted.forEach(d => {
            const piiWord = text.substring(d.start, d.end);
            const grpClass = classMap[d.entity_type] || 'std';
            const scorePercent = Math.round(d.score * 100);
            
            const highlightTag = `<mark class="pii-highlight ${grpClass}" data-entity="${d.entity_type} (${scorePercent}%)">${piiWord}</mark>`;
            
            resultHTML = resultHTML.substring(0, d.start) + highlightTag + resultHTML.substring(d.end);
        });
        
        elements.outputHighlights.innerHTML = resultHTML;
    }

    function updateStatsUI(stats) {
        elements.statCount.textContent = stats.total_detections;
        elements.statLatency.textContent = `${stats.processing_ms}ms`;
        
        elements.statBreakdown.innerHTML = '';
        const counts = stats.entity_counts;
        
        if (Object.keys(counts).length === 0) {
            elements.statBreakdown.innerHTML = '<span class="no-detections-msg">No entities detected.</span>';
            return;
        }
        
        for (const [ent, val] of Object.entries(counts)) {
            const tag = document.createElement('span');
            tag.className = 'breakdown-tag';
            tag.textContent = `${ent}: ${val}`;
            elements.statBreakdown.appendChild(tag);
        }
    }

    // ----------------------------------------------------
    // Batch Processing Logic
    // ----------------------------------------------------
    function handleBatchFilesSelected(e) {
        if (e.target.files.length > 0) {
            loadBatchFiles(e.target.files);
        }
    }

    function loadBatchFiles(filesList) {
        const allowedFiles = Array.from(filesList).slice(0, 50);
        batchQueue = [];
        elements.batchQueueList.innerHTML = '';
        
        let filesLoaded = 0;
        
        allowedFiles.forEach((file, index) => {
            const reader = new FileReader();
            reader.onload = (event) => {
                batchQueue.push({
                    name: file.name,
                    size: file.size,
                    text: event.target.result,
                    status: 'queued', // 'queued', 'processing', 'completed'
                    redacted: '',
                    detections: []
                });
                
                // Add list widget
                const item = document.createElement('li');
                item.className = 'queue-item';
                item.dataset.index = index;
                item.innerHTML = `
                    <div class="queue-item-meta">
                        <span class="queue-filename">${file.name}</span>
                        <span class="queue-filesize">${formatBytes(file.size)}</span>
                    </div>
                    <span class="queue-status" id="status-badge-${index}">Queued</span>
                `;
                
                item.addEventListener('click', () => selectBatchQueueItem(index));
                elements.batchQueueList.appendChild(item);
                
                filesLoaded++;
                if (filesLoaded === allowedFiles.length) {
                    elements.batchDropZone.classList.add('hidden');
                    elements.batchWorkspace.classList.remove('hidden');
                    elements.batchQueueCount.textContent = batchQueue.length;
                    
                    // Select first item by default
                    selectBatchQueueItem(0);
                }
            };
            reader.readAsText(file);
        });
    }

    function selectBatchQueueItem(index) {
        const items = elements.batchQueueList.querySelectorAll('.queue-item');
        items.forEach(it => it.classList.remove('active'));
        
        const activeItem = elements.batchQueueList.querySelector(`[data-index="${index}"]`);
        if (activeItem) activeItem.classList.add('active');
        
        const queueObj = batchQueue[index];
        if (!queueObj) return;
        
        elements.batchItemTitle.textContent = queueObj.name;
        elements.batchOriginalView.textContent = queueObj.text;
        
        if (queueObj.status === 'completed') {
            elements.batchRedactedView.textContent = queueObj.redacted;
        } else {
            elements.batchRedactedView.innerHTML = `<div class="empty-state"><i class="fa-solid fa-clock"></i><p>This item is queued. Click 'Process Batch' above to run redaction.</p></div>`;
        }
    }

    async function processBatchQueue() {
        if (batchQueue.length === 0) return;
        
        elements.btnProcessBatch.disabled = true;
        elements.btnProcessBatch.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i> Processing...';
        
        // Show status processing
        batchQueue.forEach((_, idx) => {
            const badge = document.getElementById(`status-badge-${idx}`);
            if (badge) {
                badge.className = 'queue-status processing';
                badge.textContent = 'Processing';
            }
        });
        
        try {
            const entities = getSelectedEntities();
            const itemsPayload = batchQueue.map(q => ({
                text: q.text,
                entities: entities.length > 0 ? entities : null
            }));
            
            const response = await fetch('/redact/batch', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ items: itemsPayload })
            });
            
            const data = await response.json();
            if (!response.ok) {
                throw new Error(data.detail?.detail || "Batch redaction failed");
            }
            
            data.results.forEach(res => {
                const idx = res.index;
                if (batchQueue[idx]) {
                    batchQueue[idx].status = 'completed';
                    batchQueue[idx].redacted = res.redacted_text;
                    batchQueue[idx].detections = res.detections;
                    
                    const badge = document.getElementById(`status-badge-${idx}`);
                    if (badge) {
                        badge.className = 'queue-status processed';
                        badge.textContent = 'Completed';
                    }
                }
            });
            
            // Refresh currently viewed item
            const activeItem = elements.batchQueueList.querySelector('.queue-item.active');
            if (activeItem) {
                selectBatchQueueItem(parseInt(activeItem.dataset.index));
            }
            
        } catch (error) {
            alert("Batch processing error: " + error.message);
            batchQueue.forEach((_, idx) => {
                const badge = document.getElementById(`status-badge-${idx}`);
                if (badge) {
                    badge.className = 'queue-status';
                    badge.textContent = 'Failed';
                }
            });
        } finally {
            elements.btnProcessBatch.disabled = false;
            elements.btnProcessBatch.innerHTML = '<i class="fa-solid fa-play"></i> Process Batch';
        }
    }

    // ----------------------------------------------------
    // Auditor Compliance Logic
    // ----------------------------------------------------
    async function runAuditorCheck() {
        const original = elements.auditOriginal.value.trim();
        const redacted = elements.auditRedacted.value.trim();
        
        if (!original || !redacted) return;
        
        elements.auditReportArea.innerHTML = '<div class="empty-state"><i class="fa-solid fa-circle-notch fa-spin"></i><p>Running compliance scanner...</p></div>';
        
        try {
            const response = await fetch('/verify', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    original_text: original,
                    redacted_text: redacted
                })
            });
            
            const data = await response.json();
            if (!response.ok) {
                throw new Error(data.detail?.detail || "Verification failed");
            }
            
            // Render Verification Report
            renderAuditReport(data, original);
            
        } catch (error) {
            elements.auditReportArea.innerHTML = `<div class="empty-state text-danger"><i class="fa-solid fa-triangle-exclamation"></i><p>${error.message}</p></div>`;
        }
    }

    function renderAuditReport(report, original) {
        let bannerHTML = '';
        if (report.is_clean) {
            bannerHTML = `
                <div class="audit-banner clean">
                    <i class="fa-solid fa-circle-check audit-banner-icon"></i>
                    <div class="audit-banner-meta">
                        <h3>100% Compliant — No PII Leaks</h3>
                        <p>The redacted text successfully masked all identified sensitive data segments.</p>
                    </div>
                </div>
            `;
        } else {
            bannerHTML = `
                <div class="audit-banner leaked">
                    <i class="fa-solid fa-shield-virus audit-banner-icon"></i>
                    <div class="audit-banner-meta">
                        <h3>Compliance Alert: ${report.missed_count} PII Leak(s) Detected</h3>
                        <p>Found sensitive data in the redacted text that should have been masked.</p>
                    </div>
                </div>
            `;
        }
        
        let missedListHTML = '';
        if (!report.is_clean && report.missed_detections.length > 0) {
            let tableRows = '';
            
            // Build Highlights view mapping missed items in RED
            let highlightedOriginal = original;
            // Sort right-to-left
            const sortedMissed = [...report.missed_detections].sort((a,b) => b.start - a.start);
            
            sortedMissed.forEach(d => {
                const missedVal = original.substring(d.start, d.end);
                
                tableRows += `
                    <tr>
                        <td><span class="missed-badge">${d.entity_type}</span></td>
                        <td><span class="missed-text-preview">${escapeHtml(missedVal)}</span></td>
                        <td>${d.start} - ${d.end}</td>
                        <td>${Math.round(d.score * 100)}%</td>
                    </tr>
                `;
                
                const highlightTag = `<mark class="pii-highlight missed" data-entity="MISSED: ${d.entity_type}">${missedVal}</mark>`;
                highlightedOriginal = highlightedOriginal.substring(0, d.start) + highlightTag + highlightedOriginal.substring(d.end);
            });
            
            missedListHTML = `
                <div class="audit-missed-list">
                    <h4>Missed PII Detections</h4>
                    <div class="missed-table-container">
                        <table class="missed-table">
                            <thead>
                                <tr>
                                    <th>Entity Type</th>
                                    <th>Unredacted Value</th>
                                    <th>Span Offsets</th>
                                    <th>Confidence</th>
                                </tr>
                            </thead>
                            <tbody>
                                ${tableRows}
                            </tbody>
                        </table>
                    </div>
                </div>
                
                <div class="audit-missed-list">
                    <h4>Original Text Leakage Map</h4>
                    <div class="compare-view" style="max-height: 250px;">${highlightedOriginal}</div>
                </div>
            `;
        }
        
        elements.auditReportArea.innerHTML = `
            <div class="audit-report">
                ${bannerHTML}
                ${missedListHTML}
            </div>
        `;
    }

    // Helper functions
    function formatBytes(bytes, decimals = 2) {
        if (bytes === 0) return '0 Bytes';
        const k = 1024;
        const dm = decimals < 0 ? 0 : decimals;
        const sizes = ['Bytes', 'KB', 'MB', 'GB'];
        const i = Math.floor(Math.log(bytes) / Math.log(k));
        return parseFloat((bytes / Math.pow(k, i)).toFixed(dm)) + ' ' + sizes[i];
    }
    
    function escapeHtml(text) {
        return text
            .replace(/&/g, "&amp;")
            .replace(/</g, "&lt;")
            .replace(/>/g, "&gt;")
            .replace(/"/g, "&quot;")
            .replace(/'/g, "&#039;");
    }

    // Start App
    init();
});
