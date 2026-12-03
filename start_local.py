"""Start this copy on a free local port and open its tools directory."""
import socket
import subprocess
import sys
import time
import webbrowser
from pathlib import Path
from urllib.error import URLError
from urllib.request import urlopen

root = Path(__file__).resolve().parent
manage = [sys.executable, str(root / 'manage.py')]
subprocess.run([*manage, 'migrate'], cwd=root, check=True)
with socket.socket() as sock:
    sock.bind(('127.0.0.1', 0))
    port = sock.getsockname()[1]
address = f'127.0.0.1:{port}'
url = f'http://{address}/tools/'
with subprocess.Popen([*manage, 'runserver', address, '--noreload'], cwd=root) as server:
    try:
        while server.poll() is None:
            try:
                with urlopen(url, timeout=2) as response:
                    if response.status == 200:
                        print(url, flush=True)
                        webbrowser.open(url)
                        break
            except URLError:
                time.sleep(.2)
        sys.exit(server.wait())
    except KeyboardInterrupt:
        server.terminate()
