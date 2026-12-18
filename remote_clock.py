"""Optional Linux clock helper. Install once locally, never from a web request."""
import os
import re
import subprocess
import sys
import time
from pathlib import Path

HELPER = Path('/usr/local/sbin/mopper-clock')
RULE = Path('/etc/sudoers.d/mopper-clock')
SETUP = 'sudo /usr/bin/python3 -I "$HOME/.local/share/mapper/current/remote_clock.py" --install'


def validate(kind, value):
    if kind == 'time' and type(value) is int and 1577836800000 <= value < 4102444800000:
        return
    if kind == 'zone' and isinstance(value, str) and not value.startswith('-') and len(value) <= 80 and re.fullmatch(
            r'[A-Za-z0-9_+-]+(?:/[A-Za-z0-9_+-]+){0,3}', value):
        return
    raise ValueError('clock')


def apply(data):
    kind, value = data.get('kind'), data.get('value')
    if data.get('confirmed') is not True:
        raise ValueError('confirmation')
    validate(kind, value)
    if not sys.platform.startswith('linux') or not HELPER.is_file():
        return 409, {'error': 'Zeitabgleich auf diesem Gerät nicht eingerichtet'}
    try:
        result = subprocess.run(['/usr/bin/sudo','-n',str(HELPER)], input=f'{kind} {value}\n',
                                text=True, capture_output=True, timeout=4)
    except (OSError, subprocess.TimeoutExpired):
        return 503, {'error':'Zeitabgleich nicht bestätigt'}
    if result.returncode:
        return 409, {'error':'Berechtigung oder Zeitangabe prüfen'}
    return 200, {'ok':True}


def execute(line):
    kind, value = line.strip().split(' ')
    if kind == 'time':
        value = int(value)
    validate(kind, value)
    if kind == 'time':
        # Leave network time services and the separate RTC policy untouched.
        time.clock_settime_ns(time.CLOCK_REALTIME, value*1000000)
    else:
        subprocess.run(['/usr/bin/timedatectl','--no-ask-password','set-timezone',value],
                       check=True, timeout=3, env={'PATH':'/usr/bin:/bin'})


def install():
    import pwd
    import tempfile
    account = pwd.getpwuid(int(os.environ['SUDO_UID']))
    if account.pw_uid == 0 or not re.fullmatch('[a-zA-Z_][a-zA-Z0-9_-]*',account.pw_name):
        raise SystemExit('Bitte als MOPPER-Benutzer mit sudo ausführen')
    # No arguments permitted. The root-owned copy accepts only the two validated operations.
    rule = f'{account.pw_name} ALL=(root) NOPASSWD: {HELPER} ""\n'
    program = '#!/usr/bin/python3 -I\n'+Path(__file__).read_text()
    for path, content, mode in [(HELPER,program,0o755),(RULE,rule,0o440)]:
        path.parent.mkdir(parents=True,exist_ok=True)
        for directory in (path.parent,*path.parent.parents):
            st=directory.stat()
            if directory.is_symlink() or st.st_uid or st.st_mode & 0o022:
                raise SystemExit('Unsicheres Zielverzeichnis')
        with tempfile.NamedTemporaryFile(mode='w',dir=path.parent,delete=False) as tmp:
            tmp.write(content)
        try:
            if path==RULE:
                subprocess.run(['/usr/sbin/visudo','-cf',tmp.name],check=True)
            os.chmod(tmp.name,mode)
            os.replace(tmp.name,path)
        finally:
            Path(tmp.name).unlink(missing_ok=True)
    print('MOPPER-Zeitabgleich eingerichtet für',account.pw_name)


if __name__ == '__main__':
    if os.geteuid()!=0 or not sys.flags.isolated:
        raise SystemExit('Einrichtung mit '+SETUP)
    if sys.argv[1:]==['--install']:
        install()
    elif len(sys.argv)==1 and Path(__file__)==HELPER:
        execute(sys.stdin.readline(128))
    else:
        raise SystemExit(2)
