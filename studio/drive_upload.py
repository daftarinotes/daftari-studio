"""Upload a finished video to Google Drive.

    python studio/drive_upload.py video.mp4

Uses three GitHub secrets (Soaad types them in; they are never printed):
GDRIVE_CLIENT_ID, GDRIVE_CLIENT_SECRET, GDRIVE_REFRESH_TOKEN.

The key only allows "drive.file": the studio can see and change only the
files and folders it made itself, nothing else in the Drive. Videos go into
a folder it makes called "Daftari Studio". You can move that folder
anywhere in your Drive (for example into YouTube) and it keeps working.
"""
import os, sys, json
from pathlib import Path
import requests

FOLDER = os.environ.get('GDRIVE_FOLDER_NAME', 'Daftari Studio')
CHUNK = 64 * 1024 * 1024


def token():
    r = requests.post('https://oauth2.googleapis.com/token', data={
        'client_id': os.environ['GDRIVE_CLIENT_ID'],
        'client_secret': os.environ['GDRIVE_CLIENT_SECRET'],
        'refresh_token': os.environ['GDRIVE_REFRESH_TOKEN'],
        'grant_type': 'refresh_token'}, timeout=60)
    if r.status_code != 200:
        sys.exit(f'Google refused the key ({r.status_code}): {r.json().get("error_description", r.json().get("error"))}')
    return r.json()['access_token']


def folder_id(h):
    q = f"name = '{FOLDER}' and mimeType = 'application/vnd.google-apps.folder' and trashed = false"
    r = requests.get('https://www.googleapis.com/drive/v3/files', headers=h,
                     params={'q': q, 'fields': 'files(id)', 'spaces': 'drive'}, timeout=60)
    r.raise_for_status()
    if r.json()['files']:
        return r.json()['files'][0]['id']
    r = requests.post('https://www.googleapis.com/drive/v3/files', headers=h, timeout=60,
                      json={'name': FOLDER, 'mimeType': 'application/vnd.google-apps.folder'})
    r.raise_for_status()
    return r.json()['id']


class DriveFull(Exception):
    pass


def upload(path):
    path = Path(path)
    h = {'Authorization': 'Bearer ' + token()}
    meta = {'name': path.name, 'parents': [folder_id(h)]}
    size = path.stat().st_size
    r = requests.post('https://www.googleapis.com/upload/drive/v3/files?uploadType=resumable&fields=id,webViewLink',
                      headers={**h, 'Content-Type': 'application/json; charset=UTF-8',
                               'X-Upload-Content-Type': 'video/mp4', 'X-Upload-Content-Length': str(size)},
                      data=json.dumps(meta), timeout=60)
    if r.status_code == 403 and 'storageQuotaExceeded' in r.text:
        gb = size / 1e9
        raise DriveFull(f'Your Google Drive is full, so the video ({gb:.1f} GB) could not be saved. '
                        'Delete old videos in Drive (and empty the Drive bin), then press Build again.')
    r.raise_for_status()
    url = r.headers['Location']
    with open(path, 'rb') as f:
        start = 0
        while start < size:
            chunk = f.read(CHUNK)
            end = start + len(chunk) - 1
            for attempt in range(5):
                try:
                    r = requests.put(url, data=chunk, timeout=600,
                                     headers={'Content-Range': f'bytes {start}-{end}/{size}'})
                    if r.status_code in (200, 201, 308):
                        break
                except requests.RequestException:
                    pass
            else:
                sys.exit(f'upload stopped at {start} bytes')
            start = end + 1
            print(f'  {start * 100 // size}%', flush=True)
    info = r.json()
    print(f'saved to Drive: {FOLDER}/{path.name}\n{info.get("webViewLink", "")}')
    return {'state': 'done', 'where': 'drive', 'folder': FOLDER, 'file': path.name,
            'link': info.get('webViewLink', ''), 'size': size}


if __name__ == '__main__':
    out = Path(sys.argv[sys.argv.index('--json') + 1]) if '--json' in sys.argv else None
    try:
        res = upload(sys.argv[1])
    except DriveFull as e:
        print(e)
        if out:
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(json.dumps({'state': 'failed', 'why': str(e)}))
        sys.exit(1)
    if out:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(res))
