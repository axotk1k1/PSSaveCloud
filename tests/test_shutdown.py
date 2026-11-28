"""POST /api/shutdown on a host build of the home dashboard (no PS5, no real saves)."""
from pathlib import Path
import http.client
import json
import shutil
import socket
import subprocess
import tempfile
import threading
import time
import unittest

ROOT=Path(__file__).resolve().parents[1]


class ShutdownTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.build=tempfile.TemporaryDirectory();work=Path(cls.build.name)
        # A "home cloud" that accepts and never answers keeps a request busy for as long as needed.
        cls.cloud=socket.socket();cls.cloud.bind(('127.0.0.1',0));cls.cloud.listen(8)
        for part in ('ps5/common','src'):shutil.copytree(ROOT/part,work/part)
        for name in ('dashboard.c','backup.c','download.c'):shutil.copy(ROOT/'ps5'/name,work/'ps5'/name)
        subprocess.run(['python3',str(ROOT/'tools/embed_ui.py'),str(ROOT/'ps5/ui.html'),str(work/'ps5/ui.h'),str(ROOT/'VERSION')],check=True)
        cls.binary=work/'dashboard-host'
        subprocess.run(['cc','-O2','-std=c11','-Wall','-Wextra','-Werror',
                        '-DPSCLOUD_HOST_TEST','-DPSCLOUD_BACKUP_EMBEDDED','-DPSCLOUD_DOWNLOAD_EMBEDDED','-DPSCLOUD_EMBEDDED',
                        f'-DHOME_URL="https://127.0.0.1:{cls.cloud.getsockname()[1]}/x"','-DHOME_USER="u"','-DHOME_PASS="p"',
                        *[str(work/p) for p in ['ps5/dashboard.c','ps5/backup.c','ps5/download.c','src/worker.c']],
                        *[str(work/'ps5/common'/n) for n in ['managed.c','mount.c','restore.c','zip.c','log.c','cloud.c','snapshot.c','appmeta.c','bundle.c','savemeta.c','sharing.c','slotcreate.c','livemem.c']],
                        '-o',str(cls.binary),'-lcurl','-lcrypto','-lsqlite3','-pthread'],check=True)

    @classmethod
    def tearDownClass(cls):
        cls.cloud.close();cls.build.cleanup()

    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();root=Path(self.temp.name)
        (root/'pscloud').mkdir();(root/'home').mkdir()
        ca_src=ROOT/'ps5/home-ca.pem'
        if ca_src.is_file():shutil.copy(ca_src,root/'pscloud/ca.pem')
        elif Path('/etc/ssl/certs/ca-certificates.crt').is_file():shutil.copy('/etc/ssl/certs/ca-certificates.crt',root/'pscloud/ca.pem')
        else:(root/'pscloud/ca.pem').write_text('')  # without it curl gives up before waiting
        self.process=subprocess.Popen([str(self.binary),str(root/'pscloud'),str(root/'home'),'0'],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
        for line in self.process.stdout:
            if line.startswith('PSCLOUD_DASHBOARD_PORT='):self.port=int(line.split('=')[1]);break
        self.lines=[];self.drain=threading.Thread(target=lambda:self.lines.extend(self.process.stdout),daemon=True);self.drain.start()
        status,headers,_=self.send('GET','/',{})
        self.assertEqual(status,200)
        self.headers={'Cookie':headers['Set-Cookie'].split(';')[0],'X-PSCloud-Request':'1'}

    def tearDown(self):
        if self.process.poll() is None:self.process.kill()
        self.process.wait(timeout=10);self.drain.join(timeout=5);self.process.stdout.close();self.temp.cleanup()

    def send(self,method,path,headers,timeout=15):
        connection=http.client.HTTPConnection('127.0.0.1',self.port,timeout=timeout)
        try:
            connection.request(method,path,b'' if method=='POST' else None,headers);response=connection.getresponse()
            return response.status,dict(response.getheaders()),response.read()
        finally:connection.close()

    def test_shutdown_answers_then_exits_and_frees_the_port(self):
        status,_,body=self.send('POST','/api/shutdown',self.headers)
        self.assertEqual((status,json.loads(body)),(200,{'ok':True,'message':'PSSaveCloud shutting down'}))
        self.assertEqual(self.process.wait(timeout=30),0)
        with socket.socket() as again:
            again.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1);again.bind(('0.0.0.0',self.port))

    def test_state_reports_the_release_version(self):
        status,headers,body=self.send('GET','/api/state',self.headers)
        self.assertEqual((status,json.loads(body)['version']),(200,(ROOT/'VERSION').read_text().strip()))
        self.assertEqual(json.loads(body)['version'],'1.0.0')
        self.assertIn("connect-src 'self' https://api.github.com;",self.send('GET','/',{})[1]['Content-Security-Policy'])

    def test_shutdown_needs_a_post_from_the_dashboard(self):
        self.assertEqual(self.send('POST','/api/shutdown',{})[0],401)
        self.assertEqual(self.send('POST','/api/shutdown',{'Cookie':self.headers['Cookie']})[0],403)
        self.assertEqual(self.send('POST','/api/shutdown',dict(self.headers,Origin='https://untrusted.example'))[0],403)
        self.assertNotEqual(self.send('GET','/api/shutdown',self.headers)[0],200)
        self.assertIsNone(self.process.poll())

    def test_busy_operation_refuses_with_409_and_keeps_running(self):
        def connect():
            try:self.send('POST','/api/connect',self.headers,timeout=60)
            except OSError:pass
        worker=threading.Thread(target=connect,daemon=True);worker.start()
        held,_=self.cloud.accept()  # the dashboard is now inside the operation
        try:
            status,_,body=self.send('POST','/api/shutdown',self.headers)
            self.assertEqual(status,409,body);self.assertFalse(json.loads(body)['ok']);self.assertIsNone(self.process.poll())
        finally:held.close()
        worker.join(timeout=60)
        deadline=time.time()+20
        while (status:=self.send('POST','/api/shutdown',self.headers)[0])==409 and time.time()<deadline:time.sleep(.2)
        self.assertEqual(status,200);self.assertEqual(self.process.wait(timeout=30),0)


if __name__=='__main__':unittest.main()
