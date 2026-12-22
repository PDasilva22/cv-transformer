/**
 * CV Transformer Pro — Application Logic v2.0
 * Features: multi-provider, history, compare, drag-drop, keyboard shortcuts
 */
(function() {
'use strict';

// ── State ──
const STATE = {
    file: null,
    provider: 'openrouter',
    format: 'pdf',
    currentView: 'preview',
    jobId: null,
    history: [],
    cvData: null,
    isProcessing: false,
    theme: 'dark',
    localResult: null,   // {blob, filename} de un CV creado sin job_id
};

// ── DOM Cache ──
const $ = (sel) => document.querySelector(sel);
const $$ = (sel) => document.querySelectorAll(sel);

const DOM = {
    dropzone: $('#dropzone'),
    fileInput: $('#file-input'),
    dropzoneDefault: $('#dropzone-default'),
    dropzoneLoaded: $('#dropzone-loaded'),
    fileName: $('#file-name'),
    fileSize: $('#file-size'),
    filePages: $('#file-pages'),
    btnRemove: $('#btn-remove'),
    btnTransform: $('#btn-transform'),
    btnTransformContent: $('.btn-transform-content'),
    btnTransformLoading: $('.btn-transform-loading'),
    processingPanel: $('#processing-panel'),
    progressFill: $('#progress-fill'),
    errorPanel: $('#error-panel'),
    errorDetail: $('#error-detail'),
    btnRetry: $('#btn-retry'),
    previewEmpty: $('#preview-empty'),
    previewResult: $('#preview-result'),
    previewIframe: $('#preview-iframe'),
    previewProviderBadge: $('#preview-provider-badge'),
    previewTime: $('#preview-time'),
    compareEmpty: $('#compare-empty'),
    compareResult: $('#compare-result'),
    compareOriginal: $('#compare-original'),
    compareHarvard: $('#compare-harvard'),
    historyEmpty: $('#history-empty'),
    historyList: $('#history-list'),
    historyCount: $('#history-count'),
    shortcutsModal: $('#shortcuts-modal'),
    panelData: $('#panel-data'),
    dataContent: $('#data-content'),
    loadingBar: $('#loading-bar'),
    themeIcon: $('#theme-icon'),
    footerClock: $('#footer-clock'),
};

// ── File Handling ──
function initDropzone() {
    DOM.dropzone.addEventListener('click', () => DOM.fileInput.click());
    DOM.dropzone.addEventListener('keydown', (e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); DOM.fileInput.click(); } });

    DOM.dropzone.addEventListener('dragover', (e) => { e.preventDefault(); DOM.dropzone.classList.add('drag-over'); });
    DOM.dropzone.addEventListener('dragleave', () => DOM.dropzone.classList.remove('drag-over'));
    DOM.dropzone.addEventListener('drop', (e) => {
        e.preventDefault();
        DOM.dropzone.classList.remove('drag-over');
        if (e.dataTransfer.files.length) {
            if (e.dataTransfer.files.length === 1) {
                handleFile(e.dataTransfer.files[0]);
            } else {
                handleBatch(Array.from(e.dataTransfer.files));
            }
        }
    });

    DOM.fileInput.addEventListener('change', (e) => {
        const files = Array.from(e.target.files);
        if (files.length === 1) {
            handleFile(files[0]);
        } else if (files.length > 1) {
            handleBatch(files);
        }
    });

    DOM.btnRemove.addEventListener('click', (e) => {
        e.stopPropagation();
        resetFile();
    });
}

function handleFile(file) {
    const name = file.name.toLowerCase();
    const ext = name.split('.').pop();
    if (!name.endsWith('.pdf') && !name.endsWith('.md') && !name.endsWith('.markdown')) {
        showError('Formato no soportado', 'Solo se aceptan archivos PDF o Markdown (.md).');
        return;
    }
    if (file.size > 10 * 1024 * 1024) {
        showError('Archivo demasiado grande', 'El límite es 10MB. Comprime tu archivo o reduce su tamaño.');
        return;
    }

    STATE.file = file;
    DOM.fileName.textContent = file.name;
    DOM.fileSize.textContent = formatBytes(file.size);

    // Mostrar icono según tipo
    const fileIcon = DOM.dropzoneLoaded.querySelector('.file-icon i');
    if (fileIcon) {
        fileIcon.className = ext === 'pdf' ? 'bi bi-file-pdf-fill' : 'bi bi-markdown-fill';
    }
    DOM.dropzoneDefault.style.display = 'none';
    DOM.dropzoneLoaded.style.display = 'block';
    DOM.btnTransform.disabled = false;
    DOM.errorPanel.style.display = 'none';
    DOM.processingPanel.style.display = 'none';

    // Estimar páginas
    estimatePages(file);

    // Actualizar step indicator
    updateSteps(1);
}

function resetFile() {
    STATE.file = null;
    STATE.jobId = null;
    STATE.cvData = null;
    DOM.fileInput.value = '';
    DOM.dropzoneDefault.style.display = '';
    DOM.dropzoneLoaded.style.display = 'none';
    DOM.btnTransform.disabled = true;
    DOM.filePages.textContent = '—';
    DOM.errorPanel.style.display = 'none';
    DOM.processingPanel.style.display = 'none';
    DOM.panelData.style.display = 'none';
    updateSteps(0);
}

function estimatePages(file) {
    const avgBytesPerPage = 50000;
    const estimated = Math.max(1, Math.round(file.size / avgBytesPerPage));
    DOM.filePages.textContent = `~${estimated} página${estimated > 1 ? 's' : ''}`;
}

function formatBytes(bytes) {
    if (!bytes) return '0 B';
    const k = 1024;
    const sizes = ['B', 'KB', 'MB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(1)) + ' ' + sizes[i];
}

// ── Provider Selection ──
function initProviders() {
    $$('.provider-option input').forEach(radio => {
        radio.addEventListener('change', (e) => {
            STATE.provider = e.target.value;
        });
    });
}

// ── Format Selection ──
function initFormats() {
    $$('.format-option').forEach(btn => {
        btn.addEventListener('click', () => {
            $$('.format-option').forEach(b => { b.classList.remove('active'); b.setAttribute('aria-pressed', 'false'); });
            btn.classList.add('active');
            btn.setAttribute('aria-pressed', 'true');
            STATE.format = btn.dataset.format;
        });
    });
}

// ── Transform ──
async function transform() {
    if (!STATE.file || STATE.isProcessing) return;

    STATE.isProcessing = true;
    DOM.btnTransformContent.style.display = 'none';
    DOM.btnTransformLoading.style.display = 'flex';
    DOM.btnTransform.disabled = true;
    DOM.processingPanel.style.display = 'block';
    DOM.errorPanel.style.display = 'none';
    DOM.progressFill.style.width = '0%';

    // Stage indicators
    setStage('stage-extract', 'active', 'Procesando...');
    setStage('stage-analyze', '', '—');
    setStage('stage-generate', '', '—');

    try {
        DOM.progressFill.style.width = '15%';
        setStage('stage-extract', 'completed', '✓');
        setStage('stage-analyze', 'active', 'Analizando...');
        DOM.progressFill.style.width = '40%';

        const formData = new FormData();
        formData.append('file', STATE.file);
        formData.append('provider', STATE.provider);
        formData.append('output_format', STATE.format);

        const resp = await fetch('/api/transform', { method: 'POST', body: formData });

        if (!resp.ok) {
            const err = await resp.json().catch(() => ({ detail: 'Error desconocido' }));
            throw new Error(err.detail || 'Error al procesar');
        }

        DOM.progressFill.style.width = '70%';
        setStage('stage-analyze', 'completed', '✓');
        setStage('stage-generate', 'active', 'Generando...');

        STATE.jobId = resp.headers.get('X-Job-ID') || Date.now().toString(36);
        const cvDataHeader = resp.headers.get('X-CV-Data');
        if (cvDataHeader) {
            try {
                STATE.cvData = JSON.parse(cvDataHeader.replace(/'/g, '"'));
            } catch(e) { /* ignore */ }
        }

        const blob = await resp.blob();
        const url = URL.createObjectURL(blob);

        DOM.progressFill.style.width = '100%';
        setStage('stage-generate', 'completed', '✓');
        updateSteps(3);

        // Show result
        showResult(url, blob);

        // Auto download
        setTimeout(() => triggerDownload(blob), 500);

        // Add to history
        addToHistory(STATE.file.name, url, STATE.provider, STATE.format);

        // Show data panel
        if (STATE.cvData) showCvData(STATE.cvData);

        notify('success', '¡CV transformado con éxito!');

    } catch (err) {
        setStage('stage-analyze', 'error', '✗');
        setStage('stage-generate', 'error', '✗');
        showError('Error al transformar', err.message);
    } finally {
        STATE.isProcessing = false;
        DOM.btnTransformContent.style.display = 'flex';
        DOM.btnTransformLoading.style.display = 'none';
        DOM.btnTransform.disabled = !STATE.file;
    }
}

function setStage(id, state, text) {
    const el = document.getElementById(id);
    if (!el) return;
    el.className = 'proc-stage';
    if (state) el.classList.add(state);
    const status = el.querySelector('.proc-status');
    if (status) status.textContent = text;
}

function showResult(url, blob) {
    DOM.previewEmpty.style.display = 'none';
    DOM.previewResult.style.display = 'flex';
    DOM.previewIframe.src = url;
    DOM.previewProviderBadge.textContent = STATE.provider;

    const now = new Date();
    DOM.previewTime.textContent = now.toLocaleTimeString('es-ES', { hour:'2-digit', minute:'2-digit' });

    // Setup compare view
    const originalUrl = URL.createObjectURL(STATE.file);
    DOM.compareOriginal.src = originalUrl;
    DOM.compareHarvard.src = url;
    DOM.compareEmpty.style.display = 'none';
    DOM.compareResult.style.display = 'flex';
}

function triggerDownload(blob) {
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = STATE.format === 'pdf' ? 'CV_Harvard.pdf' : 'CV_Harvard.docx';
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
}

function showCvData(data) {
    DOM.panelData.style.display = 'flex';
    DOM.dataContent.innerHTML = `<pre>${JSON.stringify(data, null, 2)}</pre>`;
}

// ── History ──
function addToHistory(filename, url, provider, format) {
    const entry = {
        id: Date.now(),
        filename,
        url,
        provider,
        format,
        timestamp: new Date().toISOString(),
    };
    STATE.history.unshift(entry);
    if (STATE.history.length > 20) STATE.history.pop();
    saveHistory();
    renderHistory();
    updateHistoryBadge();
}

function saveHistory() {
    try {
        const slim = STATE.history.map(h => ({ ...h, url: '' })); // Don't store blob URLs
        localStorage.setItem('cv-transformer-history', JSON.stringify(slim));
    } catch(e) { /* quota exceeded */ }
}

function loadHistory() {
    try {
        const saved = localStorage.getItem('cv-transformer-history');
        if (saved) STATE.history = JSON.parse(saved);
    } catch(e) { STATE.history = []; }
    updateHistoryBadge();
}

function updateHistoryBadge() {
    const count = STATE.history.length;
    DOM.historyCount.style.display = count > 0 ? 'flex' : 'none';
    DOM.historyCount.textContent = count;
}

function renderHistory() {
    if (STATE.history.length === 0) {
        DOM.historyEmpty.style.display = '';
        DOM.historyList.innerHTML = '';
        return;
    }
    DOM.historyEmpty.style.display = 'none';
    DOM.historyList.innerHTML = STATE.history.map(h => `
        <div class="history-item">
            <div class="history-item-icon"><i class="bi bi-file-pdf-fill" style="color:var(--accent);"></i></div>
            <div class="history-item-info">
                <div class="history-item-name">${escapeHtml(h.filename)}</div>
                <div class="history-item-meta">${h.provider} · ${new Date(h.timestamp).toLocaleString('es-ES')}</div>
            </div>
        </div>
    `).join('');
}

function escapeHtml(str) {
    const div = document.createElement('div');
    div.textContent = str;
    return div.innerHTML;
}

// ── View Switching ──
function initViews() {
    $$('.view-tab').forEach(tab => {
        tab.addEventListener('click', () => {
            const view = tab.dataset.view;
            $$('.view-tab').forEach(t => { t.classList.remove('active'); t.setAttribute('aria-selected', 'false'); });
            tab.classList.add('active');
            tab.setAttribute('aria-selected', 'true');

            $$('.view-panel').forEach(p => p.classList.remove('active'));
            const panel = document.getElementById(`view-${view}`);
            if (panel) panel.classList.add('active');
            STATE.currentView = view;
        });
    });
}

// ── Steps ──
function updateSteps(activeStep) {
    $$('.step').forEach((step, i) => {
        step.classList.remove('active', 'completed');
        if (i < activeStep) step.classList.add('completed');
        if (i === activeStep) step.classList.add('active');
    });
}

// ── Error Handling ──
function showError(title, detail) {
    DOM.errorPanel.style.display = 'flex';
    DOM.processingPanel.style.display = 'none';
    DOM.errorDetail.textContent = detail;
    const titleEl = document.getElementById('error-title');
    if (titleEl) titleEl.textContent = title;
}

// ── Notifications ──
function notify(type, message) {
    const toast = document.createElement('div');
    toast.className = `toast ${type}`;
    toast.textContent = message;
    DOM.toastContainer = DOM.toastContainer || $('#toast-container');
    DOM.toastContainer.appendChild(toast);
    setTimeout(() => { toast.style.opacity = '0'; setTimeout(() => toast.remove(), 300); }, 3500);
}

// ── Keyboard Shortcuts ──
function initKeyboard() {
    document.addEventListener('keydown', (e) => {
        const mod = e.metaKey || e.ctrlKey;
        if (mod && e.key === 'u') { e.preventDefault(); DOM.fileInput.click(); }
        if (mod && e.key === 'Enter') { e.preventDefault(); transform(); }
        if (mod && e.key === 'd') { e.preventDefault(); downloadCurrent(); }
        if (mod && e.key === 'b') { e.preventDefault(); toggleTheme(); }
        if (mod && e.key === 'h') { e.preventDefault(); switchToView('history'); }
        const escribiendo = e.target.matches?.('input, textarea, select');
        if (e.key === '?' && !mod && !escribiendo) { e.preventDefault(); toggleShortcuts(); }
        if (e.key === 'Escape') {
            DOM.shortcutsModal.style.display = 'none';
        }
    });
}

function downloadCurrent() {
    if (!STATE.jobId) {
        if (STATE.localResult) downloadBlob(STATE.localResult.blob, STATE.localResult.filename);
        return;
    }
    window.open(`/api/preview/${STATE.jobId}`, '_blank');
}

function switchToView(view) {
    const tab = document.querySelector(`.view-tab[data-view="${view}"]`);
    if (tab) tab.click();
}

function toggleTheme() {
    STATE.theme = STATE.theme === 'dark' ? 'light' : 'dark';
    document.documentElement.setAttribute('data-theme', STATE.theme);
    localStorage.setItem('cv-transformer-theme', STATE.theme);
    DOM.themeIcon.className = STATE.theme === 'dark' ? 'bi bi-sun-fill' : 'bi bi-moon-fill';
}

function toggleShortcuts() {
    const isOpen = DOM.shortcutsModal.style.display === 'flex';
    DOM.shortcutsModal.style.display = isOpen ? 'none' : 'flex';
}

// ── Modal close handlers ──
function initModals() {
    DOM.shortcutsModal.addEventListener('click', (e) => {
        if (e.target === DOM.shortcutsModal) DOM.shortcutsModal.style.display = 'none';
    });
    DOM.shortcutsModal.querySelector('.modal-close').addEventListener('click', () => {
        DOM.shortcutsModal.style.display = 'none';
    });

    // Toggle data panel
    const btnToggle = $('#btn-toggle-data');
    if (btnToggle) {
        btnToggle.addEventListener('click', () => {
            DOM.panelData.style.display = 'none';
        });
    }
}

// ── Toolbar Buttons ──
function initToolbar() {
    const btnDownload = $('#btn-download-result');
    const btnCopyLink = $('#btn-copy-link');
    const btnRetry = $('#btn-retry');
    const btnHistory = $('#btn-history');
    const btnTheme = $('#btn-theme');
    const btnHelp = $('#btn-help');

    if (btnDownload) btnDownload.addEventListener('click', downloadCurrent);
    if (btnCopyLink) btnCopyLink.addEventListener('click', () => {
        if (STATE.jobId) {
            navigator.clipboard.writeText(`${location.origin}/api/preview/${STATE.jobId}`)
                .then(() => notify('success', 'Enlace copiado'))
                .catch(() => notify('error', 'No se pudo copiar'));
        }
    });
    if (btnRetry) btnRetry.addEventListener('click', transform);
    if (btnHistory) btnHistory.addEventListener('click', () => switchToView('history'));
    if (btnTheme) btnTheme.addEventListener('click', toggleTheme);
    if (btnHelp) btnHelp.addEventListener('click', toggleShortcuts);

    // Transform button — usa streaming para Ollama (progreso en tiempo real)
    DOM.btnTransform.addEventListener('click', () => {
        if (STATE.provider === 'ollama') {
            transformStreaming(STATE.file);
        } else {
            transform();
        }
    });
}

// ── Clock ──
function updateClock() {
    if (!DOM.footerClock) return;
    const now = new Date();
    DOM.footerClock.textContent = now.toLocaleTimeString('es-ES', { hour:'2-digit', minute:'2-digit', second:'2-digit' });
}

// ── Loading Bar ──
function showLoadingBar() {
    DOM.loadingBar.classList.add('active');
    DOM.loadingBar.style.width = '60%';
    setTimeout(() => {
        DOM.loadingBar.style.width = '100%';
        setTimeout(() => { DOM.loadingBar.classList.remove('active'); DOM.loadingBar.style.width = '0%'; }, 400);
    }, 600);
}

// ── SSE Streaming Transform ──
async function transformStreaming(file) {
    if (!file || STATE.isProcessing) return;

    STATE.isProcessing = true;
    DOM.btnTransformContent.style.display = 'none';
    DOM.btnTransformLoading.style.display = 'flex';
    DOM.btnTransform.disabled = true;
    DOM.processingPanel.style.display = 'block';
    DOM.errorPanel.style.display = 'none';
    DOM.progressFill.style.width = '0%';
    setStage('stage-extract', '', '—');
    setStage('stage-analyze', '', '—');
    setStage('stage-generate', '', '—');

    const formData = new FormData();
    formData.append('file', file);
    formData.append('provider', STATE.provider);
    formData.append('output_format', STATE.format);

    try {
        const resp = await fetch('/api/transform/stream', { method: 'POST', body: formData });
        const reader = resp.body.getReader();
        const decoder = new TextDecoder();
        let buffer = '';
        let cvData = null;

        while (true) {
            const { done, value } = await reader.read();
            if (done) break;
            buffer += decoder.decode(value, { stream: true });

            const lines = buffer.split('\n');
            buffer = lines.pop() || '';

            for (const line of lines) {
                if (line.startsWith('data: ')) {
                    try {
                        const data = JSON.parse(line.slice(6));
                        switch (data.event) {
                            case 'start':
                                STATE.jobId = data.job_id;
                                break;
                            case 'progress':
                                if (data.stage === 'extracting') {
                                    setStage('stage-extract', 'active', 'Procesando...');
                                    DOM.progressFill.style.width = '15%';
                                } else if (data.stage === 'analyzing') {
                                    setStage('stage-extract', 'completed', '✓');
                                    setStage('stage-analyze', 'active', 'Analizando...');
                                    DOM.progressFill.style.width = '40%';
                                } else if (data.stage === 'generating') {
                                    setStage('stage-analyze', 'completed', '✓');
                                    setStage('stage-generate', 'active', 'Generando...');
                                    DOM.progressFill.style.width = '70%';
                                    if (data.cv_data) cvData = data.cv_data;
                                }
                                break;
                            case 'complete':
                                setStage('stage-generate', 'completed', '✓');
                                DOM.progressFill.style.width = '100%';
                                updateSteps(3);
                                STATE.jobId = data.job_id;
                                if (cvData) STATE.cvData = cvData;
                                addToHistory(file.name, '', STATE.provider, STATE.format);
                                if (cvData) showCvData(cvData);
                                notify('success', '¡CV transformado con éxito!');
                                break;
                            case 'error':
                                setStage('stage-analyze', 'error', '✗');
                                setStage('stage-generate', 'error', '✗');
                                showError('Error', data.message);
                                break;
                        }
                    } catch(e) { /* ignore parse errors on partial lines */ }
                }
            }
        }
    } catch (err) {
        showError('Error de conexión', err.message);
    } finally {
        STATE.isProcessing = false;
        DOM.btnTransformContent.style.display = 'flex';
        DOM.btnTransformLoading.style.display = 'none';
        DOM.btnTransform.disabled = !STATE.file;
    }
}

// ── Batch processing ──
async function handleBatch(files) {
    if (files.length === 0) return;
    notify('success', `Procesando ${files.length} CVs en lote...`);
    showProcessing('Procesando lote...');

    const formData = new FormData();
    files.forEach(f => formData.append('files', f));
    formData.append('provider', STATE.provider);
    formData.append('output_format', STATE.format);

    try {
        const resp = await fetch('/api/transform/batch', { method: 'POST', body: formData });
        const data = await resp.json();
        updateStatus(`Lote completado: ${data.total} CVs procesados`);

        let successCount = 0;
        data.results.forEach(r => {
            if (r.status === 'success') {
                successCount++;
                addToHistory(r.filename, '', STATE.provider, STATE.format);
            }
        });

        showSuccess();
        notify('success', `${successCount}/${data.total} CVs procesados con éxito`);
        if (data.results.some(r => r.status === 'error')) {
            const errors = data.results.filter(r => r.status === 'error').map(r => r.filename).join(', ');
            notify('error', `Errores en: ${errors}`);
        }
    } catch (err) {
        showError('Error en lote', err.message);
    } finally {
        DOM.btnTransformLoading.style.display = 'none';
        DOM.btnTransformContent.style.display = 'flex';
    }
}

// ── Diff Comparison ──
function showDiffComparison(originalText, transformedText) {
    const diffPanel = document.getElementById('view-compare');
    const diffContent = document.createElement('div');
    diffContent.id = 'diff-output';
    diffContent.style.cssText = 'flex:1;overflow:auto;padding:0.5rem;';

    // Limpiar y mostrar
    const existing = diffPanel.querySelector('#diff-output');
    if (existing) existing.remove();
    const empty = diffPanel.querySelector('.compare-empty');
    if (empty) empty.style.display = 'none';

    const unifiedDiff = Diff2Html.html(createUnifiedDiff(originalText, transformedText), {
        drawFileList: false,
        matching: 'lines',
        outputFormat: 'side-by-side',
    });
    diffContent.innerHTML = unifiedDiff;
    diffPanel.appendChild(diffContent);
}

function createUnifiedDiff(text1, text2) {
    return `diff --git a/original b/transformado
--- a/original
+++ b/transformado
@@ -1,${text1.split('\\n').length} +1,${text2.split('\\n').length} @@
${text1.split('\\n').map(l => ' ' + l).join('\\n')}
${text2.split('\\n').map(l => '+' + l).join('\\n')}
`;
}

// ── Init ──
function init() {
    // Load saved theme
    const savedTheme = localStorage.getItem('cv-transformer-theme') || 'dark';
    STATE.theme = savedTheme;
    document.documentElement.setAttribute('data-theme', savedTheme);
    DOM.themeIcon.className = savedTheme === 'dark' ? 'bi bi-sun-fill' : 'bi bi-moon-fill';

    initDropzone();
    initProviders();
    initFormats();
    initViews();
    initKeyboard();
    initModals();
    initToolbar();
    initModeTabs();
    initExampleButton();
    initWizard();
    initEnhance();
    initLinkedIn();
    loadHistory();
    renderHistory();
    updateClock();
    setInterval(updateClock, 1000);
    showLoadingBar();
}

// ── Mode Tabs ──
function initModeTabs() {
    document.querySelectorAll('.mode-tab').forEach(tab => {
        tab.addEventListener('click', () => {
            document.querySelectorAll('.mode-tab').forEach(t => { t.classList.remove('active'); t.setAttribute('aria-selected', 'false'); });
            tab.classList.add('active');
            tab.setAttribute('aria-selected', 'true');
            document.querySelectorAll('.mode-panel').forEach(p => p.style.display = 'none');
            const target = document.getElementById('mode-' + tab.dataset.mode);
            if (target) target.style.display = '';
        });
    });
}

// ── Example Preview ──
function initExampleButton() {
    const btn = document.getElementById('btn-example');
    if (!btn) return;
    btn.addEventListener('click', () => {
        const previewEmpty = document.getElementById('preview-empty');
        const previewResult = document.getElementById('preview-result');
        const previewIframe = document.getElementById('preview-iframe');
        if (previewEmpty) previewEmpty.style.display = 'none';
        if (previewResult) previewResult.style.display = 'flex';
        if (previewIframe) previewIframe.src = '/api/sample-preview?format=pdf';
        notify('success', 'CV de ejemplo cargado — así se ve el formato Harvard');
    });
}

// ── Wizard ──
function initWizard() {
    document.querySelectorAll('[data-wizard-goto]').forEach(btn => {
        btn.addEventListener('click', () => wizardNext(btn.dataset.wizardGoto));
    });
    document.getElementById('btn-add-exp')?.addEventListener('click', addExperience);
    document.getElementById('btn-build')?.addEventListener('click', buildCV);
}

function wizardNext(step) {
    document.querySelectorAll('.wizard-step').forEach(s => s.style.display = 'none');
    const target = document.querySelector(`.wizard-step[data-step="${step}"]`);
    if (target) target.style.display = '';
}

function addExperience() {
    const container = document.getElementById('build-experience-container');
    if (!container) return;
    const card = document.createElement('div');
    card.className = 'exp-card';
    card.innerHTML = `<div class="form-grid">
        <div class="form-group"><label>Empresa</label><input type="text" class="build-exp-empresa"></div>
        <div class="form-group"><label>Cargo</label><input type="text" class="build-exp-cargo"></div>
        <div class="form-group"><label>Fechas</label><input type="text" class="build-exp-fechas"></div>
        <div class="form-group"><label>Ubicación</label><input type="text" class="build-exp-ubicacion"></div>
        <div class="form-group full"><label>Descripción</label><textarea class="build-exp-desc" rows="2"></textarea></div>
        <div class="form-group full"><label>Logros (uno por línea)</label><textarea class="build-exp-logros" rows="2"></textarea></div>
    </div>`;
    container.appendChild(card);
}

// El panel de error general está en «Transformar» y no se ve desde el asistente
function buildError(mensaje) {
    $('#build-error-detail').textContent = mensaje || '';
    $('#build-error').style.display = mensaje ? 'flex' : 'none';
}

async function buildCV() {
    buildError('');
    const data = {
        personal: {
            nombre: document.getElementById('build-nombre')?.value || 'Sin nombre',
            email: document.getElementById('build-email')?.value || '',
            telefono: document.getElementById('build-telefono')?.value || '',
            ubicacion: document.getElementById('build-ubicacion')?.value || '',
            linkedin: document.getElementById('build-linkedin')?.value || '',
            github: document.getElementById('build-github')?.value || '',
            web: '',
            idioma_cv: 'es',
        },
        resumen: document.getElementById('build-resumen')?.value || '',
        experiencia: [],
        educacion: [{
            institucion: document.getElementById('build-edu-inst')?.value || '',
            titulo: document.getElementById('build-edu-titulo')?.value || '',
            campo: '',
            fechas: document.getElementById('build-edu-fechas')?.value || '',
            notas: '',
        }],
        habilidades: (document.getElementById('build-skills')?.value || '').split(',').map(s => s.trim()).filter(Boolean),
        idiomas: (document.getElementById('build-idiomas')?.value || '').split(',').map(s => s.trim()).filter(Boolean),
        certificaciones: (document.getElementById('build-certs')?.value || '').split('\n').map(s => s.trim()).filter(Boolean),
        proyectos: [],
    };

    // Recoger experiencia
    document.querySelectorAll('#build-experience-container .exp-card').forEach(card => {
        data.experiencia.push({
            empresa: card.querySelector('.build-exp-empresa')?.value || '',
            cargo: card.querySelector('.build-exp-cargo')?.value || '',
            fechas: card.querySelector('.build-exp-fechas')?.value || '',
            ubicacion: card.querySelector('.build-exp-ubicacion')?.value || '',
            descripcion: card.querySelector('.build-exp-desc')?.value || '',
            logros: (card.querySelector('.build-exp-logros')?.value || '').split('\n').map(s => s.trim()).filter(Boolean),
        });
    });

    try {
        const resp = await fetch('/api/build', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ ...data, output_format: STATE.format }),
        });
        if (!resp.ok) throw new Error('Error al generar CV');
        const blob = await resp.blob();
        const url = URL.createObjectURL(blob);

        // Mostrar preview
        const previewEmpty = document.getElementById('preview-empty');
        const previewResult = document.getElementById('preview-result');
        const previewIframe = document.getElementById('preview-iframe');
        if (previewEmpty) previewEmpty.style.display = 'none';
        if (previewResult) previewResult.style.display = 'flex';
        if (previewIframe && STATE.format === 'pdf') previewIframe.src = url;

        // Download
        const a = document.createElement('a');
        a.href = url;
        a.download = `CV_Harvard_${data.personal.nombre}.${STATE.format}`;
        a.click();
        notify('success', '¡CV creado desde cero con éxito!');
    } catch (err) {
        // fetch lanza TypeError si no hay conexión, con un texto en inglés del navegador
        buildError(err instanceof TypeError ? 'No se ha podido conectar con el servidor. Inténtalo de nuevo.' : err.message);
    }
}

// ── LinkedIn ──
const LI_CAMPOS = {
    personal: [
        ['nombre', 'Nombre completo *'], ['email', 'Email'], ['telefono', 'Teléfono'],
        ['ubicacion', 'Ubicación'], ['linkedin', 'LinkedIn'], ['github', 'GitHub'], ['web', 'Web'],
        ['resumen', 'Resumen profesional', 5],
    ],
    experiencia: [
        ['empresa', 'Empresa'], ['cargo', 'Cargo'], ['fechas', 'Fechas'], ['ubicacion', 'Ubicación'],
        ['descripcion', 'Descripción', 3], ['logros', 'Logros (uno por línea)', 3],
    ],
    educacion: [
        ['institucion', 'Institución'], ['titulo', 'Título'], ['campo', 'Especialidad'], ['fechas', 'Fechas'],
        ['notas', 'Notas', 2],
    ],
    proyectos: [['nombre', 'Nombre'], ['descripcion', 'Descripción', 2]],
    listas: [
        ['habilidades', 'Habilidades (una por línea)', 6], ['idiomas', 'Idiomas (uno por línea)', 3],
        ['certificaciones', 'Certificaciones (una por línea)', 3],
    ],
};
let liIds = 0;

const liTexto = (v) => Array.isArray(v) ? v.join('\n') : (v == null ? '' : String(v));
const liLineas = (s) => s.split('\n').map(l => l.trim()).filter(Boolean);

// Los datos importados se asignan con .value/.textContent, nunca como HTML
function liPintarCampos(contenedor, campos, datos) {
    campos.forEach(([clave, etiqueta, filas]) => {
        const grupo = document.createElement('div');
        grupo.className = 'form-group' + (filas ? ' full' : '');
        const label = document.createElement('label');
        const control = document.createElement(filas ? 'textarea' : 'input');
        control.id = label.htmlFor = `li-campo-${++liIds}`;
        label.textContent = etiqueta;
        if (filas) control.rows = filas; else control.type = 'text';
        control.dataset.campo = clave;
        control.value = liTexto(datos[clave]);
        grupo.append(label, control);
        contenedor.appendChild(grupo);
    });
}

function liLeerCampos(contenedor) {
    const datos = {};
    contenedor.querySelectorAll('[data-campo]').forEach(c => { datos[c.dataset.campo] = c.value.trim(); });
    return datos;
}

function liAnadirTarjeta(seccion, datos) {
    const tarjeta = document.createElement('div');
    tarjeta.className = 'exp-card';
    const rejilla = document.createElement('div');
    rejilla.className = 'form-grid';
    liPintarCampos(rejilla, LI_CAMPOS[seccion], datos);
    const quitar = document.createElement('button');
    quitar.type = 'button';
    quitar.className = 'li-remove';
    quitar.textContent = 'Quitar';
    quitar.setAttribute('aria-label', `Quitar ${datos.empresa || datos.institucion || datos.nombre || 'esta entrada'}`);
    quitar.addEventListener('click', () => tarjeta.remove());
    tarjeta.append(rejilla, quitar);
    $(`#li-${seccion}`).appendChild(tarjeta);
    return tarjeta;
}

function liMostrarRevision(cv, avisos) {
    ['personal', 'experiencia', 'educacion', 'proyectos', 'listas'].forEach(s => $(`#li-${s}`).replaceChildren());
    liPintarCampos($('#li-personal'), LI_CAMPOS.personal, { ...cv.personal, resumen: cv.resumen });
    liPintarCampos($('#li-listas'), LI_CAMPOS.listas, cv);
    ['experiencia', 'educacion', 'proyectos'].forEach(seccion => {
        (cv[seccion] || []).forEach(e => liAnadirTarjeta(seccion, typeof e === 'string' ? { nombre: e } : e));
    });

    const lista = $('#li-avisos');
    lista.replaceChildren(...avisos.map(texto => {
        const li = document.createElement('li');
        li.textContent = texto;
        return li;
    }));
    lista.style.display = avisos.length ? '' : 'none';
    $('#li-upload').style.display = 'none';
    $('#li-review').style.display = '';
}

function liRecogerCV() {
    const { resumen, ...personal } = liLeerCampos($('#li-personal'));
    const listas = liLeerCampos($('#li-listas'));
    const tarjetas = (seccion) => [...$(`#li-${seccion}`).children]
        .map(liLeerCampos)
        .filter(datos => Object.values(datos).some(Boolean));
    return {
        personal: { ...personal, idioma_cv: 'es' },
        resumen,
        experiencia: tarjetas('experiencia').map(e => ({ ...e, logros: liLineas(e.logros) })),
        educacion: tarjetas('educacion'),
        habilidades: liLineas(listas.habilidades),
        idiomas: liLineas(listas.idiomas),
        certificaciones: liLineas(listas.certificaciones),
        proyectos: tarjetas('proyectos'),
    };
}

function liError(mensaje) {
    $('#li-error-detail').textContent = mensaje || '';
    $('#li-error').style.display = mensaje ? 'flex' : 'none';
}

async function liPedir(boton, url, opciones) {
    const contenido = [...boton.childNodes];
    boton.disabled = true;
    boton.innerHTML = '<span class="spinner-sm"></span> Procesando...';
    liError('');
    try {
        const resp = await fetch(url, opciones);
        if (!resp.ok) {
            const err = await resp.json().catch(() => ({}));
            throw new Error(typeof err.detail === 'string' ? err.detail : 'Error del servidor. Inténtalo de nuevo.');
        }
        return resp;
    } finally {
        boton.replaceChildren(...contenido);
        boton.disabled = false;
    }
}

function initLinkedIn() {
    const archivo = $('#li-file');
    const btnImportar = $('#li-import');

    archivo.addEventListener('change', () => {
        liError('');
        btnImportar.disabled = !archivo.files.length;
    });

    btnImportar.addEventListener('click', async () => {
        const datos = new FormData();
        datos.append('file', archivo.files[0]);
        datos.append('provider', $('#li-provider').value);
        try {
            const resp = await liPedir(btnImportar, '/api/import/linkedin', { method: 'POST', body: datos });
            const { cv, avisos } = await resp.json();
            liMostrarRevision(cv, avisos);
        } catch (err) {
            liError(err.message);
        }
    });

    $$('[data-li-add]').forEach(btn => btn.addEventListener('click', () => {
        liAnadirTarjeta(btn.dataset.liAdd, {}).querySelector('input').focus();
    }));

    $('#li-back').addEventListener('click', () => {
        archivo.value = '';
        btnImportar.disabled = true;
        liError('');
        $('#li-review').style.display = 'none';
        $('#li-upload').style.display = '';
    });

    $('#li-format').addEventListener('change', (e) => { $('#li-template').disabled = e.target.value !== 'pdf'; });

    $('#li-review').addEventListener('submit', async (e) => {
        e.preventDefault();
        const cv = liRecogerCV();
        if (!cv.personal.nombre) {
            liError('Escribe el nombre completo.');
            $('#li-personal input').focus();
            return;
        }
        const formato = $('#li-format').value;
        try {
            const resp = await liPedir($('#li-generate'), '/api/build', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ ...cv, output_format: formato, template: $('#li-template').value }),
            });
            const blob = await resp.blob();
            const filename = `CV_${cv.personal.nombre.replace(/[\\/:*?"<>|\s]+/g, '_')}.${formato}`;
            STATE.jobId = null;
            STATE.localResult = { blob, filename };
            if (formato === 'pdf') {
                DOM.previewEmpty.style.display = 'none';
                DOM.previewResult.style.display = 'flex';
                DOM.previewIframe.src = URL.createObjectURL(blob);
                DOM.previewProviderBadge.textContent = 'LinkedIn';
                DOM.previewTime.textContent = new Date().toLocaleTimeString('es-ES', { hour: '2-digit', minute: '2-digit' });
                switchToView('preview');
                // El formulario es largo: sin esto la vista previa queda fuera de pantalla
                $('.panel-output').scrollIntoView({ behavior: 'smooth', block: 'start' });
            }
            downloadBlob(blob, filename);
            notify('success', 'CV generado y descargado');
        } catch (err) {
            liError(err.message);
        }
    });
}

function downloadBlob(blob, filename) {
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = filename;
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}

// ── Enhance ──
function initEnhance() {
    const btn = document.getElementById('btn-enhance');
    if (!btn) return;
    btn.addEventListener('click', async () => {
        const text = document.getElementById('enhance-text')?.value?.trim();
        if (!text) { notify('error', 'Pega el texto de tu CV primero'); return; }
        btn.disabled = true;
        btn.innerHTML = '<span class="spinner-sm"></span> Analizando...';

        try {
            const formData = new FormData();
            formData.append('text', text);
            formData.append('provider', STATE.provider);

            const resp = await fetch('/api/enhance', { method: 'POST', body: formData });
            const data = await resp.json();
            const resultDiv = document.getElementById('enhance-result');
            if (!resultDiv) return;

            if (data.success && data.feedback) {
                const fb = data.feedback;
                resultDiv.style.display = 'block';
                resultDiv.innerHTML = `
                    <div class="enhance-card">
                        <h4>📊 Puntuación: <span class="score">${fb.puntuacion || '?'}/10</span></h4>
                    </div>
                    <div class="enhance-card">
                        <h4>✅ Fortalezas</h4>
                        <ul>${(fb.fortalezas || []).map(f => `<li>${f}</li>`).join('')}</ul>
                    </div>
                    <div class="enhance-card">
                        <h4>🔧 Áreas de mejora</h4>
                        <ul>${(fb.mejoras || []).map(m => `<li>${m}</li>`).join('')}</ul>
                    </div>
                    ${fb.verbos_sugeridos ? `
                    <div class="enhance-card">
                        <h4>💪 Verbos más impactantes</h4>
                        <p style="font-size:0.78rem;">${(fb.verbos_sugeridos.original || []).map((v,i) => `<del style="color:var(--danger)">${v}</del> → <strong style="color:var(--success)">${(fb.verbos_sugeridos.sugerido || [])[i] || ''}</strong>`).join(' · ')}</p>
                    </div>` : ''}
                    ${fb.keywords_ats ? `
                    <div class="enhance-card">
                        <h4>🤖 Keywords ATS faltantes</h4>
                        <p style="font-size:0.78rem;">${fb.keywords_ats.map(k => `<code style="background:var(--accent-subtle);padding:0.1rem 0.4rem;border-radius:3px;">${k}</code>`).join(' ')}</p>
                    </div>` : ''}
                    ${fb.resumen_mejorado ? `
                    <div class="enhance-card">
                        <h4>✨ Resumen mejorado</h4>
                        <p style="font-size:0.82rem;">${fb.resumen_mejorado}</p>
                    </div>` : ''}
                    ${fb.notas ? `
                    <div class="enhance-card">
                        <h4>💡 Consejo</h4>
                        <p style="font-size:0.82rem;">${fb.notas}</p>
                    </div>` : ''}
                `;
            } else {
                resultDiv.style.display = 'block';
                resultDiv.innerHTML = `<div class="error-panel"><p>${data.error || 'Error desconocido'}</p></div>`;
            }
        } catch (err) {
            const resultDiv = document.getElementById('enhance-result');
            if (resultDiv) { resultDiv.style.display = 'block'; resultDiv.innerHTML = `<div class="error-panel"><p>${err.message}</p></div>`; }
        } finally {
            btn.disabled = false;
            btn.innerHTML = '<i class="bi bi-stars"></i> Analizar y Mejorar';
        }
    });
}

document.addEventListener('DOMContentLoaded', init);
})();
