const taskTimers = {};

function showError(msg) {
    const el = document.getElementById('errorMsg');
    el.textContent = msg;
    el.style.display = 'block';
    setTimeout(() => { el.style.display = 'none'; }, 5000);
}

function formatBytes(bytes) {
    if (bytes === 0) return '0 B';
    const k = 1024;
    const sizes = ['B', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(1)) + ' ' + sizes[i];
}

function formatDuration(seconds) {
    if (!seconds) return '';
    const m = Math.floor(seconds / 60);
    const s = Math.floor(seconds % 60);
    return m + ':' + String(s).padStart(2, '0');
}

async function startDownload() {
    const input = document.getElementById('urlInput');
    const btn = document.getElementById('downloadBtn');
    const url = input.value.trim();

    if (!url) {
        showError('请输入视频链接');
        input.focus();
        return;
    }

    btn.disabled = true;
    btn.innerHTML = '<span class="spinner"></span> <span>解析中...</span>';

    try {
        const res = await fetch('/api/parse', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ url })
        });

        const data = await res.json();

        if (!res.ok) {
            showError(data.error || '解析失败');
            return;
        }

        input.value = '';
        addTaskCard(data.task_id);
        pollStatus(data.task_id);

    } catch (e) {
        showError('网络错误，请重试');
    } finally {
        btn.disabled = false;
        btn.innerHTML = '<span class="btn-icon">⬇️</span><span class="btn-text">解析下载</span>';
    }
}

function addTaskCard(taskId) {
    const list = document.getElementById('taskList');
    const card = document.createElement('div');
    card.className = 'task-card';
    card.id = 'task-' + taskId;
    card.innerHTML = `
        <div class="task-header">
            <div class="task-platform">⏳</div>
            <div class="task-info">
                <div class="task-title">正在解析视频信息...</div>
                <div class="task-meta">
                    <span class="task-status status-pending">等待中</span>
                </div>
            </div>
        </div>
        <div class="progress-section">
            <div class="progress-bar">
                <div class="progress-fill" style="width: 0%"></div>
            </div>
            <div class="progress-info">
                <span>准备下载...</span>
                <span>0%</span>
            </div>
        </div>
    `;
    list.insertBefore(card, list.firstChild);
}

function updateTaskCard(taskId, data) {
    const card = document.getElementById('task-' + taskId);
    if (!card) return;

    let html = '<div class="task-header">';
    html += `<div class="task-platform">${data.platform_icon || '📥'}</div>`;
    html += '<div class="task-info">';
    html += `<div class="task-title">${data.title || '正在解析...'}</div>`;
    html += '<div class="task-meta">';

    if (data.platform_name) {
        html += `<span>${data.platform_name}</span>`;
    }

    if (data.status === 'pending') {
        html += '<span class="task-status status-pending">等待中</span>';
    } else if (data.status === 'downloading') {
        html += '<span class="task-status status-downloading"><span class="spinner"></span> 下载中</span>';
    } else if (data.status === 'completed') {
        html += '<span class="task-status status-completed">✓ 完成</span>';
    } else if (data.status === 'error') {
        html += '<span class="task-status status-error">✕ 失败</span>';
    }

    html += '</div></div></div>';

    if (data.status === 'downloading' || data.status === 'pending') {
        html += `
            <div class="progress-section">
                <div class="progress-bar">
                    <div class="progress-fill" style="width: ${data.progress}%"></div>
                </div>
                <div class="progress-info">
                    <span>${data.speed || '准备下载...'} ${data.eta ? '· 剩余 ' + data.eta : ''}</span>
                    <span>${data.progress}%</span>
                </div>
            </div>
        `;
    }

    if (data.status === 'completed') {
        if (data.thumbnail) {
            html += `
                <div class="task-details">
                    <img class="task-thumbnail" src="${data.thumbnail}" alt="thumbnail" onerror="this.style.display='none'">
                    <div class="task-detail-info">
                        ${data.uploader ? '<div>作者: ' + data.uploader + '</div>' : ''}
                        ${data.duration ? '<div>时长: ' + formatDuration(data.duration) + '</div>' : ''}
                        ${data.filesize ? '<div>大小: ' + formatBytes(data.filesize) + '</div>' : ''}
                    </div>
                </div>
            `;
        }
        html += `
            <div class="download-btn-wrapper">
                <a class="btn-download-file" href="/api/download/${taskId}" download>
                    <span>💾</span>
                    <span>保存到本地</span>
                </a>
            </div>
        `;
    }

    if (data.status === 'error') {
        html += `<div class="task-error">❌ ${data.error || '下载失败，请检查链接是否正确'}</div>`;
    }

    card.innerHTML = html;
}

function pollStatus(taskId) {
    if (taskTimers[taskId]) {
        clearInterval(taskTimers[taskId]);
    }

    taskTimers[taskId] = setInterval(async () => {
        try {
            const res = await fetch('/api/status/' + taskId);
            const data = await res.json();
            updateTaskCard(taskId, data);

            if (data.status === 'completed' || data.status === 'error') {
                clearInterval(taskTimers[taskId]);
                delete taskTimers[taskId];
            }
        } catch (e) {
            // retry on next interval
        }
    }, 800);
}

document.getElementById('urlInput').addEventListener('keydown', function(e) {
    if (e.key === 'Enter' && !e.shiftKey) {
        e.preventDefault();
        startDownload();
    }
});

document.getElementById('urlInput').addEventListener('paste', function() {
    setTimeout(() => {
        const val = this.value.trim();
        if (val && (val.includes('http://') || val.includes('https://'))) {
            // auto-trigger after a brief delay
            setTimeout(() => startDownload(), 500);
        }
    }, 100);
});
