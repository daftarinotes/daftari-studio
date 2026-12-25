"""How much room is left in the Google Drive the studio uploads to (prints sizes only, never the key).

    python studio/drive_space.py
"""
import sys
import requests
from drive_upload import token, folder_id


def gb(n):
    return f'{int(n) / 1024 ** 3:.1f} GB'


h = {'Authorization': 'Bearer ' + token()}
r = requests.get('https://www.googleapis.com/drive/v3/about', headers=h, params={'fields': 'storageQuota'}, timeout=60)
r.raise_for_status(); q = r.json()['storageQuota']
limit = int(q.get('limit', 0)); used = int(q.get('usage', 0))
print('Drive used:', gb(used), 'of', gb(limit) if limit else 'no limit', '| free:', gb(limit - used) if limit else '-')
fid = folder_id(h); total = 0; files = []; tok = None
while True:
    r = requests.get('https://www.googleapis.com/drive/v3/files', headers=h, timeout=60,
                     params={'q': f"'{fid}' in parents and trashed = false", 'fields': 'nextPageToken,files(name,size,createdTime)', 'pageSize': 200, 'pageToken': tok})
    r.raise_for_status(); j = r.json(); files += j['files']; tok = j.get('nextPageToken')
    if not tok:
        break
for f in sorted(files, key=lambda f: -int(f.get('size', 0)))[:40]:
    total += int(f.get('size', 0)); print(f"  {gb(f.get('size', 0)):>8}  {f['createdTime'][:10]}  {f['name']}")
print('Daftari Studio folder (biggest 40):', gb(total))
