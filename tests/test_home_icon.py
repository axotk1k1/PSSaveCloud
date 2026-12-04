"""Host test of the home-screen tile files (registration itself needs a console)."""
import http.client
import json
import shutil
import sqlite3
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PARTS = ['managed', 'mount', 'restore', 'zip', 'log', 'cloud', 'snapshot', 'appmeta', 'bundle', 'savemeta',
         'sharing', 'slotcreate', 'livemem', 'update', 'garlic']


class HomeIconTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.build = tempfile.TemporaryDirectory()
        work = Path(cls.build.name)
        for part in ('ps5/common', 'src'):
            shutil.copytree(ROOT / part, work / part)
        for name in ('dashboard.c', 'backup.c', 'download.c'):
            shutil.copy(ROOT / 'ps5' / name, work / 'ps5' / name)
        subprocess.run(['python3', str(ROOT / 'tools/embed_ui.py'), str(ROOT / 'ps5/ui.html'),
                        str(work / 'ps5/ui.h'), str(ROOT / 'VERSION')], check=True)
        subprocess.run(['python3', str(ROOT / 'tools/embed_file.py'), str(ROOT / 'ps5/assets/PSSaveCloud.png'),
                        str(work / 'ps5/icon.h'), 'pscloud_icon_png'], check=True)
        cls.binary = work / 'dashboard-host'
        subprocess.run(['cc', '-O2', '-std=c11', '-Wall', '-Wextra', '-Werror', '-DPSCLOUD_HOST_TEST',
                        '-DPSCLOUD_BACKUP_EMBEDDED', '-DPSCLOUD_DOWNLOAD_EMBEDDED', '-DPSCLOUD_EMBEDDED',
                        '-DHOME_URL="https://127.0.0.1:1/x"', '-DHOME_USER="u"', '-DHOME_PASS="p"',
                        *[str(work / p) for p in ['ps5/dashboard.c', 'ps5/backup.c', 'ps5/download.c', 'src/worker.c']],
                        *[str(work / 'ps5/common' / f'{n}.c') for n in PARTS],
                        '-o', str(cls.binary), '-lcurl', '-lcrypto', '-lsqlite3', '-lz', '-pthread'], check=True)

    @classmethod
    def tearDownClass(cls):
        cls.build.cleanup()

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        for name in ('pscloud', 'home', 'app'):
            (self.root / name).mkdir()
        self.tile = self.root / 'app/PSSC00001/sce_sys'

    def tearDown(self):
        self.temp.cleanup()

    def start(self, result='PSCLOUD_HOME_ICON=', **extra):
        process = subprocess.Popen([str(self.binary), str(self.root / 'pscloud'), str(self.root / 'home'), '0'],
                                   env={'PSCLOUD_TEST_APP_DIR': str(self.root / 'app'), **extra},
                                   stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        try:
            for line in process.stdout:
                if line.startswith(result):
                    values = [int(v) for v in line.split('=')[1].split()]
                    return values[0] if len(values) == 1 else values
            self.fail('no home icon result')
        finally:
            process.kill()
            process.communicate(timeout=10)

    def test_creates_and_updates_the_tile(self):
        self.assertEqual(self.start(), 0)
        param = json.loads((self.tile / 'param.json').read_text())
        self.assertEqual(param['titleId'], 'PSSC00001')
        self.assertEqual(param['deeplinkUri'], 'http://127.0.0.1:8082/')
        self.assertEqual(param['applicationCategoryType'], 65536)
        self.assertEqual(param['localizedParameters']['en-US']['titleName'], 'PSSaveCloud')
        icon = (ROOT / 'ps5/assets/PSSaveCloud.png').read_bytes()
        self.assertEqual((self.tile / 'icon0.png').read_bytes(), icon)
        before = (self.tile / 'icon0.png').stat().st_ino
        self.assertEqual(self.start(), 0)
        self.assertEqual((self.tile / 'icon0.png').stat().st_ino, before)  # unchanged: not rewritten
        (self.tile / 'icon0.png').write_bytes(b'old picture')
        self.assertEqual(self.start(), 0)
        self.assertEqual((self.tile / 'icon0.png').read_bytes(), icon)
        self.assertEqual(sorted(p.name for p in self.tile.iterdir()), ['icon0.png', 'param.json'])

    def test_replaces_the_tile_of_an_earlier_version(self):
        self.tile.mkdir(parents=True)
        (self.tile / 'param.json').write_text('{"applicationCategoryType": 0, "titleName": "PSSaveCloud"}')
        self.assertEqual(self.start(), 0)
        self.assertEqual(json.loads((self.tile / 'param.json').read_text())['applicationCategoryType'], 65536)

    def test_reads_the_application_list_and_keeps_the_first_copy(self):
        database = self.root / 'system.db'
        with sqlite3.connect(database) as db:
            db.execute('CREATE TABLE tbl_contentinfo (titleId TEXT)')
            db.execute("INSERT INTO tbl_contentinfo VALUES ('PLDM00001')")
        db.close()
        first = database.read_bytes()
        env = {'PSCLOUD_TEST_APP_DB': str(database)}
        self.assertEqual(self.start('PSCLOUD_HOME_DB=', **env), [0, 0])
        self.assertEqual((self.root / 'pscloud/app.db.bak').read_bytes(), first)
        self.assertEqual(database.read_bytes(), first)
        with sqlite3.connect(database) as db:
            db.execute("INSERT INTO tbl_contentinfo VALUES ('PSSC00001')")
        db.close()
        self.assertEqual(self.start('PSCLOUD_HOME_DB=', **env), [1, 0])
        self.assertEqual((self.root / 'pscloud/app.db.bak').read_bytes(), first)

    def test_reports_an_unreadable_application_list(self):
        env = {'PSCLOUD_TEST_APP_DB': str(self.root / 'missing.db')}
        self.assertEqual(self.start('PSCLOUD_HOME_DB=', **env), [-1, -1])
        self.assertFalse((self.root / 'pscloud/app.db.bak').exists())

    def test_serves_the_picture_as_favicon_without_a_warning(self):
        process = subprocess.Popen([str(self.binary), str(self.root / 'pscloud'), str(self.root / 'home'), '0'],
                                   env={}, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        try:
            port = next(int(line.split('=')[1]) for line in process.stdout
                        if line.startswith('PSCLOUD_DASHBOARD_PORT='))

            def get(path):  # no session cookie: browsers ask for the icon on their own
                connection = http.client.HTTPConnection('127.0.0.1', port, timeout=10)
                connection.request('GET', path)
                response = connection.getresponse()
                result = response.status, response.headers, response.read()
                connection.close()
                return result

            status, headers, body = get('/favicon.ico')
            self.assertEqual(status, 200)
            self.assertEqual(headers['Content-Type'], 'image/png')
            self.assertEqual(headers['Cache-Control'], 'public, max-age=86400')
            self.assertEqual(int(headers['Content-Length']), len(body))
            self.assertTrue(body.startswith(b'\x89PNG\r\n\x1a\n'))
            self.assertEqual(body, (ROOT / 'ps5/assets/PSSaveCloud.png').read_bytes())
            self.assertIsNone(headers['Set-Cookie'])
            self.assertIn(b'<link rel="icon" type="image/png" href="/favicon.ico">', get('/')[2])
        finally:
            process.kill()
            process.communicate(timeout=10)
        log = self.root / 'pscloud/pscloud.log'
        self.assertNotIn('Unknown endpoint', log.read_text() if log.exists() else '')

    def test_leaves_another_application_alone(self):
        self.tile.mkdir(parents=True)
        (self.tile / 'param.json').write_text('{"titleId":"PSSC00001","titleName":"Other"}')
        self.assertEqual(self.start(), 1)
        self.assertIn('Other', (self.tile / 'param.json').read_text())
        self.assertFalse((self.tile / 'icon0.png').exists())

    def test_does_not_follow_a_link(self):
        (self.root / 'elsewhere').mkdir()
        (self.root / 'app/PSSC00001').symlink_to(self.root / 'elsewhere')
        self.assertEqual(self.start(), -1)
        self.assertEqual(list((self.root / 'elsewhere').iterdir()), [])


if __name__ == '__main__':
    unittest.main()
