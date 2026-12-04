"""GarlicMgr archives (PPSAxxxxx_saves_dec.zip and PPSAxxxxx_saves.zip): recognition, splitting
the saves of several profiles, and the portable package handed to the sharing engine.
All fixtures are fictional; no console data."""
import ctypes
import io
import json
import os
from pathlib import Path
import struct
import subprocess
import tempfile
import unittest
import warnings
import zipfile

ROOT=Path(__file__).resolve().parents[1]
ACCOUNT_A=bytes.fromhex('1122334455667788')   # Player A (little-endian bytes, as in param.sfo)
ACCOUNT_B=bytes.fromhex('99aabbccddeeff00')   # Player B
USER_A=0x1eb70483;USER_B=0x1eb70484


def sfo(title,slot,account,user,sub='Chapter 1'):
    """param.sfo with the fields GarlicMgr exports keep (PS5: profile number at PARAMS+4)."""
    params=bytearray(1024);struct.pack_into('<I',params,4,user)
    fields=[('ACCOUNT_ID',0x0004,account,8),('MAINTITLE',0x0204,b'Fictional Game',128),('PARAMS',0x0004,bytes(params),1024),
            ('SAVEDATA_BLOCKS',0x0004,struct.pack('<Q',16),8),('SAVEDATA_DIRECTORY',0x0204,slot.encode(),32),
            ('SUBTITLE',0x0204,sub.encode(),128),('TITLE_ID',0x0204,title.encode(),12)]
    keys=b'';values=b'';entries=[]
    for key,fmt,value,size in fields:
        length=len(value)+1 if fmt==0x0204 else len(value)
        entries.append(struct.pack('<HHIII',len(keys),fmt,length,size,len(values)));keys+=key.encode()+b'\0';values+=value.ljust(size,b'\0')
    offset=20+16*len(fields);keys=keys.ljust((len(keys)+3)//4*4,b'\0')
    return struct.pack('<IIIII',0x46535000,0x101,offset,offset+len(keys),len(fields))+b''.join(entries)+keys+values


def garlic_dec(title='PPSA01593',profiles=None,deflate=False,key=b'K'*96):
    """Export All Decrypted: every profile's saves under the same names, one after the other."""
    profiles=profiles if profiles is not None else [
        (ACCOUNT_A,USER_A,{'hero':{'progress.bin':b'player A hero'},'sce_bu_hero':{'progress.bin':b'player A backup'}}),
        (ACCOUNT_B,USER_B,{'hero':{'progress.bin':b'player B hero'},'extra':{'data/deep.bin':b'player B extra'}})]
    b=io.BytesIO()
    with warnings.catch_warnings(),zipfile.ZipFile(b,'w',zipfile.ZIP_DEFLATED if deflate else zipfile.ZIP_STORED) as z:
        warnings.simplefilter('ignore')
        for account,user,slots in profiles:
            for slot,files in slots.items():
                base=f'{title}/sdimg_{slot}/';name=slot[7:] if slot.startswith('sce_bu_') else slot
                z.writestr(base+'chives.json','{"schema_version":1}')
                z.writestr(base+'sce_sys/param.sfo',sfo(title,name,account,user))
                z.writestr(base+'sce_sys/keystone',key)
                z.writestr(base+'sce_sys/icon0.png',b'\x89PNG')
                for path,data in files.items():z.writestr(base+path,data)
    return b.getvalue()


def garlic_enc(title='PPSA01593',runs=(('hero','sce_bu_hero'),('hero','extra'))):
    """Export All Saves: the encrypted containers, again all profiles under the same names."""
    b=io.BytesIO()
    with warnings.catch_warnings(),zipfile.ZipFile(b,'w') as z:
        warnings.simplefilter('ignore')
        for n,run in enumerate(runs):
            for slot in run:z.writestr(f'{title}/sdimg_{slot}',bytes([n+1])*0x10000)
    return b.getvalue()


class GarlicArchiveTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        sources=['ps5/backup.c']+[f'ps5/common/{n}.c' for n in ('garlic','sharing','slotcreate','mount','restore','zip','log','snapshot','savemeta','appmeta','managed')]
        subprocess.run(['cc','-O2','-std=c11','-Wall','-Wextra','-Werror','-fPIC','-shared','-DPSCLOUD_HOST_TEST','-DPSCLOUD_BACKUP_EMBEDDED',
                        *[str(ROOT/p) for p in sources],'-o',str(ROOT/'garlic-host.so'),'-lcrypto','-lsqlite3','-lz'],check=True)
        cls.lib=ctypes.CDLL(str(ROOT/'garlic-host.so'))
        cls.lib.pscloud_garlic_scan.argtypes=[ctypes.c_int,ctypes.c_void_p]
        cls.lib.pscloud_garlic_json.argtypes=[ctypes.c_void_p,ctypes.c_char_p,ctypes.c_size_t]
        cls.lib.pscloud_garlic_free.argtypes=[ctypes.c_void_p]
        cls.lib.pscloud_garlic_error.restype=ctypes.c_char_p
        cls.lib.pscloud_garlic_package.argtypes=[ctypes.c_int,ctypes.c_void_p,ctypes.c_uint,ctypes.c_char_p,ctypes.c_char_p,ctypes.c_char_p,ctypes.c_uint,
                                                 ctypes.c_void_p,ctypes.POINTER(ctypes.c_void_p),ctypes.POINTER(ctypes.c_size_t),ctypes.c_char_p]
        cls.lib.pscloud_share_validate.argtypes=[ctypes.c_void_p,ctypes.c_size_t,ctypes.c_char_p]

    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        os.environ['PSCLOUD_TEST_LOG']=os.devnull

    def scan(self,data,name='archive.zip'):
        path=Path(self.tmp.name)/name;path.write_bytes(data);fd=os.open(path,os.O_RDONLY);self.addCleanup(os.close,fd)
        g=ctypes.create_string_buffer(4*1024*1024);result=self.lib.pscloud_garlic_scan(fd,g)
        if result:return None,self.lib.pscloud_garlic_error().decode(),fd,g
        self.addCleanup(self.lib.pscloud_garlic_free,g)
        out=ctypes.create_string_buffer(1<<20);self.assertEqual(self.lib.pscloud_garlic_json(g,out,len(out)),0)
        return json.loads(out.value),'',fd,g

    def package(self,fd,g,group,only,root=None):
        data=ctypes.c_void_p();size=ctypes.c_size_t();account=ctypes.create_string_buffer(17)
        result=self.lib.pscloud_garlic_package(fd,g,group,only,str(root or self.tmp.name).encode(),b'01.000.000',0x12400000,None,ctypes.byref(data),ctypes.byref(size),account)
        if result:return None,self.lib.pscloud_garlic_error().decode(),''
        raw=ctypes.string_at(data,size.value);ctypes.CDLL(None).free(data);return raw,'',account.value.decode()

    def test_decrypted_archive_is_split_by_profile_and_marks_backup_copies(self):
        for deflate in (False,True):
            with self.subTest(deflate=deflate):
                summary,why,_,_=self.scan(garlic_dec(deflate=deflate),'PPSA01593_saves_dec.zip');self.assertIsNotNone(summary,why)
                self.assertEqual((summary['kind'],summary['title']),('decrypted','PPSA01593'))
                groups=[(g['account_id'],g['user_id'],[(s['name'],s['backup'],s['files']) for s in g['slots']]) for g in summary['groups']]
                self.assertEqual(groups,[('8877665544332211','1eb70483',[('hero',False,1),('sce_bu_hero',True,1)]),
                                         ('00ffeeddccbbaa99','1eb70484',[('hero',False,1),('extra',False,1)])])
                self.assertEqual(summary['groups'][0]['slots'][0]['sub'],'Chapter 1')

    def test_encrypted_archive_is_split_where_a_save_name_comes_round_again(self):
        summary,why,_,_=self.scan(garlic_enc(),'PPSA01593_saves.zip');self.assertIsNotNone(summary,why)
        self.assertEqual((summary['kind'],summary['title']),('encrypted','PPSA01593'))
        self.assertEqual([[s['name'] for s in g['slots']] for g in summary['groups']],[['hero','sce_bu_hero'],['hero','extra']])
        self.assertEqual({g['account_id'] for g in summary['groups']},{''})  # sealed: owner unknown until opened

    def test_other_zips_are_not_taken_for_garlic_archives(self):
        b=io.BytesIO()
        with zipfile.ZipFile(b,'w') as z:z.writestr('manifest.txt','FORMAT=PSCLOUD_PORTABLE_GAME_V2\n');z.writestr('slot-0.zip',b'')
        cases={'PSSaveCloud package':(b.getvalue(),'not a GarlicMgr save'),
               'PS4 saves':(garlic_enc('CUSA12345'),'PS4 saves'),'not a zip':(b'hello','not a ZIP')}
        b=io.BytesIO()
        with zipfile.ZipFile(b,'w') as z:z.writestr('PPSA01593/sdimg_a/../../x',b'1')
        cases['traversal']=(b.getvalue(),'unsafe name')
        b=io.BytesIO()
        with zipfile.ZipFile(b,'w') as z:z.writestr('PPSA01593/sdimg_a',b'1');z.writestr('PPSA01593/sdimg_b/file',b'1')
        cases['mixed']=(b.getvalue(),'mixes')
        b=io.BytesIO()
        with zipfile.ZipFile(b,'w') as z:z.writestr('PPSA01593/sdimg_a',b'1');z.writestr('PPSA01604/sdimg_b',b'1')
        cases['two games']=(b.getvalue(),'two games')
        for name,(data,why) in cases.items():
            with self.subTest(name=name):
                summary,error,_,_=self.scan(data);self.assertIsNone(summary);self.assertIn(why,error)

    def test_package_holds_one_profiles_game_files_and_details_for_the_engine(self):
        summary,why,fd,g=self.scan(garlic_dec());self.assertIsNotNone(summary,why)
        data,why,account=self.package(fd,g,0,b'hero,sce_bu_hero');self.assertIsNotNone(data,why)
        self.assertEqual(account,'8877665544332211')
        buffer=ctypes.create_string_buffer(data,len(data))
        self.assertEqual(self.lib.pscloud_share_validate(buffer,len(data),b'PPSA01593'),0)
        self.assertNotEqual(self.lib.pscloud_share_validate(buffer,len(data),b'PPSA01603'),0)
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            manifest=z.read('manifest.txt').decode()
            self.assertIn('TITLE=PPSA01593\n',manifest);self.assertIn('FORMAT=PSCLOUD_PORTABLE_GAME_V2\n',manifest)
            self.assertIn(':hero:',manifest);self.assertIn(':sce_bu_hero:',manifest)
            with zipfile.ZipFile(io.BytesIO(z.read('slot-0.zip'))) as s:
                self.assertEqual(s.namelist(),['progress.bin']);self.assertEqual(s.read('progress.bin'),b'player A hero')
            with zipfile.ZipFile(io.BytesIO(z.read('sys-0.zip'))) as s:
                self.assertEqual(sorted(s.namelist()),['icon0.png','keystone','param.sfo'])
        # Player B's copy of the same name is told apart; nested folders travel too.
        data,why,account=self.package(fd,g,1,b'hero,extra');self.assertIsNotNone(data,why);self.assertEqual(account,'00ffeeddccbbaa99')
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            self.assertEqual(zipfile.ZipFile(io.BytesIO(z.read('slot-0.zip'))).read('progress.bin'),b'player B hero')
            self.assertEqual(zipfile.ZipFile(io.BytesIO(z.read('slot-1.zip'))).namelist(),['data/deep.bin'])

    def test_bad_choices_are_refused(self):
        summary,why,fd,g=self.scan(garlic_dec());self.assertIsNotNone(summary,why)
        for group,only,reason in ((0,b'extra','no save extra'),(5,b'hero','Choose the saves'),(0,b'hero,hero','chosen twice'),(0,b'','Choose the saves')):
            with self.subTest(only=only):
                data,error,_=self.package(fd,g,group,only);self.assertIsNone(data);self.assertIn(reason,error)

    def test_encrypted_container_opens_only_on_the_console_that_made_it(self):
        summary,why,fd,g=self.scan(garlic_enc());self.assertIsNotNone(summary,why)
        root=Path(self.tmp.name)/'root';root.mkdir()
        os.environ['PSCLOUD_TEST_MOUNT_FAIL']='1'
        try:data,error,_=self.package(fd,g,0,b'hero',root)
        finally:os.environ.pop('PSCLOUD_TEST_MOUNT_FAIL')
        self.assertIsNone(data);self.assertIn('made on another PS5',error);self.assertIn('_saves_dec.zip',error)
        self.assertEqual(sorted(p.name for p in root.iterdir()),['.mount.lock'])  # work copy removed
        images=Path(self.tmp.name)/'opened';hero=images/'hero';(hero/'sce_sys').mkdir(parents=True)
        (hero/'sce_sys/param.sfo').write_bytes(sfo('PPSA01593','hero',ACCOUNT_A,USER_A));(hero/'sce_sys/keystone').write_bytes(b'K'*96)
        (hero/'progress.bin').write_bytes(b'opened here')
        os.environ['PSCLOUD_TEST_GARLIC_IMAGES']=str(images)
        try:data,error,account=self.package(fd,g,0,b'hero',root)
        finally:os.environ.pop('PSCLOUD_TEST_GARLIC_IMAGES')
        self.assertIsNotNone(data,error);self.assertEqual(account,'8877665544332211')
        with zipfile.ZipFile(io.BytesIO(data)) as z:self.assertEqual(zipfile.ZipFile(io.BytesIO(z.read('slot-0.zip'))).read('progress.bin'),b'opened here')
        self.assertFalse((root/'.mount-active').exists())


if __name__=='__main__':
    unittest.main()
