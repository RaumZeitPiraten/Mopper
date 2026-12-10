#!/usr/bin/env python3
"""MAPPER: explicit HTTPS plugin download from user-configured private server.

No polling, no auto updates, no permanent credentials. A directory's index.php
returns a small JSON listing; ZIPs are installed by the existing local validator.
"""
from __future__ import annotations
import base64
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urljoin, urlsplit, urlunsplit
from urllib.request import Request, build_opener, HTTPRedirectHandler

DEFAULT_URL = 'https://mapper.ellerich.eu/plugins/'
MAX_INDEX = 128 * 1024
MAX_ZIP = 200 * 1024 * 1024
SAFE_ZIP = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._-]{0,119}\.zip$', re.I)

class PluginOnlineError(RuntimeError):
    pass

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        # Do not forward Authorization to redirected domains, ever.
        raise PluginOnlineError('Server-Weiterleitung gesperrt. Bitte die endgültige HTTPS-Adresse eingeben.')

def base_url(raw: str) -> str:
    p = urlsplit(raw.strip())
    if p.scheme.lower() != 'https' or not p.hostname or p.username or p.password:
        raise PluginOnlineError('Eine HTTPS-Adresse ohne Benutzername/Passwort im URL-Feld ist erforderlich.')
    if p.query or p.fragment or p.path.endswith('.php'):
        raise PluginOnlineError('Bitte nur die HTTPS-Adresse des Pluginordners eingeben (endet mit /).')
    if any(x in p.path.split('/') for x in ('..', '.')):
        raise PluginOnlineError('Ungültiger Pluginordner.')
    # Canonical directory URL for relative file resolution.
    path = p.path or '/'
    if not path.endswith('/'):
        path += '/'
    return urlunsplit(('https', p.netloc, path, '', ''))

def _fetch(url: str, username: str, password: str, limit: int) -> bytes:
    if urlsplit(url).scheme != 'https':
        raise PluginOnlineError('Unsichere Verbindung abgelehnt (nur HTTPS).')
    headers = {'User-Agent': 'MAPPER-plugin-manager/1.3.76', 'Accept': 'application/json, application/zip'}
    if username or password:
        token = base64.b64encode((username + ':' + password).encode('utf-8')).decode('ascii')
        headers['Authorization'] = 'Basic ' + token
    opener = build_opener(NoRedirect())
    try:
        with opener.open(Request(url, headers=headers), timeout=25) as resp:
            if resp.status != 200:
                raise PluginOnlineError(f'HTTP {resp.status} vom Pluginserver')
            # Read one byte more than permitted, for strict upper bound.
            data = resp.read(limit + 1)
            if len(data) > limit:
                raise PluginOnlineError('Download ist größer als das erlaubte Limit.')
            return data
    except HTTPError as e:
        if e.code == 401:
            raise PluginOnlineError('Zugang abgelehnt: Benutzername oder Passwort falsch.') from e
        if e.code == 403:
            raise PluginOnlineError('Zugriff verweigert (HTTP 403).') from e
        raise PluginOnlineError(f'Pluginserver antwortet mit HTTP {e.code}.') from e
    except URLError as e:
        raise PluginOnlineError('Pluginserver nicht erreichbar: ' + str(e.reason)) from e

def list_plugins(server: str, username: str = '', password: str = '') -> list[dict]:
    url = base_url(server)
    raw = _fetch(urljoin(url, 'index.php'), username, password, MAX_INDEX)
    try:
        obj = json.loads(raw)
    except (UnicodeError, ValueError) as e:
        raise PluginOnlineError('Der Server hat keine gültige Pluginliste geliefert (index.php).') from e
    if not isinstance(obj, dict) or obj.get('format') != 'mapper-plugin-list-v1':
        raise PluginOnlineError('Falsches Pluginlistenformat. Server-PHP-Skript prüfen.')
    entries = obj.get('plugins')
    if not isinstance(entries, list) or len(entries) > 80:
        raise PluginOnlineError('Zu viele oder ungültige Plugin-Einträge.')
    result=[]
    seen=set()
    for entry in entries:
        if not isinstance(entry, dict):
            raise PluginOnlineError('Ungültiger Listeneintrag.')
        name = entry.get('file','')
        if not isinstance(name,str) or not SAFE_ZIP.fullmatch(name) or name in seen:
            raise PluginOnlineError('Nicht erlaubter oder doppelter ZIP-Dateiname.')
        size, digest = entry.get('bytes'), entry.get('sha256','')
        if not isinstance(size,int) or size<1 or size>MAX_ZIP:
            raise PluginOnlineError('Ungültige ZIP-Größe im Serverindex.')
        if not isinstance(digest,str) or not re.fullmatch('[0-9a-f]{64}', digest):
            raise PluginOnlineError('Ungültige SHA256-Angabe im Serverindex.')
        result.append({'file':name,'bytes':size,'sha256':digest})
        seen.add(name)
    return result

def download_plugin(server: str, entry: dict, username: str = '', password: str = '') -> bytes:
    if not isinstance(entry,dict) or not SAFE_ZIP.fullmatch(entry.get('file','')):
        raise PluginOnlineError('Unerlaubter Pluginname.')
    url = urljoin(base_url(server), quote(entry['file']))
    content = _fetch(url, username, password, min(entry['bytes']+1, MAX_ZIP))
    if len(content)!=entry['bytes'] or hashlib.sha256(content).hexdigest()!=entry['sha256']:
        raise PluginOnlineError('SHA256-/Größenprüfung fehlgeschlagen. Download nicht installiert.')
    if not content.startswith(b'PK'):
        raise PluginOnlineError('Download ist kein ZIP-Archiv.')
    return content

CONFIG = Path(os.environ.get('XDG_CONFIG_HOME',str(Path.home()/'.config')))/'mapper'/'plugin-online.json'
def load_settings() -> tuple[str,str]:
    try:
        o=json.loads(CONFIG.read_text())
        return (base_url(o.get('url') or DEFAULT_URL), str(o.get('username') or ''))
    except (OSError, ValueError, TypeError, PluginOnlineError):
        return (DEFAULT_URL, '')

def save_settings(url: str, username: str):
    # Store ONLY URL and username, never any secret.
    folder=CONFIG.parent;folder.mkdir(parents=True,exist_ok=True)
    fd,path=tempfile.mkstemp(prefix='.plugin-online-',dir=str(folder))
    try:
        with os.fdopen(fd,'w') as f:
            json.dump({'url':base_url(url),'username':username},f,ensure_ascii=False)
            f.write('\n')
        os.chmod(path,0o600)
        os.replace(path, CONFIG)
    finally:
        if os.path.exists(path):os.unlink(path)
