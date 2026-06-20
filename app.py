import os
import re
import json
import uuid
import threading
import time
from flask import Flask, render_template, request, jsonify, send_file, after_this_request
import yt_dlp

app = Flask(__name__)

DOWNLOAD_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'downloads')
os.makedirs(DOWNLOAD_DIR, exist_ok=True)

tasks = {}

SUPPORTED_SITES = {
    'douyin': {
        'name': '抖音',
        'patterns': [r'douyin\.com', r'iesdouyin\.com'],
        'icon': '🎵'
    },
    'bilibili': {
        'name': '哔哩哔哩',
        'patterns': [r'bilibili\.com', r'b23\.tv'],
        'icon': '📺'
    },
    'tiktok': {
        'name': 'TikTok',
        'patterns': [r'tiktok\.com'],
        'icon': '🎶'
    },
    'youtube': {
        'name': 'YouTube',
        'patterns': [r'youtube\.com', r'youtu\.be'],
        'icon': '▶️'
    },
    'weibo': {
        'name': '微博',
        'patterns': [r'weibo\.com', r'weibo\.cn'],
        'icon': '📱'
    },
    'xiaohongshu': {
        'name': '小红书',
        'patterns': [r'xiaohongshu\.com', r'xhslink\.com'],
        'icon': '📕'
    },
    'kuaishou': {
        'name': '快手',
        'patterns': [r'kuaishou\.com', r'chenzhongtech\.com'],
        'icon': '🎬'
    },
    'twitter': {
        'name': 'X/Twitter',
        'patterns': [r'twitter\.com', r'x\.com'],
        'icon': '🐦'
    },
    'instagram': {
        'name': 'Instagram',
        'patterns': [r'instagram\.com'],
        'icon': '📷'
    },
    'other': {
        'name': '其他平台',
        'patterns': [],
        'icon': '🌐'
    }
}


def detect_platform(url):
    for key, info in SUPPORTED_SITES.items():
        for pattern in info['patterns']:
            if re.search(pattern, url):
                return key, info
    return 'other', SUPPORTED_SITES['other']


def extract_url(text):
    url_pattern = r'https?://[^\s<>"{}|\\^`\[\]]*'
    urls = re.findall(url_pattern, text)
    return urls[0] if urls else text.strip()


def cleanup_file(filepath, delay=300):
    def _cleanup():
        time.sleep(delay)
        if os.path.exists(filepath):
            os.remove(filepath)
    threading.Thread(target=_cleanup, daemon=True).start()


def do_download(task_id, url):
    task = tasks[task_id]
    task['status'] = 'downloading'
    task['progress'] = 0

    def progress_hook(d):
        if d['status'] == 'downloading':
            total = d.get('total_bytes') or d.get('total_bytes_estimate', 0)
            downloaded = d.get('downloaded_bytes', 0)
            if total > 0:
                task['progress'] = int(downloaded / total * 100)
            task['speed'] = d.get('_speed_str', '')
            task['eta'] = d.get('_eta_str', '')
        elif d['status'] == 'finished':
            task['progress'] = 100

    output_template = os.path.join(DOWNLOAD_DIR, f'{task_id}_%(title)s.%(ext)s')

    ydl_opts = {
        'outtmpl': output_template,
        'progress_hooks': [progress_hook],
        'noplaylist': True,
        'merge_output_format': 'mp4',
        'quiet': True,
        'no_warnings': True,
        'socket_timeout': 30,
        'retries': 3,
        'http_headers': {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        },
    }

    platform, _ = detect_platform(url)

    if platform == 'bilibili':
        ydl_opts['http_headers']['Referer'] = 'https://www.bilibili.com'

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            task['title'] = info.get('title', '未知标题')
            task['thumbnail'] = info.get('thumbnail', '')
            task['duration'] = info.get('duration', 0)
            task['uploader'] = info.get('uploader', '未知')

            ydl.download([url])

        for f in os.listdir(DOWNLOAD_DIR):
            if f.startswith(task_id):
                task['filepath'] = os.path.join(DOWNLOAD_DIR, f)
                task['filename'] = f[len(task_id) + 1:]
                task['filesize'] = os.path.getsize(task['filepath'])
                break

        task['status'] = 'completed'
        task['progress'] = 100

        if task.get('filepath'):
            cleanup_file(task['filepath'], delay=600)

    except Exception as e:
        task['status'] = 'error'
        task['error'] = str(e)


@app.route('/')
def index():
    return render_template('index.html', sites=SUPPORTED_SITES)


@app.route('/api/parse', methods=['POST'])
def parse_video():
    data = request.get_json()
    text = data.get('url', '').strip()
    if not text:
        return jsonify({'error': '请输入视频链接'}), 400

    url = extract_url(text)
    if not url.startswith('http'):
        return jsonify({'error': '无法识别有效链接'}), 400

    platform, platform_info = detect_platform(url)

    task_id = str(uuid.uuid4())[:8]
    tasks[task_id] = {
        'id': task_id,
        'url': url,
        'platform': platform,
        'platform_name': platform_info['name'],
        'platform_icon': platform_info['icon'],
        'status': 'pending',
        'progress': 0,
        'title': '',
        'thumbnail': '',
        'speed': '',
        'eta': '',
        'error': '',
    }

    thread = threading.Thread(target=do_download, args=(task_id, url))
    thread.daemon = True
    thread.start()

    return jsonify({'task_id': task_id, 'platform': platform, 'platform_name': platform_info['name']})


@app.route('/api/status/<task_id>')
def task_status(task_id):
    task = tasks.get(task_id)
    if not task:
        return jsonify({'error': '任务不存在'}), 404
    return jsonify({
        'id': task['id'],
        'status': task['status'],
        'progress': task['progress'],
        'title': task.get('title', ''),
        'thumbnail': task.get('thumbnail', ''),
        'duration': task.get('duration', 0),
        'uploader': task.get('uploader', ''),
        'speed': task.get('speed', ''),
        'eta': task.get('eta', ''),
        'error': task.get('error', ''),
        'filename': task.get('filename', ''),
        'filesize': task.get('filesize', 0),
        'platform': task.get('platform', ''),
        'platform_name': task.get('platform_name', ''),
        'platform_icon': task.get('platform_icon', ''),
    })


@app.route('/api/download/<task_id>')
def download_file(task_id):
    task = tasks.get(task_id)
    if not task or task['status'] != 'completed':
        return jsonify({'error': '文件不可用'}), 404

    filepath = task.get('filepath')
    if not filepath or not os.path.exists(filepath):
        return jsonify({'error': '文件已过期，请重新下载'}), 404

    return send_file(
        filepath,
        as_attachment=True,
        download_name=task.get('filename', 'video.mp4')
    )


@app.route('/api/supported')
def supported_sites():
    sites = []
    for key, info in SUPPORTED_SITES.items():
        if key != 'other':
            sites.append({
                'id': key,
                'name': info['name'],
                'icon': info['icon']
            })
    return jsonify(sites)


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=os.environ.get('DEBUG', 'false').lower() == 'true')
