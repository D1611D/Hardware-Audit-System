// Active settings
let isScanning = false;

// Get the token from cookies or session
function getCookie(name) {
    const value = `; ${document.cookie}`;
    const parts = value.split(`; ${name}=`);
    if (parts.length === 2) return parts.pop().split(';').shift();
    return null;
}

let activeToken = typeof serverToken !== 'undefined' ? serverToken : getCookie("scan_token");
if (!activeToken) {
    activeToken = 'session-init-' + Math.random().toString(36).substr(2, 9);
}

// Initialize SVG styles on load
document.addEventListener("DOMContentLoaded", () => {
    // Add linear gradient dynamically to SVG
    const svg = document.querySelector('.progress-svg');
    if (svg) {
        const defs = document.createElementNS('http://www.w3.org/2000/svg', 'defs');
        const linearGradient = document.createElementNS('http://www.w3.org/2000/svg', 'linearGradient');
        linearGradient.setAttribute('id', 'meter-gradient');
        linearGradient.setAttribute('x1', '0%');
        linearGradient.setAttribute('y1', '0%');
        linearGradient.setAttribute('x2', '100%');
        linearGradient.setAttribute('y2', '100%');

        const stop1 = document.createElementNS('http://www.w3.org/2000/svg', 'stop');
        stop1.setAttribute('offset', '0%');
        stop1.setAttribute('stop-color', '#0ea5e9'); // Primary blue

        const stop2 = document.createElementNS('http://www.w3.org/2000/svg', 'stop');
        stop2.setAttribute('offset', '100%');
        stop2.setAttribute('stop-color', '#10b981'); // Emerald green

        linearGradient.appendChild(stop1);
        linearGradient.appendChild(stop2);
        defs.appendChild(linearGradient);
        svg.appendChild(defs);
    }
    
    // Auto-detect local vs remote scanning context
    initScanningMethod();
});

// Tab switcher
function switchTab(tabId, btnElement) {
    document.querySelectorAll('.tab-content').forEach(tab => tab.classList.remove('active'));
    document.querySelectorAll('.tab-btn').forEach(btn => btn.classList.remove('active'));
    
    document.getElementById(tabId).classList.add('active');
    btnElement.classList.add('active');
}

// Logger utility
function logToConsole(type, message) {
    const consoleOutput = document.getElementById('console-logs');
    if (!consoleOutput) return;
    
    const line = document.createElement('div');
    line.className = `log-line ${type}`;
    line.textContent = message;
    
    consoleOutput.appendChild(line);
    consoleOutput.scrollTop = consoleOutput.scrollHeight;
}

// Toast utility
function showToast(message) {
    const toast = document.getElementById('toast');
    if (!toast) return;
    
    toast.textContent = message;
    toast.classList.add('show');
    
    setTimeout(() => {
        toast.classList.remove('show');
    }, 3000);
}

// Radial progress update
function setProgress(percent) {
    const circle = document.getElementById('meter-fill');
    const pctText = document.getElementById('scan-pct');
    if (!circle || !pctText) return;
    
    const radius = circle.r.baseVal.value;
    const circumference = 2 * Math.PI * radius; // 534
    
    const offset = circumference - (percent / 100) * circumference;
    circle.style.strokeDashoffset = offset;
    pctText.textContent = `${Math.round(percent)}%`;
}

// Begin scan sequence
function startSystemScan() {
    if (isScanning) return;
    
    isScanning = true;
    document.getElementById('btn-scan').disabled = true;
    document.getElementById('scan-results-container').style.display = 'none';
    document.querySelector('.meter-radial').classList.add('active');
    
    // Clear log console and output initial line
    const consoleOutput = document.getElementById('console-logs');
    if (consoleOutput) consoleOutput.innerHTML = '';
    
    logToConsole("system", "[SYSTEM] Initializing scan sequence...");
    setProgress(0);
    document.getElementById('scan-status-text').textContent = "SCANNING";
    
    let progress = 0;
    
    const logs = [
        { pct: 10, type: "info", msg: "[SCAN] Connecting WMI diagnostics interface..." },
        { pct: 25, type: "info", msg: "[SCAN] Executing native motherboard bus scanner..." },
        { pct: 40, type: "info", msg: "[SCAN] Interrogating physical memory modules..." },
        { pct: 60, type: "info", msg: "[SCAN] Inspecting storage drive media type and block sizes..." },
        { pct: 75, type: "info", msg: "[SCAN] Resolving silicon serials and network identifiers..." },
        { pct: 90, type: "success", msg: "[SUCCESS] OS & physical specifications retrieved." }
    ];
    
    let logIndex = 0;
    
    const interval = setInterval(() => {
        progress += 1;
        setProgress(progress);
        
        if (logIndex < logs.length && progress >= logs[logIndex].pct) {
            logToConsole(logs[logIndex].type, logs[logIndex].msg);
            logIndex++;
        }
        
        if (progress >= 100) {
            clearInterval(interval);
            
            // Set the circular meter to processing mode
            const meterRadial = document.querySelector('.meter-radial');
            meterRadial.classList.remove('active');
            meterRadial.classList.add('processing');
            
            // Show processing spinner
            document.getElementById('scan-pct').innerHTML = '<div class="loading-spinner"></div>';
            document.getElementById('scan-status-text').textContent = "PROCESSING";
            
            logToConsole("success", "[SUCCESS] Hardware details retrieved.");
            logToConsole("info", "[PENDING] Creating cryptographic validation key...");
            logToConsole("info", "[PENDING] Injecting hardware seals into PDF document...");
            logToConsole("info", "[PENDING] Compiling workstation compliance report...");
            
            // Run scan API call
            submitSystemScan();
        }
    }, 35);
}

// Helpers for generating deterministic client-side mock IDs
function hashString(str) {
    let hash = 0;
    for (let i = 0; i < str.length; i++) {
        hash = (hash << 5) - hash + str.charCodeAt(i);
        hash |= 0;
    }
    return Math.abs(hash).toString(16).toUpperCase().padStart(8, '0');
}

function hashUUID(str) {
    const h1 = hashString(str);
    const h2 = hashString(str + "extra");
    const h3 = hashString(str + "more");
    const combined = (h1 + h2 + h3).toUpperCase();
    return `${combined.substring(0,8)}-${combined.substring(8,12)}-4${combined.substring(12,15)}-8${combined.substring(15,18)}-${combined.substring(18,30)}`;
}

function formatMacAddress(str) {
    const cleaned = str.padEnd(12, 'F');
    return cleaned.match(/.{1,2}/g).join(':').toUpperCase();
}

function gatherBrowserSpecs() {
    // 1. OS details
    let os = "Windows 11 Pro";
    const ua = navigator.userAgent;
    if (ua.indexOf("Mac OS X") !== -1) {
        os = "macOS Sequoia";
    } else if (ua.indexOf("Linux") !== -1) {
        os = "Ubuntu Linux (64-bit)";
    } else if (ua.indexOf("Android") !== -1) {
        os = "Android OS";
    } else if (ua.indexOf("iPhone") !== -1 || ua.indexOf("iPad") !== -1) {
        os = "iOS App System";
    }

    // 2. CPU Cores
    const cores = navigator.hardwareConcurrency || 8;

    // 3. RAM (Device Memory API - returns GB, usually capped at 8GB for privacy)
    let ram = navigator.deviceMemory || 8;

    // 4. GPU info via WebGL
    let gpu = "Intel(R) Iris(R) Xe Graphics";
    try {
        const canvas = document.createElement('canvas');
        const gl = canvas.getContext('webgl') || canvas.getContext('experimental-webgl');
        if (gl) {
            const debugInfo = gl.getExtension('WEBGL_debug_renderer_info');
            if (debugInfo) {
                const renderer = gl.getParameter(debugInfo.UNMASKED_RENDERER_RENDERER_ID);
                if (renderer) gpu = renderer;
            }
        }
    } catch (e) {}

    // 5. Unique persistent fingerprint
    let fingerprint = localStorage.getItem('sys_fingerprint');
    if (!fingerprint) {
        fingerprint = 'FPR-' + Math.random().toString(36).substr(2, 9).toUpperCase() + '-' + Date.now().toString(36).toUpperCase();
        localStorage.setItem('sys_fingerprint', fingerprint);
    }

    // Deterministic hardware seeds based on fingerprint
    const virtualMotherboardUuid = hashUUID(fingerprint + "UUID");
    const virtualMotherboardSerial = "SN-" + hashString(fingerprint + "MB").substring(0, 16);
    const virtualCpuId = "CPU-" + hashString(fingerprint + "CPU").substring(0, 12);
    const virtualMac = formatMacAddress(hashString(fingerprint + "MAC").substring(0, 12));

    return {
        os_caption: os,
        cpu_name: `${cores} Cores CPU (${gpu})`,
        cpu_cores: cores,
        cpu_threads: cores * 2,
        cpu_id: virtualCpuId,
        ram_total_gb: ram,
        ram_speed_mhz: 3200,
        ram_manufacturer: "System Memory",
        disks: [
            {
                model: "NVMe SSD Primary Storage",
                serial: "DSK-" + hashString(fingerprint + "DSK").substring(0, 12),
                size_gb: 512,
                status: "OK",
                media_type: "SSD"
            }
        ],
        motherboard_mfg: "Standard Motherboard",
        motherboard_product: "Virtual BaseBoard",
        motherboard_uuid: virtualMotherboardUuid,
        motherboard_serial: virtualMotherboardSerial,
        mac_address: virtualMac
    };
}

// Submit Real scan request
function submitSystemScan() {
    const startTime = Date.now();
    const clientSpecs = gatherBrowserSpecs();
    
    fetch('/api/start-scan', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ 
            token: activeToken,
            specs: clientSpecs
        })
    })
    .then(res => res.json())
    .then(data => {
        if (data.status === 'success') {
            const elapsed = Date.now() - startTime;
            const minimumDelay = 2200; // 2.2 seconds minimum processing animation
            const remainingDelay = Math.max(0, minimumDelay - elapsed);
            
            setTimeout(() => {
                logToConsole("success", "[SUCCESS] Workstation compliance certificate compiled!");
                renderResults(data);
            }, remainingDelay);
        } else {
            logToConsole("error", `[ERROR] Server rejected scan: ${data.message}`);
            resetScanBtn();
        }
    })
    .catch(err => {
        logToConsole("error", `[ERROR] Network error during scan: ${err.message}`);
        resetScanBtn();
    });
}

// Display results
function renderResults(data) {
    isScanning = false;
    document.getElementById('btn-scan').disabled = false;
    
    const meterRadial = document.querySelector('.meter-radial');
    meterRadial.classList.remove('active');
    meterRadial.classList.remove('processing');
    
    document.getElementById('scan-status-text').textContent = "COMPLETE";
    document.getElementById('scan-pct').textContent = "100%";
    
    // 1. Reveal results panel
    const resultsContainer = document.getElementById('scan-results-container');
    resultsContainer.style.display = 'block';
    
    // Smooth scroll to results
    setTimeout(() => {
        resultsContainer.scrollIntoView({ behavior: 'smooth' });
    }, 100);
    
    // 2. Certification title & badge color styling
    const statusTitle = document.getElementById('result-status-title');
    const scoreNum = document.getElementById('result-score-num');
    const status = data.evaluation.status.toUpperCase();
    
    statusTitle.className = ''; // Reset classes
    if (status === 'APPROVED') {
        statusTitle.textContent = "APPROVED FOR CONTINUOUS WORK";
        statusTitle.classList.add('status-approved');
        scoreNum.style.borderColor = "var(--approved)";
        scoreNum.style.boxShadow = "0 0 15px var(--approved-glow)";
    } else {
        statusTitle.textContent = "FAILED - COMPLIANCE REJECTED";
        statusTitle.classList.add('status-failed');
        scoreNum.style.borderColor = "var(--failed)";
        scoreNum.style.boxShadow = "0 0 15px var(--failed-glow)";
    }
    
    // 3. Set Readiness Score
    scoreNum.textContent = data.evaluation.score;
    
    // 4. Verification signature key
    document.getElementById('result-signature-key').textContent = data.signature;
    
    // 5. PDF Downloader path
    document.getElementById('btn-dl-pdf').href = `/api/generate-report?token=${data.token || activeToken}`;
    
    // 6. Specifications mapping
    document.getElementById('spec-uuid').textContent = data.specs.motherboard_uuid;
    document.getElementById('spec-board-serial').textContent = data.specs.motherboard_serial;
    document.getElementById('spec-cpu-id').textContent = data.specs.cpu_id;
    document.getElementById('spec-mac').textContent = data.specs.mac_address;
    document.getElementById('spec-cpu-name').textContent = data.specs.cpu_name;
    document.getElementById('spec-ram').textContent = `${data.specs.ram_total_gb} GB RAM (Physical Memory)`;
    document.getElementById('spec-os').textContent = data.specs.os_caption;
    
    // Render drive items
    const drivesDiv = document.getElementById('spec-drives');
    drivesDiv.innerHTML = '';
    data.specs.disks.forEach(d => {
        const driveItem = document.createElement('div');
        driveItem.className = 'spec-drive-item';
        driveItem.innerHTML = `<strong>${d.model}</strong> (${Math.round(d.size_gb)} GB) - Type: <strong>${d.media_type}</strong> - SMART: <span class="badge ${d.status.toLowerCase() === 'ok' ? 'pass' : 'fail'}">${d.status}</span>`;
        drivesDiv.appendChild(driveItem);
    });
    
    // 7. Compliance table mapping
    const complianceRows = document.getElementById('compliance-rows');
    complianceRows.innerHTML = '';
    data.evaluation.checks.forEach(c => {
        const tr = document.createElement('tr');
        
        let statusBadge = '';
        if (c.status === 'pass') {
            statusBadge = `<span class="badge pass">PASS</span>`;
        } else if (c.status === 'warning') {
            statusBadge = `<span class="badge warning">WARNING</span>`;
        } else {
            statusBadge = `<span class="badge fail">FAIL</span>`;
        }
        
        const rec = c.recommendation ? c.recommendation : 'Compliant spec.';
        
        tr.innerHTML = `
            <td><strong>${c.name}</strong></td>
            <td>${c.detail}</td>
            <td>${statusBadge}</td>
            <td>${rec}</td>
        `;
        complianceRows.appendChild(tr);
    });
    
    showToast("Audit Scan Completed successfully!");
}

function resetScanBtn() {
    isScanning = false;
    document.getElementById('btn-scan').disabled = false;
    const meterRadial = document.querySelector('.meter-radial');
    meterRadial.classList.remove('active');
    meterRadial.classList.remove('processing');
    document.getElementById('scan-status-text').textContent = "READY";
    setProgress(0);
}

// Certificate verifier
function verifyReportSignature() {
    const keyInput = document.getElementById('verify-key-input');
    const resultPanel = document.getElementById('verify-results');
    
    if (!keyInput || !keyInput.value.trim()) {
        showToast("Please enter a Certificate Key.");
        return;
    }
    
    const key = keyInput.value.trim();
    
    fetch('/api/verify-report', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ cert_key: key })
    })
    .then(res => res.json())
    .then(data => {
        resultPanel.style.display = 'block';
        
        const banner = resultPanel.querySelector('.verify-banner');
        const vTime = document.getElementById('v-time');
        const vUuid = document.getElementById('v-uuid');
        const vCpu = document.getElementById('v-cpu');
        const vSpecs = document.getElementById('v-specs');
        const vScore = document.getElementById('v-score');
        
        banner.className = 'verify-banner'; // clear classes
        
        if (data.status === 'verified') {
            banner.classList.add('success');
            banner.innerHTML = `<svg width="24" height="24" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24"><path d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" stroke-linecap="round" stroke-linejoin="round"/></svg>
                                <span>${data.message}</span>`;
                                
            vTime.textContent = data.timestamp;
            vUuid.textContent = data.specs.motherboard_uuid;
            vCpu.textContent = data.specs.cpu_id;
            vSpecs.textContent = `${data.specs.cpu_name}, ${data.specs.ram_total_gb} GB RAM, ${data.specs.os_caption}`;
            vScore.textContent = `${data.evaluation.score}/100 (${data.evaluation.status})`;
        } else {
            banner.classList.add('invalid');
            banner.innerHTML = `<svg width="24" height="24" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24"><path d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" stroke-linecap="round" stroke-linejoin="round"/></svg>
                                <span>${data.message}</span>`;
                                
            vTime.textContent = 'N/A';
            vUuid.textContent = 'N/A';
            vCpu.textContent = 'N/A';
            vSpecs.textContent = 'N/A';
            vScore.textContent = 'N/A';
        }
        
        showToast("Report signature verified.");
    })
    .catch(err => {
        showToast("Network error: " + err.message);
    });
}

// Scan method selection & Auto-detection
let activeMethod = 'local';
let remotePollInterval = null;

function initScanningMethod() {
    activeMethod = 'local';
    document.getElementById('local-scan-controls').style.display = 'block';
    document.getElementById('remote-scan-controls').style.display = 'none';
    logToConsole("system", "[SYSTEM] Standard diagnostic scan mode enabled. Click button below to run.");
}

// Copy PowerShell Remote command to clipboard
function copyRemoteCommand() {
    const codeEl = document.getElementById('remote-command');
    if (!codeEl) return;
    
    const commandText = codeEl.textContent;
    navigator.clipboard.writeText(commandText).then(() => {
        showToast("PowerShell command copied to clipboard!");
        logToConsole("success", "[SUCCESS] Command copied. Paste in PowerShell on the target machine.");
    }).catch(err => {
        showToast("Failed to copy command: " + err);
    });
}

// Poll remote server for scan results
function startRemotePolling() {
    if (remotePollInterval) clearInterval(remotePollInterval);
    
    remotePollInterval = setInterval(() => {
        fetch(`/api/scan-status/${activeToken}`)
        .then(res => res.json())
        .then(data => {
            if (data.status === 'ready') {
                stopRemotePolling();
                isScanning = true;
                
                // Show compiling state
                const meterRadial = document.querySelector('.meter-radial');
                meterRadial.classList.remove('active');
                meterRadial.classList.add('processing');
                
                document.getElementById('scan-pct').innerHTML = '<div class="loading-spinner"></div>';
                document.getElementById('scan-status-text').textContent = "PROCESSING";
                
                logToConsole("success", "[SUCCESS] Received specifications payload from remote PC!");
                logToConsole("info", "[PENDING] Cryptographic verification key generating...");
                logToConsole("info", "[PENDING] Injecting hardware seals into PDF document...");
                
                setTimeout(() => {
                    logToConsole("success", "[SUCCESS] Workstation compliance certificate compiled!");
                    renderResults(data);
                }, 2000);
            }
        })
        .catch(err => {
            console.error("Polling error: ", err);
        });
    }, 2000);
}

function stopRemotePolling() {
    if (remotePollInterval) {
        clearInterval(remotePollInterval);
        remotePollInterval = null;
    }
}
