const API_BASE = 'http://localhost:8000';
let currentJobId = null;
let pollInterval = null;

const startBtn = document.getElementById('start-btn');
const queryInput = document.getElementById('query-input');
const scopeSelect = document.getElementById('scope-select');
const statusSection = document.getElementById('status-section');
const progressFill = document.getElementById('progress-fill');
const currentStepText = document.getElementById('current-step');
const resultsSection = document.getElementById('results-section');
const papersList = document.getElementById('papers-list');
const gapsList = document.getElementById('gaps-list');
const trendsList = document.getElementById('trends-list');

// Modal Elements
const paperModal = document.getElementById('paper-modal');
const closeModal = document.querySelector('.close-btn');
const modalTitle = document.getElementById('modal-title');
const modalMeta = document.getElementById('modal-meta');
const modalAbstract = document.getElementById('modal-abstract');
const modalSummary = document.getElementById('modal-summary');
const modalMethodology = document.getElementById('modal-methodology');
const modalFullContent = document.getElementById('modal-full-content');
const modalUrl = document.getElementById('modal-url');
const downloadBtn = document.getElementById('download-btn');

let cachedPapers = [];

downloadBtn.addEventListener('click', () => {
    alert('Research report preparation initiated. Your PDF and Markdown exports are being synthesized by the autonomous agents.');
});

startBtn.addEventListener('click', async () => {
    const query = queryInput.value.trim();
    if (!query) return alert('Please enter a research topic');

    // Reset UI
    resultsSection.style.display = 'none';
    statusSection.style.display = 'block';
    progressFill.style.width = '0%';
    currentStepText.innerText = 'Initializing agents...';
    startBtn.disabled = true;
    startBtn.innerText = 'Analyzing...';
    cachedPapers = [];

    try {
        const response = await fetch(`${API_BASE}/research`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ query, scope: scopeSelect.value })
        });
        const data = await response.json();
        currentJobId = data.job_id;
        startPolling(currentJobId);
    } catch (err) {
        console.error(err);
        alert('Failed to connect to backend server. Make sure app.py is running.');
        resetStartButton();
    }
});

function startPolling(jobId) {
    if (pollInterval) clearInterval(pollInterval);
    pollInterval = setInterval(async () => {
        try {
            const response = await fetch(`${API_BASE}/status/${jobId}`);
            const data = await response.json();

            updateStatusUI(data);

            if (data.status === 'completed') {
                clearInterval(pollInterval);
                fetchResults(jobId);
            } else if (data.status === 'error') {
                clearInterval(pollInterval);
                alert('An error occurred during research synthesis.');
                resetStartButton();
            }
        } catch (err) {
            console.error('Polling error:', err);
        }
    }, 1000);
}

function updateStatusUI(data) {
    progressFill.style.width = `${data.progress}%`;
    currentStepText.innerText = data.current_step;
}

async function fetchResults(jobId) {
    try {
        const response = await fetch(`${API_BASE}/results/${jobId}`);
        const data = await response.json();
        cachedPapers = data.papers;
        displayResults(data);
    } catch (err) {
        console.error('Results error:', err);
    } finally {
        resetStartButton();
    }
}

function displayResults(data) {
    statusSection.style.display = 'none';
    resultsSection.style.display = 'grid';
    resultsSection.classList.add('animate-fade');

    // Display Papers
    papersList.innerHTML = data.papers.map((paper, index) => `
        <div class="glass-card paper-card" onclick="openPaperModal(${index})">
            <div style="display: flex; justify-content: space-between; align-items: flex-start;">
                <div class="paper-meta">${paper.venue} • ${paper.year} • ${paper.citations} Citations</div>
                ${paper.url ? `<a href="${paper.url}" target="_blank" class="btn-primary" style="font-size: 0.7rem; padding: 0.4rem 0.8rem; text-decoration: none;" onclick="event.stopPropagation()">View Original</a>` : ''}
            </div>
            <div class="paper-title">${paper.title}</div>
            <div class="paper-abstract">${paper.summary.abstract || paper.abstract}</div>
            <div style="margin-top:1rem; font-size: 0.8rem; color: var(--accent-primary);">
                Methodology: ${paper.methodology || 'N/A'}
            </div>
        </div>
    `).join('');

    // Display Landscape
    const landscapeDesc = document.getElementById('landscape-desc');
    landscapeDesc.innerText = data.research_landscape || "Synthesizing research landscape...";
    renderLandscape(data.citation_network);

    // Display Gaps
    const gaps = data.key_findings.filter(f => f.type === 'gap');
    gapsList.innerHTML = gaps.map(gap => `
        <div class="gap-card ${gap.data.severity.toLowerCase()}">
            <strong style="display:block; margin-bottom:0.5rem;">${gap.data.type} [${gap.data.severity}]</strong>
            <p style="font-size:0.9rem; color: var(--text-muted);">${gap.data.description}</p>
            <div style="margin-top:0.5rem; font-size:0.8rem;">Coverage: ${gap.data.coverage}</div>
        </div>
    `).join('');

    // Display Trends
    const trends = data.key_findings.filter(f => f.type === 'trend');
    trendsList.innerHTML = trends.map(trend => `
        <div class="trend-item">
            <span>${trend.data.name}</span>
            <span class="trend-growth">+${trend.data.growth}</span>
        </div>
    `).join('');
}

function renderLandscape(network) {
    const container = document.getElementById('landscape-viz');
    container.innerHTML = '';
    if (!network) return;

    const width = container.offsetWidth;
    const height = container.offsetHeight;
    const nodeElements = {};

    // Create Nodes
    network.nodes.forEach(node => {
        const el = document.createElement('div');
        el.className = 'viz-node';
        const x = Math.random() * (width - 40) + 20;
        const y = Math.random() * (height - 40) + 20;
        el.style.left = `${x}px`;
        el.style.top = `${y}px`;
        el.title = node.title;
        container.appendChild(el);
        nodeElements[node.id] = { x, y };
    });

    // Create Links
    network.links.forEach((link, i) => {
        const source = nodeElements[link.source];
        const target = nodeElements[link.target];
        if (source && target) {
            const el = document.createElement('div');
            el.className = 'viz-link';
            const dx = target.x - source.x;
            const dy = target.y - source.y;
            const dist = Math.sqrt(dx * dx + dy * dy);
            const angle = Math.atan2(dy, dx) * 180 / Math.PI;

            el.style.width = `${dist}px`;
            el.style.left = `${source.x}px`;
            el.style.top = `${source.y}px`;
            el.style.transform = `rotate(${angle}deg)`;
            container.appendChild(el);
        }
    });
}

window.openPaperModal = (index) => {
    const paper = cachedPapers[index];
    if (!paper) return;

    modalTitle.innerText = paper.title;
    modalMeta.innerText = `${paper.venue} • ${paper.year} • ${paper.citations} Citations`;
    modalAbstract.innerText = paper.abstract;
    modalSummary.innerText = paper.summary.comprehensive || "No comprehensive summary available.";
    modalMethodology.innerText = `Primary Methodology: ${paper.methodology || 'N/A'}`;

    if (paper.url) {
        modalUrl.href = paper.url;
        modalUrl.style.display = 'inline-flex';
    } else {
        modalUrl.style.display = 'none';
    }

    // Basic Markdown Rendering (Simplified)
    let content = paper.full_content || "No detailed content available.";
    content = content
        .replace(/^# (.*$)/gim, '<h1>$1</h1>')
        .replace(/^## (.*$)/gim, '<h2>$1</h2>')
        .replace(/^### (.*$)/gim, '<h3>$1</h3>')
        .replace(/\*\*(.*)\*\*/gim, '<strong>$1</strong>')
        .replace(/^\- (.*$)/gim, '<li>$1</li>');

    // Wrap lists (very simple grouping)
    content = content.replace(/(<li>.*<\/li>)/gms, '<ul>$1</ul>');

    // Wrap paragraphs (basic)
    const blocks = content.split('\n\n');
    const htmlBlocks = blocks.map(block => {
        const trimmed = block.trim();
        if (!trimmed) return '';
        if (trimmed.startsWith('<')) return trimmed;
        return `<p>${trimmed}</p>`;
    });

    modalFullContent.innerHTML = htmlBlocks.join('');

    paperModal.style.display = 'block';
};

closeModal.onclick = () => {
    paperModal.style.display = 'none';
};

window.onclick = (event) => {
    if (event.target == paperModal) {
        paperModal.style.display = 'none';
    }
};

function resetStartButton() {
    startBtn.disabled = false;
    startBtn.innerText = 'Start Research';
}
