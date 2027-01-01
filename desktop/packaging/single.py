"""Entry point for the Windows and Linux single-file builds."""
import os
from pathlib import Path
import sys


def main():
    if not getattr(sys, 'frozen', False) or not hasattr(sys, '_MEIPASS'):
        raise RuntimeError('Run resetkitty.app when using the source package')
    os.environ.pop('RESETKITTY_HOME', None)
    os.environ['RESETKITTY_LAUNCHER'] = os.path.realpath(sys.executable)
    if sys.platform == 'linux':
        # Let the CLI, browser, and desktop trash service load system libraries.
        original = os.environ.get('LD_LIBRARY_PATH_ORIG')
        if original is None:
            os.environ.pop('LD_LIBRARY_PATH', None)
        else:
            os.environ['LD_LIBRARY_PATH'] = original
    certs = Path(sys._MEIPASS) / 'cacert.pem'
    if certs.is_file():
        os.environ.setdefault('SSL_CERT_FILE', str(certs))
    from resetkitty import app
    app.main()


if __name__ == '__main__':
    main()
