"""Embed the dashboard HTML, release version, sidebar icon and PC scripts into a C header."""
from pathlib import Path
import base64
import json
import sys


def render(source, release):
    """The page as the console serves it: placeholders of ui.html filled in."""
    source = Path(source)
    icon = 'data:image/png;base64,' + base64.b64encode((source.parent / 'assets/PSSaveCloud-128.png').read_bytes()).decode()
    page = source.read_text(encoding='utf-8').replace('__VERSION__', release).replace('__ICON__', icon)
    for placeholder, name in (('__PC_SCRIPT_WINDOWS__', 'start-windows.bat'), ('__PC_SCRIPT_UNIX__', 'start-linux-mac.sh')):
        text = (source.resolve().parent.parent / 'pc-server' / name).read_text(encoding='utf-8')
        # A JavaScript string that cannot end the surrounding script element.
        page = page.replace(placeholder, json.dumps(text.replace('\r\n', '\n')).replace('</', '<\\/'))
    return page


def main():
    source, destination, version = map(Path, sys.argv[1:4])
    release = version.read_text().strip()
    data = render(source, release).encode('utf-8')
    rows = [','.join(str(b) for b in data[i:i+24]) for i in range(0, len(data), 24)]
    destination.write_text('#include <stddef.h>\n#define PSCLOUD_VERSION ' + json.dumps(release) + '\nstatic const unsigned char pscloud_ui[] = {\n' +
                           ',\n'.join(rows) + '\n};\nstatic const size_t pscloud_ui_size = sizeof pscloud_ui;\n')


if __name__ == '__main__':
    main()
