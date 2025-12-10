/**
 * SD3 Converter - Wizard JavaScript
 * Multi-step wizard with file upload, preview, and download
 */

// State
let currentStep = 1;
const totalSteps = 4;
let courseType = 'S';
let convertedData = null;

// File types
const fileTypes = ['lstconc', 'lstrace', 'lststart'];
const uploadedFiles = new Set();

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    initDropZones();
    initDatePicker();
    updateNavButtons();
    updateProgress();
});

// ============ Step Navigation ============

function nextStep() {
    if (currentStep === 1 && !validateStep1()) return;
    if (currentStep === 2 && !validateStep2()) return;
    if (currentStep === 2) {
        // Moving to preview - load data
        loadPreview();
        return;
    }
    if (currentStep === 3) {
        // Moving to download - convert
        convertFiles();
        return;
    }
    
    goToStep(currentStep + 1);
}

function prevStep() {
    if (currentStep > 1) {
        goToStep(currentStep - 1);
    }
}

function goToStep(step) {
    // Hide current step
    document.getElementById(`step-${currentStep}`).classList.remove('active');
    document.querySelector(`.step[data-step="${currentStep}"]`).classList.remove('active');
    
    // Mark previous steps as completed
    for (let i = 1; i < step; i++) {
        document.querySelector(`.step[data-step="${i}"]`).classList.add('completed');
    }
    
    // Remove completed class from steps after current
    for (let i = step + 1; i <= totalSteps; i++) {
        document.querySelector(`.step[data-step="${i}"]`).classList.remove('completed');
    }
    
    // Show new step
    currentStep = step;
    document.getElementById(`step-${currentStep}`).classList.add('active');
    document.querySelector(`.step[data-step="${currentStep}"]`).classList.add('active');
    document.querySelector(`.step[data-step="${currentStep}"]`).classList.remove('completed');
    
    updateNavButtons();
    updateProgress();
}

function navigateToStep(step) {
    // Can only navigate to completed steps or the next step
    const stepElement = document.querySelector(`.step[data-step="${step}"]`);
    const isCompleted = stepElement.classList.contains('completed');
    const isActive = stepElement.classList.contains('active');
    const isNext = step === currentStep + 1;
    
    if (isActive) return; // Already on this step
    
    if (isCompleted || step < currentStep) {
        // Can go back to any completed step
        goToStep(step);
    } else if (isNext) {
        // Going forward - use nextStep() to run validation
        nextStep();
    } else {
        // Can't skip ahead
        showToast('יש להשלים את השלבים הקודמים');
    }
}

function updateNavButtons() {
    const prevBtn = document.getElementById('prev-btn');
    const nextBtn = document.getElementById('next-btn');
    
    prevBtn.disabled = currentStep === 1;
    
    // Hide nav on last step
    if (currentStep === 4) {
        prevBtn.style.display = 'none';
        nextBtn.style.display = 'none';
    } else {
        prevBtn.style.display = 'flex';
        nextBtn.style.display = 'flex';
    }
    
    // Update next button text
    if (currentStep === 2) {
        nextBtn.innerHTML = `תצוגה מקדימה <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="15 18 9 12 15 6"/></svg>`;
    } else if (currentStep === 3) {
        nextBtn.innerHTML = `המר והורד <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="15 18 9 12 15 6"/></svg>`;
    } else {
        nextBtn.innerHTML = `הבא <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="15 18 9 12 15 6"/></svg>`;
    }
}

function updateProgress() {
    const progressFill = document.getElementById('progress-fill');
    const percentage = ((currentStep - 1) / (totalSteps - 1)) * 100;
    progressFill.style.width = `${percentage}%`;
}

// ============ Validation ============

function validateStep1() {
    const missing = fileTypes.filter(f => !uploadedFiles.has(f));
    if (missing.length > 0) {
        const names = {
            'lstconc': 'מתחרים',
            'lstrace': 'מקצים',
            'lststart': 'סדר הזנקה'
        };
        showToast(`חסרים קבצים: ${missing.map(f => names[f]).join(', ')}`);
        return false;
    }
    return true;
}

function validateStep2() {
    // Optional validation - allow proceeding even without all details
    return true;
}

// ============ File Upload ============

function initDropZones() {
    fileTypes.forEach(fileType => {
        const dropZone = document.getElementById(`dropzone-${fileType}`);
        const fileInput = document.getElementById(`file-${fileType}`);
        const card = document.getElementById(`card-${fileType}`);
        
        if (!card || !fileInput) return;
        
        // Click anywhere on card to select file (always allow, even to replace)
        card.addEventListener('click', (e) => {
            fileInput.click();
        });
        
        // File selected
        fileInput.addEventListener('change', (e) => {
            if (e.target.files.length > 0) {
                handleFile(e.target.files[0], fileType);
            }
        });
        
        // Drag events on card
        card.addEventListener('dragover', (e) => {
            e.preventDefault();
            card.classList.add('dragover');
            if (dropZone) dropZone.classList.add('dragover');
        });
        
        card.addEventListener('dragleave', (e) => {
            e.preventDefault();
            card.classList.remove('dragover');
            if (dropZone) dropZone.classList.remove('dragover');
        });
        
        card.addEventListener('drop', (e) => {
            e.preventDefault();
            card.classList.remove('dragover');
            if (dropZone) dropZone.classList.remove('dragover');
            if (e.dataTransfer.files.length > 0) {
                handleFile(e.dataTransfer.files[0], fileType);
            }
        });
    });
}

async function handleFile(file, fileType) {
    const dropZone = document.getElementById(`dropzone-${fileType}`);
    const card = document.getElementById(`card-${fileType}`);
    const fileNameSpan = document.getElementById(`filename-${fileType}`);
    
    showLoading('מעלה קובץ...');
    
    try {
        const base64Content = await readFileAsBase64(file);
        const result = await eel.upload_file(fileType, file.name, base64Content)();
        
        hideLoading();
        
        if (result.success) {
            dropZone.classList.add('uploaded');
            card.classList.add('uploaded');
            fileNameSpan.textContent = file.name;
            uploadedFiles.add(fileType);
        } else {
            showToast(result.message);
        }
    } catch (error) {
        hideLoading();
        showToast('שגיאה בהעלאת הקובץ');
    }
}

function readFileAsBase64(file) {
    return new Promise((resolve, reject) => {
        const reader = new FileReader();
        reader.onload = () => resolve(reader.result.split(',')[1]);
        reader.onerror = reject;
        reader.readAsDataURL(file);
    });
}

// ============ Date & Course ============

function initDatePicker() {
    const dateInput = document.getElementById('meet-date');
    if (dateInput) {
        const today = new Date();
        dateInput.value = today.toISOString().split('T')[0];
    }
}

function selectCourse(value) {
    courseType = value;
    document.querySelectorAll('.toggle-btn').forEach(btn => {
        btn.classList.toggle('active', btn.dataset.value === value);
    });
}

// ============ Preview ============

async function loadPreview() {
    const meetName = document.getElementById('meet-name').value.trim();
    const facility = document.getElementById('facility').value.trim();
    const city = document.getElementById('city').value.trim();
    const meetDate = formatDateForBackend(document.getElementById('meet-date').value);
    
    showLoading('טוען תצוגה מקדימה...');
    
    try {
        const result = await eel.get_preview(meetName, facility, city, meetDate, courseType)();
        
        hideLoading();
        
        if (result.success) {
            // Update stats
            document.getElementById('stat-swimmers').textContent = result.stats.swimmers;
            document.getElementById('stat-events').textContent = result.stats.events;
            document.getElementById('stat-teams').textContent = result.stats.teams;
            document.getElementById('stat-entries').textContent = result.stats.entries;
            
            // Display validation alerts
            displayValidationIssues(result.issues || []);
            
            // Populate tables
            populateSwimmersTable(result.swimmers);
            populateEventsTable(result.events);
            populateTeamsTable(result.teams);
            
            // Show raw preview
            document.getElementById('raw-content').textContent = result.raw_preview;
            
            goToStep(3);
        } else {
            showToast(result.message);
        }
    } catch (error) {
        hideLoading();
        showToast('שגיאה בטעינת התצוגה המקדימה');
    }
}

// Store validation issues globally for reference
let validationIssues = [];

function displayValidationIssues(issues) {
    validationIssues = issues;
    const container = document.getElementById('validation-alerts');
    const countEl = document.getElementById('validation-count');
    
    const errors = issues.filter(i => i.type === 'error');
    const warnings = issues.filter(i => i.type === 'warning');
    const infos = issues.filter(i => i.type === 'info');
    
    // Update count
    const totalIssues = errors.length + warnings.length;
    countEl.textContent = totalIssues > 0 
        ? `${errors.length} שגיאות, ${warnings.length} אזהרות` 
        : 'ללא בעיות';
    
    let html = '';
    
    // If no issues, show success
    if (issues.length === 0 || (errors.length === 0 && warnings.length === 0 && infos.length === 0)) {
        html = `
            <div class="validation-alert success">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    <path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/>
                    <polyline points="22 4 12 14.01 9 11.01"/>
                </svg>
                <span>כל הקבצים תקינים - לא נמצאו בעיות</span>
            </div>
        `;
        container.innerHTML = html;
        return;
    }
    
    // Show all issues
    issues.forEach((issue, index) => {
        const hasDetails = issue.details && issue.details.length > 0;
        const icon = getIssueIcon(issue.type);
        
        html += `
            <div class="validation-alert ${issue.type} ${hasDetails ? 'clickable' : ''}" 
                 onclick="${hasDetails ? `toggleIssueDetails(${index})` : ''}"
                 data-issue-index="${index}">
                ${icon}
                <div class="alert-content">
                    <span class="alert-message">${issue.message}</span>
                    ${hasDetails ? `<span class="alert-action">לחץ להצגת פרטים ומעבר לטבלה</span>` : ''}
                </div>
                ${hasDetails ? `
                    <svg class="expand-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        <polyline points="6 9 12 15 18 9"/>
                    </svg>
                ` : ''}
                ${hasDetails ? `
                    <div class="validation-details">
                        <div class="validation-details-list">
                            ${formatIssueDetails(issue)}
                        </div>
                    </div>
                ` : ''}
            </div>
        `;
    });
    
    container.innerHTML = html;
}

function getIssueIcon(type) {
    switch(type) {
        case 'error':
            return `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <circle cx="12" cy="12" r="10"/>
                <line x1="15" y1="9" x2="9" y2="15"/>
                <line x1="9" y1="9" x2="15" y2="15"/>
            </svg>`;
        case 'warning':
            return `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"/>
                <line x1="12" y1="9" x2="12" y2="13"/>
                <line x1="12" y1="17" x2="12.01" y2="17"/>
            </svg>`;
        case 'info':
            return `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <circle cx="12" cy="12" r="10"/>
                <line x1="12" y1="16" x2="12" y2="12"/>
                <line x1="12" y1="8" x2="12.01" y2="8"/>
            </svg>`;
        default:
            return '';
    }
}

function formatIssueDetails(issue) {
    let html = '';
    
    issue.details.forEach((detail, idx) => {
        switch(issue.code) {
            case 'duplicates':
                html += `<div class="validation-details-item" onclick="event.stopPropagation(); highlightAndJump('swimmers', '${detail.swimmer_id}')">
                    <strong>${detail.name}</strong> (${detail.swimmer_id}) - מקצה ${detail.event} - ${detail.count} פעמים
                </div>`;
                break;
            case 'missing_swimmers':
                html += `<div class="validation-details-item" onclick="event.stopPropagation(); searchFor('${detail.swimmer_id}')">
                    שחיין ${detail.swimmer_id} - מקצה ${detail.event}, מסלול ${detail.lane}
                </div>`;
                break;
            case 'missing_events':
                html += `<div class="validation-details-item" onclick="event.stopPropagation(); searchFor('${detail.event}')">
                    מקצה ${detail.event} - ${detail.swimmer_name} (${detail.swimmer_id})
                </div>`;
                break;
            case 'no_entries':
                html += `<div class="validation-details-item" onclick="event.stopPropagation(); highlightAndJump('swimmers', '${detail.swimmer_id}')">
                    ${detail.name} (${detail.swimmer_id}) - ${detail.team}
                </div>`;
                break;
            case 'empty_events':
                html += `<div class="validation-details-item" onclick="event.stopPropagation(); highlightAndJump('events', '${detail.event}')">
                    מקצה ${detail.event}
                </div>`;
                break;
            case 'empty_names':
                html += `<div class="validation-details-item" onclick="event.stopPropagation(); highlightAndJump('swimmers', '${detail.swimmer_id}')">
                    ${detail.firstname} ${detail.lastname} (${detail.swimmer_id}) - ${detail.team}
                </div>`;
                break;
            default:
                html += `<div class="validation-details-item">${JSON.stringify(detail)}</div>`;
        }
    });
    
    if (issue.total > issue.details.length) {
        html += `<div class="validation-details-item" style="text-align:center; opacity:0.7;">
            ... ועוד ${issue.total - issue.details.length} נוספים
        </div>`;
    }
    
    return html;
}

function toggleIssueDetails(index) {
    const alert = document.querySelector(`[data-issue-index="${index}"]`);
    alert.classList.toggle('expanded');
}

function highlightAndJump(tab, id) {
    // Switch to the correct tab
    showPreviewTab(tab);
    
    // Clear previous highlights
    document.querySelectorAll('.preview-table tr.highlighted').forEach(row => {
        row.classList.remove('highlighted');
    });
    
    // Find and highlight the row
    const table = document.getElementById(`table-${tab}`);
    if (table) {
        const rows = table.querySelectorAll('tr');
        rows.forEach(row => {
            const firstCell = row.querySelector('td');
            if (firstCell) {
                // Check if any cell contains the ID
                const cells = row.querySelectorAll('td');
                cells.forEach(cell => {
                    if (cell.textContent.includes(id)) {
                        row.classList.add('highlighted');
                        row.scrollIntoView({ behavior: 'smooth', block: 'center' });
                    }
                });
            }
        });
    }
}

function searchFor(term) {
    const searchInput = document.getElementById('search-input');
    searchInput.value = term;
    filterTables();
}

// ============ Search Functionality ============

function filterTables() {
    const searchInput = document.getElementById('search-input');
    const searchBar = searchInput.closest('.search-bar');
    const term = searchInput.value.trim().toLowerCase();
    
    // Toggle clear button visibility
    if (term) {
        searchBar.classList.add('has-value');
    } else {
        searchBar.classList.remove('has-value');
    }
    
    // Filter all tables
    ['swimmers', 'events', 'teams'].forEach(tableId => {
        const tbody = document.getElementById(`table-${tableId}`);
        if (!tbody) return;
        
        const rows = tbody.querySelectorAll('tr');
        rows.forEach(row => {
            if (!term) {
                row.classList.remove('hidden', 'search-match');
                return;
            }
            
            const text = row.textContent.toLowerCase();
            if (text.includes(term)) {
                row.classList.remove('hidden');
                row.classList.add('search-match');
            } else {
                row.classList.add('hidden');
                row.classList.remove('search-match');
            }
        });
    });
}

function clearSearch() {
    const searchInput = document.getElementById('search-input');
    searchInput.value = '';
    filterTables();
    
    // Also clear highlights
    document.querySelectorAll('.preview-table tr.highlighted').forEach(row => {
        row.classList.remove('highlighted');
    });
}

function populateSwimmersTable(swimmers) {
    const tbody = document.getElementById('table-swimmers');
    tbody.innerHTML = swimmers.slice(0, 100).map((s, i) => `
        <tr data-id="${s.id || ''}">
            <td>${i + 1}</td>
            <td>${s.id || ''}</td>
            <td>${s.lastname}</td>
            <td>${s.firstname}</td>
            <td>${s.birthyear}</td>
            <td>${s.team}</td>
        </tr>
    `).join('');
    
    if (swimmers.length > 100) {
        tbody.innerHTML += `<tr><td colspan="6" style="text-align:center;color:var(--text-muted)">... ועוד ${swimmers.length - 100} שחיינים</td></tr>`;
    }
}

function populateEventsTable(events) {
    const tbody = document.getElementById('table-events');
    tbody.innerHTML = events.map(e => `
        <tr>
            <td>${e.event_num}</td>
            <td>${e.distance} מ'</td>
            <td>${e.style}</td>
            <td>${e.category}</td>
            <td>${e.heats}</td>
        </tr>
    `).join('');
}

function populateTeamsTable(teams) {
    const tbody = document.getElementById('table-teams');
    tbody.innerHTML = teams.map(t => `
        <tr>
            <td>${t.code}</td>
            <td>${t.name}</td>
            <td>${t.count}</td>
        </tr>
    `).join('');
}

function showPreviewTab(tabName) {
    // Update buttons
    document.querySelectorAll('.tab-btn').forEach(btn => {
        btn.classList.toggle('active', btn.textContent.includes(
            tabName === 'swimmers' ? 'שחיינים' :
            tabName === 'events' ? 'מקצים' :
            tabName === 'teams' ? 'קבוצות' : 'SD3'
        ));
    });
    
    // Show panel
    document.querySelectorAll('.preview-panel').forEach(panel => {
        panel.classList.remove('active');
    });
    document.getElementById(`preview-${tabName}`).classList.add('active');
}

// ============ Conversion ============

async function convertFiles() {
    const meetName = document.getElementById('meet-name').value.trim();
    const facility = document.getElementById('facility').value.trim();
    const city = document.getElementById('city').value.trim();
    const meetDate = formatDateForBackend(document.getElementById('meet-date').value);
    
    showLoading('ממיר קבצים...');
    
    try {
        const result = await eel.convert_files(meetName, facility, city, meetDate, courseType)();
        
        hideLoading();
        
        if (result.success) {
            convertedData = result;
            
            // Update download screen
            document.getElementById('final-records').textContent = result.record_count;
            document.getElementById('download-filename').textContent = result.filename;
            
            goToStep(4);
        } else {
            showToast(result.message);
        }
    } catch (error) {
        hideLoading();
        showToast('שגיאה בהמרה');
    }
}

function downloadFile() {
    if (!convertedData) return;
    
    const binaryString = atob(convertedData.content);
    const bytes = new Uint8Array(binaryString.length);
    for (let i = 0; i < binaryString.length; i++) {
        bytes[i] = binaryString.charCodeAt(i);
    }
    
    const blob = new Blob([bytes], { type: 'application/octet-stream' });
    const url = URL.createObjectURL(blob);
    
    const a = document.createElement('a');
    a.href = url;
    a.download = convertedData.filename;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    
    URL.revokeObjectURL(url);
    
    showToast('הקובץ הורד בהצלחה!', 'success');
}

// ============ Utilities ============

function formatDateForBackend(dateStr) {
    if (!dateStr) return '';
    const parts = dateStr.split('-');
    if (parts.length === 3) {
        return `${parts[2]}/${parts[1]}/${parts[0]}`;
    }
    return dateStr;
}

function startOver() {
    // Reset state
    currentStep = 1;
    uploadedFiles.clear();
    convertedData = null;
    courseType = 'S';
    
    // Reset UI
    fileTypes.forEach(fileType => {
        const dropZone = document.getElementById(`dropzone-${fileType}`);
        const card = document.getElementById(`card-${fileType}`);
        const fileNameSpan = document.getElementById(`filename-${fileType}`);
        
        dropZone.classList.remove('uploaded');
        card.classList.remove('uploaded');
        fileNameSpan.textContent = '';
    });
    
    // Reset form
    document.getElementById('meet-name').value = '';
    document.getElementById('facility').value = '';
    document.getElementById('city').value = '';
    initDatePicker();
    selectCourse('S');
    
    // Reset steps
    document.querySelectorAll('.wizard-step').forEach(step => step.classList.remove('active'));
    document.querySelectorAll('.step').forEach(step => {
        step.classList.remove('active', 'completed');
    });
    
    document.getElementById('step-1').classList.add('active');
    document.querySelector('.step[data-step="1"]').classList.add('active');
    
    // Reset nav
    document.getElementById('prev-btn').style.display = 'flex';
    document.getElementById('next-btn').style.display = 'flex';
    
    updateNavButtons();
    updateProgress();
    
    // Clear files on backend
    eel.clear_files()();
}

function showLoading(text = 'טוען...') {
    document.getElementById('loading-text').textContent = text;
    document.getElementById('loading-overlay').classList.add('active');
}

function hideLoading() {
    document.getElementById('loading-overlay').classList.remove('active');
}

function showToast(message, type = 'error') {
    const toast = document.getElementById('toast');
    const toastMessage = document.getElementById('toast-message');
    
    toastMessage.textContent = message;
    toast.className = `toast ${type} show`;
    
    setTimeout(() => {
        toast.classList.remove('show');
    }, 4000);
}
