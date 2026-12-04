"""Setting the cloud up: which addresses are accepted, the two kinds of build, the Cloud
settings page and the scripts in pc-server/."""
import base64
import http.client
import http.server
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import embed_ui  # noqa: E402

PARTS = ['managed', 'mount', 'restore', 'zip', 'log', 'cloud', 'snapshot', 'appmeta', 'bundle', 'savemeta',
         'sharing', 'slotcreate', 'livemem', 'update', 'garlic']
ACCEPTED = ['https://webdav.yandex.ru/PS5Backups', 'https://example.com/PS5Backups', 'https://192.168.1.50:8091/x',
            'http://192.168.1.50:8091/PS5Backups', 'http://10.0.0.2/PS5Backups', 'http://172.16.0.1:80/x',
            'http://172.31.255.254/x', 'http://127.0.0.1:8091/x', 'http://my-pc.local:8091/PS5Backups',
            'http://NAS.home.LOCAL/dav', 'http://192.168.0.1']
REFUSED = ['http://example.com/PS5Backups', 'http://webdav.yandex.ru/PS5Backups', 'http://8.8.8.8/x',
           'http://172.15.0.1/x', 'http://172.32.0.1/x', 'http://192.169.1.1/x', 'http://11.0.0.1/x',
           'http://localhost/x', 'http://192.168.1.50.example.com/x', 'http://192.168.1.50@example.com/x',
           'http://example.com@192.168.1.50/x', 'http://example.com\\@192.168.1.50/x', 'http://192.168.001.050/x',
           'http://0300.0250.1.1/x', 'http://192.168.1.256/x', 'http://192.168.1/x', 'http://3232235826/x',
           'http://192.168.1.50:0/x', 'http://192.168.1.50:65536/x', 'http://192.168.1.50:abc/x',
           'http://%31%39%32.168.1.50/x', 'http://[::1]/x', 'http://.local/x', 'http://a..local/x',
           'http://pc.local.example.com/x', 'http://example.com/pc.local', 'http://example.com?x=.local',
           'http://192.168.1.50/x?y', 'http://192.168.1.50/x#y', 'http:///x', 'https:///x',
           'ftp://192.168.1.50/x', 'HTTP://192.168.1.50/x', '192.168.1.50:8091/x', '']


def build_dashboard(work, password):
    for part in ('ps5/common', 'src'):
        shutil.copytree(ROOT / part, work / part, dirs_exist_ok=True)
    for name in ('dashboard.c', 'backup.c', 'download.c'):
        shutil.copy(ROOT / 'ps5' / name, work / 'ps5' / name)
    subprocess.run([sys.executable, str(ROOT / 'tools/embed_ui.py'), str(ROOT / 'ps5/ui.html'),
                    str(work / 'ps5/ui.h'), str(ROOT / 'VERSION')], check=True)
    binary = work / ('dashboard-builtin' if password else 'dashboard-public')
    defines = ['-DHOME_URL="https://127.0.0.1:1/home"', '-DHOME_USER="home"', f'-DHOME_PASS="{password}"'] if password else []
    subprocess.run(['cc', '-O2', '-std=c11', '-Wall', '-Wextra', '-Werror', '-DPSCLOUD_HOST_TEST',
                    '-DPSCLOUD_BACKUP_EMBEDDED', '-DPSCLOUD_DOWNLOAD_EMBEDDED', '-DPSCLOUD_EMBEDDED', *defines,
                    *[str(work / p) for p in ['ps5/dashboard.c', 'ps5/backup.c', 'ps5/download.c', 'src/worker.c']],
                    *[str(work / 'ps5/common' / f'{n}.c') for n in PARTS],
                    '-o', str(binary), '-lcurl', '-lcrypto', '-lsqlite3', '-lz', '-pthread'], check=True)
    return binary


class AddressRuleTest(unittest.TestCase):
    """ps5/common/cloudurl.h, the saved-settings reader and the page apply the same rule."""

    def test_console_accepts_local_http_and_any_https_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            (tmp / 't.c').write_text('''#include "cloud.h"
#include "cloudurl.h"
#include <stdio.h>
int main(int c,char **v) {struct settings s={0};
 printf("%d %d %s\\n",pscloud_url_check(v[1]),pscloud_configure(v[2],&s),pscloud_url_protocols(v[1]));return c!=3;}
''')
            subprocess.run(['cc', '-O2', '-std=c11', '-Wall', '-Wextra', '-Werror', '-D_POSIX_C_SOURCE=200809L',
                            '-I', str(ROOT / 'ps5/common'), str(tmp / 't.c'), str(ROOT / 'ps5/common/cloud.c'),
                            '-o', str(tmp / 't')], check=True)

            def ask(url):
                config = tmp / 'upload.conf'
                config.write_text(f'URL={url}\nUSER=u\nPASSWORD=p\nCA_BUNDLE=/ca.pem\nMODE=once\n')
                check, loaded, protocol = subprocess.run([str(tmp / 't'), url, str(config)], capture_output=True,
                                                         text=True, check=True).stdout.split()
                return int(check), int(loaded), protocol

            for url in ACCEPTED:
                self.assertEqual(ask(url), (1, 0, url.split(':')[0]), url)
            for url in REFUSED:
                check, loaded, _ = ask(url)
                self.assertTrue(check != 1 and loaded == -1, url)
            self.assertEqual(ask('http://example.com/PS5Backups')[0], -1)  # "use https://"

    def test_page_applies_the_same_rule(self):
        node = shutil.which('node')
        if not node:
            self.skipTest('Node.js is required for the UI fixture')
        script = r"""
const fs=require('fs'),assert=require('assert');const html=fs.readFileSync('ps5/ui.html','utf8');
const block=html.slice(html.indexOf('const CloudSetup=(()=>{'),html.indexOf('let cloudSaved='));
const U=new Function('PC_SCRIPTS',block+';return CloudSetup;')({});
const [good,bad]=JSON.parse(process.argv[1]);
for(const url of good)if(url.startsWith('http:'))assert(U.localHttp(url),url);
for(const url of bad)assert(!U.localHttp(url)||/[?#]/.test(url),url);
"""
        run = subprocess.run([node, '-e', script, json.dumps([ACCEPTED, REFUSED])], cwd=ROOT, capture_output=True,
                             text=True, timeout=60)
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)


class FakeWebDAV:
    """Just enough WebDAV for the connection test: PROPFIND and MKCOL with a password."""

    def __init__(self):
        self.folders, self.requests = {'/'}, []
        owner = self

        class Handler(http.server.BaseHTTPRequestHandler):
            def answer(self, status):
                self.send_response(status)
                self.send_header('Content-Length', '0')
                self.end_headers()

            def allowed(self):
                owner.requests.append((self.command, self.path, self.headers.get('Authorization')))
                if self.headers.get('Authorization') == 'Basic ' + base64.b64encode(b'ps5:secret-pass').decode():
                    return True
                self.answer(401)
                return False

            def do_PROPFIND(self):
                if self.allowed():
                    self.answer(207 if self.path.rstrip('/') in owner.folders or self.path == '/' else 404)

            def do_MKCOL(self):
                if self.allowed():
                    owner.folders.add(self.path.rstrip('/'))
                    self.answer(201)

            def do_PUT(self):
                self.rfile.read(int(self.headers.get('Content-Length', 0)))
                if self.allowed():
                    self.answer(201)

            def log_message(self, *args):
                pass

        self.server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.url = f'http://127.0.0.1:{self.server.server_port}/PS5Backups'

    def close(self):
        self.server.shutdown()
        self.server.server_close()


class BuildModeTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.build = tempfile.TemporaryDirectory()
        cls.public = build_dashboard(Path(cls.build.name), '')
        cls.builtin = build_dashboard(Path(cls.build.name), 'built-in-pass')

    @classmethod
    def tearDownClass(cls):
        cls.build.cleanup()

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        (self.root / 'pscloud').mkdir()
        (self.root / 'home').mkdir()
        self.config = self.root / 'pscloud/upload.conf'
        self.dav = FakeWebDAV()
        self.process = None

    def tearDown(self):
        self.stop()
        self.dav.close()
        self.temp.cleanup()

    def start(self, binary):
        self.stop()
        self.process = subprocess.Popen([str(binary), str(self.root / 'pscloud'), str(self.root / 'home'), '0'],
                                        env={}, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        self.port = next(int(line.split('=')[1]) for line in self.process.stdout
                         if line.startswith('PSCLOUD_DASHBOARD_PORT='))
        self.drain = threading.Thread(target=self.process.stdout.read, daemon=True)
        self.drain.start()
        self.cookie = self.send('GET', '/')[1]['Set-Cookie'].split(';')[0]

    def stop(self):
        if self.process:
            self.process.kill()
            self.process.wait(timeout=10)
            self.drain.join(timeout=5)
            self.process.stdout.close()
            self.process = None

    def send(self, method, path, data=None):
        connection = http.client.HTTPConnection('127.0.0.1', self.port, timeout=40)
        headers = {'X-PSCloud-Request': '1'}
        if path != '/':
            headers['Cookie'] = self.cookie
        connection.request(method, path, urllib.parse.urlencode(data) if data is not None else None, headers)
        response = connection.getresponse()
        result = response.status, response.headers, response.read()
        connection.close()
        return result

    def state(self):
        return json.loads(self.send('GET', '/api/state')[2])

    def connect(self, url, user='ps5', password='secret-pass'):
        status, _, body = self.send('POST', '/api/connect', {'url': url, 'username': user, 'password': password})
        return status, json.loads(body)['message']

    def test_public_build_keeps_what_the_user_saves(self):
        self.start(self.public)
        state = self.state()
        self.assertEqual((state['builtin_cloud'], state['configured'], state['url']), (False, False, ''))
        self.assertFalse(self.config.exists())
        for url, words in (('http://example.com/PS5Backups', 'Use https://'), ('ftp://192.168.1.5/x', 'starting with'),
                           ('http://192.168.1.5/a b', 'spaces')):
            status, message = self.connect(url)
            self.assertEqual(status, 400, url)
            self.assertIn(words, message)
        self.assertEqual(self.connect(self.dav.url, user='')[0], 400)
        self.assertEqual(self.connect(self.dav.url, password='')[0], 400)  # nothing saved yet to keep
        self.assertEqual(self.connect(self.dav.url, password='wrong-pass')[0], 502)
        self.assertFalse(self.config.exists())
        self.assertEqual(self.connect(self.dav.url + '/'), (200, 'Cloud connected and saved'))
        self.assertIn('/PS5Backups', self.dav.folders)  # the missing folder was made
        saved = self.config.read_text()
        self.assertIn(f'URL={self.dav.url}\nUSER=ps5\nPASSWORD=secret-pass\n', saved)
        self.assertEqual(self.config.stat().st_mode & 0o777, 0o600)
        # Testing again with an empty password keeps it, for this address and login only.
        self.assertEqual(self.connect(self.dav.url, password='')[0], 200)
        other = FakeWebDAV()
        try:
            for url, user in ((other.url, 'ps5'), (self.dav.url, 'someone')):
                status, message = self.connect(url, user=user, password='')
                self.assertEqual((status, message), (400, 'Enter the password'))
            self.assertEqual(other.requests, [])  # the saved password went nowhere else
        finally:
            other.close()
        self.assertEqual(self.connect('http://127.0.0.1:1/x')[0], 502)
        self.assertEqual(self.config.read_text(), saved)
        # A restart, also of a newer payload, leaves the user's settings alone.
        self.start(self.public)
        state = self.state()
        self.assertEqual((state['builtin_cloud'], state['configured'], state['url'], state['username']),
                         (False, True, self.dav.url, 'ps5'))
        self.assertEqual(self.config.read_text(), saved)
        self.assertNotIn('secret-pass', (self.root / 'pscloud/pscloud.log').read_text())
        self.assertNotIn('secret-pass', json.dumps(state))

    def test_address_with_an_escaped_space_is_kept_as_written(self):
        # Koofr's address of a connected Google Drive: .../dav/Google%20Drive/PS5Backups
        url = self.dav.url.replace('/PS5Backups', '/Google%20Drive/PS5Backups')
        self.start(self.public)
        self.assertEqual(self.connect(url), (200, 'Cloud connected and saved'))
        self.assertIn(('MKCOL', '/Google%20Drive/PS5Backups'), [r[:2] for r in self.dav.requests])
        self.assertIn(f'URL={url}\n', self.config.read_text())
        self.start(self.public)
        self.assertEqual(self.state()['url'], url)

    def test_build_with_a_password_uses_its_own_cloud(self):
        self.config.write_text(f'URL={self.dav.url}\nUSER=ps5\nPASSWORD=secret-pass\nCA_BUNDLE=/x\nMODE=once\n')
        self.start(self.builtin)
        state = self.state()
        self.assertEqual((state['builtin_cloud'], state['configured'], state['url'], state['username']),
                         (True, True, 'https://127.0.0.1:1/home', 'home'))
        self.assertIn('PASSWORD=built-in-pass\n', self.config.read_text())
        self.assertEqual(self.connect(self.dav.url)[0], 502)  # the form is ignored
        self.assertEqual(self.dav.requests, [])
        self.assertIn('URL=https://127.0.0.1:1/home\n', self.config.read_text())
        self.assertNotIn('built-in-pass', json.dumps(self.state()))


class CloudPageTest(unittest.TestCase):
    HTML = (ROOT / 'ps5/ui.html').read_text(encoding='utf-8')

    def test_presets_guides_and_builtin_view(self):
        for mode in ('pc', 'yandex', 'koofr', 'webdav'):
            self.assertIn(f'data-preset="{mode}"', self.HTML)
        for text in ('http://192.168.1.100:8091/PS5Backups', 'https://webdav.yandex.ru/PS5Backups',
                     'https://id.yandex.ru/security/app-passwords', 'id="scriptWindows"', 'id="scriptUnix"',
                     'id="builtinCloud"', 'The built-in home server is used', 'id="urlDetails"'):
            self.assertIn(text, self.HTML)
        # The built-in server's address comes from the console; the page itself fixes none.
        self.assertIn('<p id="builtinAddress" class="subtitle serveraddress" data-noi18n></p>', self.HTML)

    def test_koofr_preset_offers_its_storages(self):
        select = self.HTML[self.HTML.index('<select id="koofrPlace">'):]
        select = select[:select.index('</select>')]
        for place in ('Koofr', 'Google%20Drive', 'OneDrive', 'Dropbox'):
            self.assertIn(f'<option value="https://app.koofr.net/dav/{place}/PS5Backups">', select)
        self.assertIn("koofr:{url:'https://app.koofr.net/dav/Koofr/PS5Backups',user:''}", self.HTML)
        self.assertIn('app.koofr.net → Preferences → Password → App passwords', self.HTML)
        for text in ('Email (Koofr)', 'App password'):
            self.assertIn(f"'{text}'", self.HTML)

    def test_koofr_choice_fills_the_address(self):
        node = shutil.which('node')
        if not node:
            self.skipTest('Node.js is required for the UI fixture')
        script = r"""
const fs=require('fs'),vm=require('vm'),assert=require('assert');const html=fs.readFileSync('ps5/ui.html','utf8');
const from=html.indexOf('const CloudSetup=(()=>{'),to=html.indexOf("$('testCloud').addEventListener('click',");
const urls=[...html.matchAll(/<option value="(https:\/\/app\.koofr\.net[^"]*)">/g)].map(m=>m[1]);assert.strictEqual(urls.length,4);
const nodes=new Map(),buttons=['pc','yandex','koofr','webdav'].map(mode=>node(mode));
function node(id){const n={id,value:'',textContent:'',open:false,hidden:false,dataset:{preset:id},handlers:{},options:id==='koofrPlace'?urls.concat('').map(value=>({value})):[],
 addEventListener(e,f){n.handlers[e]=f;},setAttribute(){},focus(){n.focused=true;},setSelectionRange(){},click(){}};n.classList={toggle(c,on){if(c==='hidden')n.hidden=!!on;}};return n;}
const $=id=>{if(!nodes.has(id))nodes.set(id,node(id));return nodes.get(id);};
const ctx={$,PC_SCRIPTS:{},crypto:require('crypto').webcrypto,notify(){},document:{querySelectorAll:()=>buttons}};vm.createContext(ctx);
vm.runInContext(html.slice(from,to),ctx);const run=c=>vm.runInContext(c,ctx);
run("showCloudSettings({builtin_cloud:false,configured:false,url:'',username:''})");
buttons[2].handlers.click();
assert.strictEqual($('url').value,urls[0]);assert.strictEqual($('koofrPlace').value,urls[0]);assert(!$('guideKoofr').hidden&&$('guideYandex').hidden&&$('guidePc').hidden);
assert.strictEqual($('urlDetails').open,false);assert.strictEqual($('usernameLabel').textContent,'Email (Koofr)');assert.strictEqual($('passwordLabel').textContent,'App password');
$('username').value='me@example.com';$('koofrPlace').value=urls[1];$('koofrPlace').handlers.change();
assert.strictEqual($('url').value,'https://app.koofr.net/dav/Google%20Drive/PS5Backups');assert.strictEqual($('username').value,'me@example.com');
$('url').value='https://app.koofr.net/dav/Work/PS5Backups';$('url').handlers.input();assert.strictEqual($('koofrPlace').value,'');
// A saved Koofr choice comes back as it was.
run("cloudDirty=false;showCloudSettings({builtin_cloud:false,configured:true,url:'"+urls[3]+"',username:'me@example.com'})");
assert.strictEqual(run('cloudMode'),'koofr');assert.strictEqual($('koofrPlace').value,urls[3]);assert(!$('passwordKept').hidden);
buttons[1].handlers.click();assert($('guideKoofr').hidden);buttons[2].handlers.click();assert.strictEqual($('url').value,urls[3]);
"""
        run = subprocess.run([node, '-e', script], cwd=ROOT, capture_output=True, text=True, timeout=60)
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)

    def test_script_generator_and_russian(self):
        node = shutil.which('node')
        if not node:
            self.skipTest('Node.js is required for the UI fixture')
        with tempfile.TemporaryDirectory() as tmp:
            page = Path(tmp, 'page.html')
            page.write_text(embed_ui.render(ROOT / 'ps5/ui.html', '1.1.0'), encoding='utf-8')
            script = r"""
const fs=require('fs'),vm=require('vm'),assert=require('assert');const html=fs.readFileSync(process.argv[1],'utf8');
assert(!/__PC_SCRIPT_|__VERSION__|__ICON__/.test(html));
const from=html.indexOf('const PC_SCRIPTS='),to=html.indexOf('let cloudSaved=');
const S=new Function('crypto',html.slice(from,to)+';return CloudSetup;')(require('crypto').webcrypto);
const secret=S.password();assert(/^[a-hj-km-np-z2-9]{8}$/.test(secret),secret);assert.notStrictEqual(secret,S.password());
for(const [system,disk,line] of [['windows','pc-server/start-windows.bat','set "PS5_PASSWORD=abc.DEF_1-2"'],['unix','pc-server/start-linux-mac.sh',"PS5_PASSWORD='abc.DEF_1-2'"]]){
 const made=S.script(system,'abc.DEF_1-2'),original=fs.readFileSync(disk,'utf8');
 assert(made.text.includes(line),system);
 // Only the password line differs from the file in the repository.
 assert.strictEqual(made.text.replace(line,system==='windows'?'set "PS5_PASSWORD="':"PS5_PASSWORD=''"),original,system);
 for(const bad of ['short','has space1','a"b&calc.exe','$(reboot)x',"x';rm -rf ~;'",'percent%PATH%','пароль123',''])assert.throws(()=>S.script(system,bad),undefined,bad);
}
assert(S.script('windows','abcdefgh').name.endsWith('.bat'));
assert.strictEqual(S.kind('https://webdav.yandex.ru/PS5Backups'),'yandex');assert.strictEqual(S.kind('http://192.168.1.2/x'),'pc');assert.strictEqual(S.kind('https://cloud.example/x'),'webdav');
const code=html.match(/<script id="i18n">([\s\S]*?)<\/script>/)[1].replace("const shown=text=>","window.russian=russian;const shown=text=>");
const ctx={window:{confirm(){},prompt(){}},document:{addEventListener(){}},localStorage:{getItem:()=>'ru'},WeakMap,Map};vm.createContext(ctx);vm.runInContext(code,ctx);
// Every English text of the Cloud settings form and every answer of the console about it.
const form=html.slice(html.indexOf('<form id="cloudform"'),html.indexOf('</form>'));
const texts=[...form.matchAll(/>([^<>]+)</g)].map(m=>m[1].trim()).concat([...form.matchAll(/placeholder="([^"]+)"/g)].map(m=>m[1]));
const source=fs.readFileSync('ps5/dashboard.c','utf8');
const part=source.slice(source.indexOf('static const char *cloud_form('),source.indexOf('static void action('));
const answers=[...part.matchAll(/(?:return |snprintf\(why,sizeof why,)"([^"]{12,})"/g)].map(m=>m[1].replace(/%ld/g,'401'));
answers.push('Cloud connected and saved');assert(answers.length>10);
const moving=source.slice(source.indexOf('static void move_action('),source.indexOf('static void action('));
answers.push(...[...moving.matchAll(/message\(sock,\d+,"([^"]{12,})"\)/g)].map(m=>m[1]));
for(const [en,ru] of [['Alice (current)','Alice (текущий)'],['Save 1 of 2','Сохранение 1 из 2'],['From profile A (PPSA00001) → into profile B (PPSA00002), bound to the receiving profile.','Перенос из профиля A (PPSA00001) → в профиль B (PPSA00002) с перепривязкой под целевого пользователя.']])assert.strictEqual(ctx.window.russian(en),ru);
for(const text of ['Target profile','Move saves to another profile or region','Read the source saves','Replace the saves of the receiving game'])assert.notStrictEqual(ctx.window.russian(text),text,text);
for(const text of texts.concat(answers).filter(t=>/[A-Za-z]{4}/.test(t)&&!/^(https|id\.yandex|app\.koofr|…|Koofr$|Nextcloud$)/.test(t)))assert.notStrictEqual(ctx.window.russian(text),text,'no Russian: '+text);
"""
            run = subprocess.run([node, '-e', script, str(page)], cwd=ROOT, capture_output=True, text=True, timeout=60)
            self.assertEqual(run.returncode, 0, run.stdout + run.stderr)


class PcScriptTest(unittest.TestCase):
    def test_windows_script_is_ascii_with_crlf(self):
        data = (ROOT / 'pc-server/start-windows.bat').read_bytes()
        data.decode('ascii')
        self.assertEqual(data.count(b'\n'), data.count(b'\r\n'))
        self.assertEqual(data.count(b'set "PS5_PASSWORD="'), 1)
        self.assertEqual(data.count(b'#POWERSHELL#'), 2)

    @unittest.skipUnless(shutil.which('rclone') and shutil.which('sh'), 'needs rclone and sh')
    def test_linux_script_serves_a_folder_the_console_can_use(self):
        with socket.socket() as probe:
            probe.bind(('127.0.0.1', 0))
            port = probe.getsockname()[1]
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp, 'my saves')
            process = subprocess.Popen(['sh', str(ROOT / 'pc-server/start-linux-mac.sh')], stdin=subprocess.PIPE,
                                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                                       env=dict(os.environ, PS5_PORT=str(port)))
            try:
                process.stdin.write(f'{folder}\n\n')  # the folder; Enter makes up a password
                process.stdin.close()
                printed = []
                for line in process.stdout:
                    printed.append(line)
                    if line.startswith('===') and len(printed) > 4:
                        break
                text = ''.join(printed)
                self.assertRegex(text, rf'URL: +http://[^ ]+:{port}/PS5Backups')
                self.assertRegex(text, r'Login: +ps5')
                password = next(l.split('Password:')[1].strip() for l in printed if 'Password:' in l and 'press' not in l)
                self.assertRegex(password, r'^[a-hj-km-np-z2-9]{8}$')
                self.assertTrue((folder / 'PS5Backups').is_dir())

                def propfind(auth):
                    request = urllib.request.Request(f'http://127.0.0.1:{port}/PS5Backups', method='PROPFIND',
                                                     headers=dict({'Depth': '0'}, **auth))
                    for _ in range(100):
                        try:
                            with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(request, timeout=5) as r:
                                return r.status
                        except urllib.error.HTTPError as error:
                            return error.code
                        except OSError:
                            time.sleep(0.1)
                    self.fail('the server did not start')

                self.assertEqual(propfind({}), 401)
                token = base64.b64encode(f'ps5:{password}'.encode()).decode()
                self.assertEqual(propfind({'Authorization': 'Basic ' + token}), 207)
                # The console's uploader stores a backup there over plain HTTP.
                worker = Path(tmp, 'worker')
                subprocess.run(['cc', '-O2', '-std=c11', '-Wall', '-Wextra', '-Werror', str(ROOT / 'src/worker.c'),
                                str(ROOT / 'ps5/common/snapshot.c'), '-o', str(worker), '-lcurl', '-lcrypto'], check=True)
                spool = Path(tmp, 'spool')
                spool.mkdir()
                (spool / 'backup-test.zip.ready').write_bytes(b'save data' * 1000)
                run = subprocess.run([str(worker), str(spool), '--once'], capture_output=True, text=True, timeout=60,
                                     env={'PSCLOUD_URL': f'http://127.0.0.1:{port}/PS5Backups', 'PSCLOUD_USER': 'ps5',
                                          'PSCLOUD_PASSWORD': password})
                self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
                self.assertEqual((folder / 'PS5Backups/backup-test.zip').read_bytes(), b'save data' * 1000)
                self.assertTrue((spool / 'backup-test.zip.sent').exists())
            finally:
                process.kill()
                process.wait(timeout=10)
                process.stdout.close()


if __name__ == '__main__':
    unittest.main()
