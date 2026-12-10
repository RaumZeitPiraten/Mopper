#!/usr/bin/env python3
"""Explicit, bounded LAN search for common direct RTSP and MJPEG endpoints.
No credentials, no remote networks, no packet interception. Only read requests.
"""
import argparse
import concurrent.futures
import ipaddress
import json
import re
import socket
import ssl
import subprocess
import time

PORTS = (554, 8554, 322, 80, 81, 8080, 443, 8443)
RTSP_PATHS = ('/live', '/', '/stream', '/stream1', '/live/ch00_0', '/h264Preview_01_main')
HTTP_PATHS = ('/stream', '/video', '/mjpeg', '/mjpg/video.mjpg', '/video.mjpg', '/')
TLS = ssl._create_unverified_context()  # Discovery only, no credentials. Playback has its own explicit trust choice.


def lan_hosts():
    data = json.loads(subprocess.check_output(['ip', '-j', '-4', 'addr', 'show', 'up'], timeout=3))
    hosts = set()
    for iface in data:
        if iface.get('ifname', '').startswith(('lo', 'docker', 'br-', 'veth', 'virbr', 'tailscale', 'tun', 'wg')):
            continue
        for a in iface.get('addr_info', []):
            if a.get('scope') != 'global':
                continue
            ip = ipaddress.IPv4Address(a['local'])
            if not any(ip in ipaddress.ip_network(n) for n in ('10.0.0.0/8', '172.16.0.0/12', '192.168.0.0/16', '169.254.0.0/16')):
                continue
            net = ipaddress.ip_network(f'{ip}/{max(24, a["prefixlen"])}', strict=False)
            hosts.update(str(h) for h in net.hosts())
    return sorted(hosts, key=ipaddress.IPv4Address)[:512]


def open_port(item):
    try:
        with socket.create_connection(item, timeout=.25):
            return item
    except OSError:
        return None


def request(host, port, scheme, path):
    uri = f'{scheme}://{host}:{port}{path}'
    rtsp = scheme.startswith('rtsp')
    try:
        with socket.create_connection((host, port), timeout=.5) as raw:
            raw.settimeout(.65)
            conn = TLS.wrap_socket(raw, server_hostname=host) if scheme in ('https', 'rtsps') else raw
            try:
                if rtsp:
                    msg = f'DESCRIBE {uri} RTSP/1.0\r\nCSeq: 1\r\nAccept: application/sdp\r\nUser-Agent: MAPPER-LAN\r\n\r\n'
                else:
                    msg = f'GET {path} HTTP/1.1\r\nHost: {host}:{port}\r\nConnection: close\r\nUser-Agent: MAPPER-LAN\r\n\r\n'
                conn.sendall(msg.encode('ascii'))
                buf = b''
                deadline = time.monotonic() + 1.2
                while b'\r\n\r\n' not in buf and len(buf) < 8192:
                    remaining = deadline - time.monotonic()
                    if remaining <= 0:
                        break
                    conn.settimeout(min(.65, remaining))
                    chunk = conn.recv(2048)
                    if not chunk:
                        break
                    buf += chunk
                head = buf.split(b'\r\n\r\n', 1)[0].lower()
                if rtsp and re.match(rb'rtsp/1\.0 200\b', head) and b'application/sdp' in head:
                    return uri, 'RTSP / SDP'
                if not rtsp and re.match(rb'http/1\.[01] 200\b', head) and b'multipart/x-mixed-replace' in head:
                    return uri, 'HTTP / MJPEG'
                if rtsp and re.match(rb'rtsp/1\.0 401\b', head):
                    return uri, 'RTSP / Anmeldung nötig (noch nicht unterstützt)'
            finally:
                if conn is not raw:
                    conn.close()
    except (OSError, ValueError):
        pass
    return None


def probe(item):
    host, port = item
    result = []
    modes = ('rtsp', 'rtsps') if port in (554, 8554, 322) else ('https',) if port in (443, 8443) else ('http',)
    for mode in modes:
        for path in RTSP_PATHS if mode.startswith('rtsp') else HTTP_PATHS:
            found = request(host, port, mode, path)
            if found:
                result.append(found)
                if 'Anmeldung' in found[1]:
                    break  # server may return 401 for every path
    return result


def scan(hosts):
    with concurrent.futures.ThreadPoolExecutor(max_workers=64) as pool:
        opened = [x for x in pool.map(open_port, ((h, p) for h in hosts for p in PORTS)) if x]
        results = [row for group in pool.map(probe, opened) for row in group]
    return sorted(set(results)), sorted(opened)


def dialog(*args):
    p = subprocess.run(['zenity', *args], stdout=subprocess.PIPE, text=True)
    return p.stdout.rstrip('\r\n') if p.returncode == 0 else None


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--current', default='')
    args = parser.parse_args()
    title = '--title=MOPPER · IP-Kamera'
    mode = dialog('--list', title, '--width=520', '--height=260', '--column=Aktion', 'Adresse eingeben / ändern', 'Lokales Netz nach Streams durchsuchen')
    if mode is None:
        return
    uri = args.current
    if mode.startswith('Lokales'):
        # Consent and scope shown before any probes. Dialog is EDIT-only.
        consent = dialog('--question', title, '--text=Nur das eigene bzw. freigegebene lokale Netz durchsuchen?\nGeprüft werden gängige RTSP- und MJPEG-Adressen im lokalen IPv4-Subnetz. Keine Zugangsdaten werden gesendet.\nDie Suche kann etwas dauern.')
        if consent is None:
            return
        progress = subprocess.Popen(['zenity', '--progress', title, '--pulsate', '--no-cancel', '--auto-close', '--text=Lokale Stream-Adressen werden gesucht …'], stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, text=True)
        try:
            rows, ports = scan(lan_hosts())
        except (OSError, ValueError, subprocess.SubprocessError):
            rows, ports = [], []
        finally:
            try:
                progress.communicate('100\n', timeout=2)
            except (BrokenPipeError, subprocess.TimeoutExpired):
                progress.kill(); progress.wait()
        opts = ['--list', title, '--width=850', '--height=460', '--text=Gefundene Stream-Antworten (kein Nachweis eines dekodierbaren Bildes).\nUnbekannte Pfade können fehlen. Offene RTSP-Ports sind nur Hinweise.', '--column=Adresse', '--column=Status', '--print-column=1', 'MANUELL', 'Adresse selbst eingeben']
        for address, label in rows[:200]:
            opts += [address, label]
        for host, port in ports[:200]:
            if port in (554, 8554, 322) and not any(u.startswith((f'rtsp://{host}:{port}/', f'rtsps://{host}:{port}/')) for u, _ in rows):
                opts += [f'rtsp://{host}:{port}/', 'Nur offener Port – Pfad prüfen']
        picked = dialog(*opts)
        if picked is None:
            return
        if picked != 'MANUELL':
            uri = picked
    uri = dialog('--entry', title, '--width=700', '--text=Direkte Stream-Adresse (keine Webseite, keine Zugangsdaten):', '--entry-text=' + uri)
    if not uri:
        return
    insecure = False
    if uri.startswith(('rtsps://', 'https://')):
        trust = dialog('--list', title, '--width=720', '--height=260', '--text=TLS-Zertifikat prüfen (Standard). Ausnahme nur für eine bekannte Kamera im vertrauenswürdigen Netz: Identität wird dann nicht geprüft.', '--column=TLS', 'Zertifikat prüfen', 'Zertifikatsprüfung für diese Quelle deaktivieren')
        if trust is None:
            return
        insecure = trust.startswith('Zertifikatsprüfung für')
    print(('insecure:' if insecure else '') + uri)


if __name__ == '__main__':
    main()
