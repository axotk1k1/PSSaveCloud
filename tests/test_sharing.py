"""Generic sharing fixtures: nested files, arbitrary slots, unsafe packages.
Host mounts are simulated; they are not evidence of game-level compatibility.
"""
import ctypes
import hashlib
import io
import json
import os
from pathlib import Path
import struct
import subprocess
import tempfile
import unittest
import zipfile
import test_portable

ROOT=Path(__file__).resolve().parents[1]

def zip_bytes(files):
    b=io.BytesIO()
    with zipfile.ZipFile(b,'w',compression=zipfile.ZIP_STORED) as z:
        for name,data in files:z.writestr(name,data)
    data=bytearray(b.getvalue());pos=struct.unpack_from('<I',data,len(data)-6)[0]
    while data[pos:pos+4]==b'PK\x01\x02':
        struct.pack_into('<I',data,pos+38,0)
        name,extra,comment=struct.unpack_from('<HHH',data,pos+28);pos+=46+name+extra+comment
    return bytes(data)

def portable(inner=None,slots=('save1','profile'),title='PPSA10528',version='01.000.002',firmware='07000000'):
    inner=inner if inner is not None else zip_bytes([('folder/progress.bin',b'shared'),('settings.dat',b'config'),('empty',b'')])
    manifest=f'FORMAT=PSCLOUD_PORTABLE_GAME_V1\nTITLE={title}\nSOURCE_FIRMWARE={firmware}\nGAME_VERSION={version}\nSLOTS={len(slots)}\n'
    for i,slot in enumerate(slots):manifest+=f'SLOT={i}:{slot}:8192:{hashlib.sha256(inner).hexdigest()}\n'
    return zip_bytes([('manifest.txt',manifest.encode())]+[(f'slot-{i}.zip',inner) for i in range(len(slots))])

class ShareOptions(ctypes.Structure):
    """Mirrors struct pscloud_share_options in ps5/common/sharing.h, field for field."""
    _fields_=[('only',ctypes.c_char_p),('allow_version',ctypes.c_int),('skip_missing',ctypes.c_int),('create_missing',ctypes.c_int),('not_installed',ctypes.c_int),
              ('into',ctypes.c_char_p),('from_title',ctypes.c_char_p),('live',ctypes.c_int),('system_root',ctypes.c_char_p),
              ('other_profile',ctypes.c_int),('progress',ctypes.c_void_p),('keystone_warn',ctypes.c_int)]

class GenericSharingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        sources=['ps5/backup.c']+[f'ps5/common/{n}.c' for n in ('sharing','slotcreate','mount','restore','zip','log','snapshot','savemeta','appmeta')]
        subprocess.run(['cc','-O2','-std=c11','-Wall','-Wextra','-Werror','-fPIC','-shared','-DPSCLOUD_HOST_TEST','-DPSCLOUD_BACKUP_EMBEDDED',*[str(ROOT/p) for p in sources],'-o',str(ROOT/'sharing-host.so'),'-lcrypto','-lsqlite3'],check=True)
        cls.lib=ctypes.CDLL(str(ROOT/'sharing-host.so'))
        cls.lib.pscloud_share_validate.argtypes=[ctypes.c_void_p,ctypes.c_size_t,ctypes.c_char_p]
        cls.lib.pscloud_share_game.argtypes=[ctypes.c_char_p]*5+[ctypes.c_int,ctypes.c_void_p,ctypes.c_size_t,ctypes.c_void_p,ctypes.c_void_p,ctypes.c_void_p]
        cls.lib.pscloud_share_error.restype=ctypes.c_char_p

    def validate(self,data,title=b'PPSA10528'):
        return self.lib.pscloud_share_validate(ctypes.create_string_buffer(data),len(data),title)

    @staticmethod
    def owner_sfo(fields):
        keys=b'';values=b'';entries=[]
        for key,value in fields:
            entries.append(struct.pack('<HHIII',len(keys),0x0004,len(value),len(value),len(values)));keys+=key.encode()+b'\0';values+=value
        offset=20+16*len(fields);keys=keys.ljust((len(keys)+3)//4*4,b'\0')
        return struct.pack('<IIIII',0x46535000,0x101,offset,offset+len(keys),len(fields))+b''.join(entries)+keys+values

    def rebind(self,sfo,account,user):
        self.lib.pscloud_sfo_rebind.argtypes=[ctypes.c_void_p,ctypes.c_size_t,ctypes.c_char_p,ctypes.c_uint32]
        buffer=ctypes.create_string_buffer(sfo,len(sfo));result=self.lib.pscloud_sfo_rebind(buffer,len(sfo),account,user)
        return result,buffer.raw

    def test_rebinding_replaces_only_the_account_and_profile_number(self):
        params=bytes(range(256))*4;old=b'\x11'*8;new=bytes.fromhex('0807060504030201')
        sfo=self.owner_sfo([('ACCOUNT_ID',old),('PARAMS',params),('OTHER',b'keep')])
        result,out=self.rebind(sfo,new,0x1eb70499);self.assertEqual(result,3)
        expected=sfo.replace(old,new).replace(params,params[:4]+struct.pack('<I',0x1eb70499)+params[8:])
        self.assertEqual(out,expected)
        self.assertEqual(self.rebind(out,new,0x1eb70499),(0,out))
        # A separate USER_ID field is preferred; without an account only the number changes.
        sfo=self.owner_sfo([('ACCOUNT_ID',old),('USER_ID',b'\0'*4)])
        result,out=self.rebind(sfo,None,7);self.assertEqual(result,2);self.assertIn(old,out);self.assertTrue(out.endswith(struct.pack('<I',7)))
        # A missing or short field refuses the whole change: nothing is half rebound.
        for fields in ([('ACCOUNT_ID',old)],[('PARAMS',params)],[('ACCOUNT_ID',b'\x11'*4),('PARAMS',params)]):
            sfo=self.owner_sfo(fields);self.assertEqual(self.rebind(sfo,new,7),(-1,sfo))
        self.assertEqual(self.rebind(b'not metadata at all.....',new,7)[0],-1)

    def test_general_nested_multiple_slot_package(self):
        self.assertEqual(self.validate(portable()),0)
        self.assertEqual(self.validate(portable(slots=('different_slot_0',))),0)

    def test_rejects_traversal_metadata_duplicates_and_conflicting_paths(self):
        for files in ([('../bad',b'x')],[('sce_sys/param.sfo',b'x')],[('a',b'x'),('a',b'y')],[('a',b'x'),('a/file',b'y')],[('/absolute',b'x')],[('a//b',b'x')],[('.pscloud-new',b'x')]):
            with self.subTest(files=files):self.assertNotEqual(self.validate(portable(zip_bytes(files))),0)

    def test_rejects_wrong_game_duplicate_slots_and_corruption(self):
        self.assertNotEqual(self.validate(portable(),b'PPSA99999'),0)
        self.assertNotEqual(self.validate(portable(slots=('save1','save1'))),0)
        self.assertNotEqual(self.validate(portable()[:-1]),0)
        data=bytearray(portable());data[50]^=1;self.assertNotEqual(self.validate(bytes(data)),0)

    def fixture(self,base,version='01.000.002',slots=('save1','profile'),capacity=8192):
        home=base/'home';root=base/'root';root.mkdir();meta=base/'meta/PPSA10528';meta.mkdir(parents=True)
        (meta/'param.json').write_text(json.dumps({'contentVersion':version}))
        live=home/'179a0cd8/savedata_prospero/PPSA10528';live.mkdir(parents=True);payload=base/'payload';metadata=[]
        for i,slot in enumerate(slots):
            (live/('sdimg_'+slot)).write_bytes(b'\x02'+b'\0'*(capacity-1))
            test_portable.PortableTests.sfo(self,payload/slot,slot,b'\x77'*8)
            sfo=payload/slot/'sce_sys/param.sfo';sfo.write_bytes(sfo.read_bytes().replace(b'PPSA02433',b'PPSA10528'));metadata.append(sfo.read_bytes())
            (payload/slot/'stale-file').write_bytes(b'not shared')
        return home,root,base/'meta',live,payload,metadata

    def run_share(self,fixture,mode,data=None,only=None,allow_version=False,skip_missing=False):
        home,root,meta,live,payload,_=fixture
        old=os.environ.get('PSCLOUD_TEST_GENERIC_PAYLOADS');os.environ['PSCLOUD_TEST_GENERIC_PAYLOADS']=str(payload)
        try:
            published=ctypes.create_string_buffer(128);sha=ctypes.create_string_buffer(65);buf=ctypes.create_string_buffer(data) if data else None
            options=ShareOptions(only,int(allow_version),int(skip_missing)) if (only or allow_version or skip_missing) else None
            result=self.lib.pscloud_share_game(str(home).encode(),str(root).encode(),str(meta).encode(),b'179a0cd8',b'PPSA10528',mode,buf,len(data) if data else 0,ctypes.byref(options) if options else None,published,sha)
            return result,published.value.decode(),sha.value.decode()
        finally:
            if old is None:os.environ.pop('PSCLOUD_TEST_GENERIC_PAYLOADS',None)
            else:os.environ['PSCLOUD_TEST_GENERIC_PAYLOADS']=old

    def test_stage_check_preserves_live_keys_metadata_and_imports_all_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            f=self.fixture(Path(tmp))
            for slot in ('save1','profile'):
                (f[4]/slot/'folder').mkdir();(f[4]/slot/'folder/progress.bin').write_bytes(b'old');(f[4]/slot/'folder/progress.bin').chmod(0o640)
            self.assertEqual(self.run_share(f,1,portable())[0],0)
            for i,slot in enumerate(('save1','profile')):
                self.assertEqual((f[3]/('sdimg_'+slot)).read_bytes(),b'\x02'+b'\0'*8191)
                self.assertEqual((f[4]/slot/'sce_sys/param.sfo').read_bytes(),f[5][i])
                self.assertEqual((f[4]/slot/'folder/progress.bin').read_bytes(),b'shared')
                self.assertEqual((f[4]/slot/'folder/progress.bin').stat().st_mode&0o777,0o640)
                self.assertFalse((f[4]/slot/'stale-file').exists())
            self.assertFalse((f[1]/'.mount-active').exists())
            self.assertFalse(list(f[1].glob('portable-stage-*')))

    def test_version_and_missing_slot_refused_before_mount_by_default(self):
        for kwargs,reason in (({'version':'02.000.000'},b'allow a different game version'),({'slots':('save1',)},b'no save slot profile')):
            with self.subTest(kwargs=kwargs),tempfile.TemporaryDirectory() as tmp:
                f=self.fixture(Path(tmp),**kwargs);self.assertNotEqual(self.run_share(f,1,portable())[0],0)
                self.assertIn(reason,self.lib.pscloud_share_error())
                self.assertFalse(list(f[1].glob('portable-stage-*')))

    def test_smaller_receiver_container_is_tried_on_staged_copy(self):
        with tempfile.TemporaryDirectory() as tmp:
            f=self.fixture(Path(tmp),capacity=4096);self.assertEqual(self.run_share(f,1,portable())[0],0)
            for slot in ('save1','profile'):self.assertEqual((f[3]/('sdimg_'+slot)).read_bytes(),b'\x02'+b'\0'*4095)

    def test_older_package_version_allowed_only_on_request_newer_never(self):
        with tempfile.TemporaryDirectory() as tmp:
            f=self.fixture(Path(tmp),version='02.000.000')
            self.assertNotEqual(self.run_share(f,1,portable())[0],0)
            self.assertEqual(self.run_share(f,1,portable(),allow_version=True)[0],0)
        with tempfile.TemporaryDirectory() as tmp:
            f=self.fixture(Path(tmp),version='01.000.001')
            self.assertNotEqual(self.run_share(f,1,portable(),allow_version=True)[0],0)
            self.assertIn(b'update the game first',self.lib.pscloud_share_error())

    def test_skip_missing_slots_imports_the_rest_and_refuses_when_none_match(self):
        with tempfile.TemporaryDirectory() as tmp:
            f=self.fixture(Path(tmp),slots=('save1',))
            self.assertEqual(self.run_share(f,1,portable(),skip_missing=True)[0],0)
            self.assertEqual((f[4]/'save1/folder/progress.bin').read_bytes(),b'shared')
            self.assertFalse((f[4]/'profile').exists())
        with tempfile.TemporaryDirectory() as tmp:
            f=self.fixture(Path(tmp),slots=('other',))
            self.assertNotEqual(self.run_share(f,1,portable(),skip_missing=True)[0],0)
            self.assertIn(b'None of the package save slots',self.lib.pscloud_share_error())
            self.assertFalse(list(f[1].glob('portable-stage-*')))

    def test_skip_missing_live_restore_replaces_only_present_slots(self):
        with tempfile.TemporaryDirectory() as tmp:
            f=self.fixture(Path(tmp),slots=('save1',))
            self.assertEqual(self.run_share(f,2,portable(),skip_missing=True)[0],0)
            self.assertFalse((f[1]/'.restore-active').exists())
            self.assertEqual(list(f[3].glob('.pscloud-*')),[])
            self.assertEqual(sorted(p.name for p in f[3].iterdir()),['sdimg_save1'])

    def test_uninstalled_source_exports_unknown_version_that_needs_permission(self):
        with tempfile.TemporaryDirectory() as tmp:
            f=self.fixture(Path(tmp));(f[2]/'PPSA10528/param.json').unlink()
            result,file,_=self.run_share(f,0);self.assertEqual(result,0)
            data=(f[1]/'share'/file).read_bytes();self.assertEqual(self.validate(data),0)
            with zipfile.ZipFile(io.BytesIO(data)) as z:self.assertIn(b'GAME_VERSION=unknown\n',z.read('manifest.txt'))
            self.assertNotEqual(self.run_share(f,1,data)[0],0)
            self.assertIn(b'Install this game',self.lib.pscloud_share_error())
        with tempfile.TemporaryDirectory() as tmp:
            f=self.fixture(Path(tmp))
            self.assertNotEqual(self.run_share(f,1,data)[0],0)
            self.assertIn(b'unknown',self.lib.pscloud_share_error())
            self.assertEqual(self.run_share(f,1,data,allow_version=True)[0],0)

    def transfer(self,tmp,keystone=b'K'*96,files=('SAVE5','SAVE5.bak'),into=b'SAVE5=SAVE0',mode=2,source=b'PPSA99999'):
        """Another region's save SAVE5 into this game's SAVE0 (host mounts are folders named by slot)."""
        base=Path(tmp);f=self.fixture(base,slots=('SAVE0',));home,root,meta,live,payload,_=f
        for file in (payload/'SAVE0').iterdir():
            if file.is_file():file.unlink()
        (payload/'SAVE0/sce_sys/keystone').write_bytes(b'K'*96)
        for name in ('SAVE0','SAVE0.bak'):(payload/'SAVE0'/name).write_bytes(b'old '+name.encode())
        inner=zip_bytes([(name,b'moved '+name.encode()) for name in files]);sys_zip=zip_bytes([('keystone',keystone)])
        manifest=('FORMAT=PSCLOUD_PORTABLE_GAME_V2\nTITLE=PPSA99999\nSOURCE_FIRMWARE=12400000\nGAME_VERSION=unknown\nSLOTS=1\n'
                  f'SLOT=0:SAVE5:8192:{hashlib.sha256(inner).hexdigest()}\nSYS=0:{hashlib.sha256(sys_zip).hexdigest()}\n')
        data=zip_bytes([('manifest.txt',manifest.encode()),('slot-0.zip',inner),('sys-0.zip',sys_zip)])
        old=os.environ.get('PSCLOUD_TEST_GENERIC_PAYLOADS');os.environ['PSCLOUD_TEST_GENERIC_PAYLOADS']=str(payload)
        try:
            published=ctypes.create_string_buffer(128);sha=ctypes.create_string_buffer(65)
            options=ShareOptions(None,1,0,0,0,into,source,0,str(base/'system').encode())
            result=self.lib.pscloud_share_game(str(home).encode(),str(root).encode(),str(meta).encode(),b'179a0cd8',b'PPSA10528',mode,
                ctypes.create_string_buffer(data),len(data),ctypes.byref(options),published,sha)
        finally:
            if old is None:os.environ.pop('PSCLOUD_TEST_GENERIC_PAYLOADS',None)
            else:os.environ['PSCLOUD_TEST_GENERIC_PAYLOADS']=old
        return result,{p.name:p.read_bytes() for p in (payload/'SAVE0').iterdir() if p.is_file()},self.lib.pscloud_share_error(),live

    def test_move_to_another_region_renames_slot_files_and_keeps_keys(self):
        with tempfile.TemporaryDirectory() as tmp:
            result,files,why,live=self.transfer(tmp);self.assertEqual(result,0,why)
            self.assertEqual(files,{'SAVE0':b'moved SAVE5','SAVE0.bak':b'moved SAVE5.bak'})
            self.assertEqual((Path(tmp)/'payload/SAVE0/sce_sys/keystone').read_bytes(),b'K'*96)
            self.assertEqual(sorted(p.name for p in live.iterdir() if p.name.startswith('sdimg_')),['sdimg_SAVE0'])

    def test_move_to_another_game_is_refused_unless_it_matches(self):
        old={'SAVE0':b'old SAVE0','SAVE0.bak':b'old SAVE0.bak'}
        for reason,changes in ((b'different game key',{'keystone':b'X'*96}),(b'files differ',{'files':('SAVE5','other')}),
                               (b'files differ',{'files':('SAVE5',)}),(b'no save SAVE7',{'into':b'SAVE5=SAVE7'}),
                               (b'hold no game files',{'into':b'SAVE9=SAVE0'}),(b'another game',{'source':b'PPSA88888'}),
                               (b'two different games',{'into':b''})):
            with self.subTest(reason=reason,changes=changes),tempfile.TemporaryDirectory() as tmp:
                result,files,why,live=self.transfer(tmp,**changes);before=(b'\x02'+b'\0'*8191)
                self.assertNotEqual(result,0);self.assertIn(reason,why);self.assertEqual((live/'sdimg_SAVE0').read_bytes(),before)
                if reason!=b'':self.assertEqual(files,old)

    def move_new(self,tmp,mode,keystone=b'K'*96,old_mode=None):
        """Another region's SAVE5 becomes a new SAVE5 here, beside the existing SAVE0."""
        import sqlite3,test_dashboard,test_portable
        base=Path(tmp);f=self.fixture(base,slots=('SAVE0',));home,root,meta,live,payload,_=f
        (payload/'SAVE0/sce_sys/keystone').write_bytes(b'K'*96);(payload/'SAVE0/SAVE0').write_bytes(b'mine')
        if old_mode:  # a copied container still holds the copied save's game file
            (payload/'SAVE5').mkdir();(payload/'SAVE5').chmod(0o777);(payload/'SAVE5/SAVE0').write_bytes(b'copied');(payload/'SAVE5/SAVE0').chmod(old_mode)
        test_dashboard.DashboardTests.save_db(base,'179a0cd8',[('SAVE0',0)])
        db=base/'system/system_data/savedata_prospero/179a0cd8/db/user/savedata.db'
        with sqlite3.connect(db) as c:c.execute("update savedata set title_id='PPSA10528',main_title='Old place',sub_title='Old chapter'")
        c.close()
        test_portable.PortableTests.sfo(self,base/'theirs','SAVE5',b'\x77'*8);sfo=(base/'theirs/sce_sys/param.sfo').read_bytes().replace(b'PPSA02433',b'PPSA99999')
        inner=zip_bytes([('SAVE5',b'moved progress')]);sys_zip=zip_bytes([('param.sfo',sfo),('keystone',keystone)])
        manifest=('FORMAT=PSCLOUD_PORTABLE_GAME_V2\nTITLE=PPSA99999\nSOURCE_FIRMWARE=12400000\nGAME_VERSION=unknown\nSLOTS=1\n'
                  f'SLOT=0:SAVE5:1048576:{hashlib.sha256(inner).hexdigest()}\nSYS=0:{hashlib.sha256(sys_zip).hexdigest()}\n')
        data=zip_bytes([('manifest.txt',manifest.encode()),('slot-0.zip',inner),('sys-0.zip',sys_zip)])
        old=os.environ.get('PSCLOUD_TEST_GENERIC_PAYLOADS');os.environ['PSCLOUD_TEST_GENERIC_PAYLOADS']=str(payload)
        try:
            published=ctypes.create_string_buffer(128);sha=ctypes.create_string_buffer(65)
            options=ShareOptions(None,1,0,1,0,b'SAVE5=SAVE5',b'PPSA99999',0,str(base/'system').encode())
            result=self.lib.pscloud_share_game(str(home).encode(),str(root).encode(),str(meta).encode(),b'179a0cd8',b'PPSA10528',mode,
                ctypes.create_string_buffer(data),len(data),ctypes.byref(options),published,sha)
        finally:
            if old is None:os.environ.pop('PSCLOUD_TEST_GENERIC_PAYLOADS',None)
            else:os.environ['PSCLOUD_TEST_GENERIC_PAYLOADS']=old
        c=sqlite3.connect(db);rows=sorted(c.execute('select title_id,dir_name,main_title,sub_title from savedata'));c.close()
        images=sorted(p.name for p in live.iterdir() if p.name.startswith('sdimg_'))
        return result,self.lib.pscloud_share_error(),rows,images,payload,live

    def test_game_files_are_opened_to_the_game_only_where_the_save_folder_is_open(self):
        for folder,before,after in ((0o777,0o770,0o777),(0o777,0o600,0o777),(0o700,0o640,0o640)):
            with self.subTest(folder=oct(folder),before=oct(before)),tempfile.TemporaryDirectory() as tmp:
                f=self.fixture(Path(tmp));_home,root,_meta,_live,payload,_=f
                result,published,_=self.run_share(f,0);self.assertEqual(result,0,self.lib.pscloud_share_error())
                data=(root/'share'/published).read_bytes();slot=payload/'save1';slot.chmod(folder)
                files=[p for p in slot.iterdir() if p.is_file()];[p.chmod(before) for p in files]
                result,_p,_s=self.run_share(f,2,data);self.assertEqual(result,0,self.lib.pscloud_share_error())
                self.assertEqual({p.stat().st_mode&0o777 for p in slot.iterdir() if p.is_file()},{after})

    def test_move_creates_a_missing_save_from_the_other_region(self):
        with tempfile.TemporaryDirectory() as tmp:
            result,why,rows,images,payload,_=self.move_new(tmp,1);self.assertEqual(result,0,why)
            self.assertEqual((images,len(rows)),(['sdimg_SAVE0'],1))  # a check creates nothing
        with tempfile.TemporaryDirectory() as tmp:
            result,why,rows,images,payload,_=self.move_new(tmp,2);self.assertEqual(result,0,why)
            self.assertEqual(images,['sdimg_SAVE0','sdimg_SAVE5'])
            self.assertEqual((payload/'SAVE5/SAVE5').read_bytes(),b'moved progress')
            self.assertEqual((payload/'SAVE0/SAVE0').read_bytes(),b'mine')
            self.assertEqual(rows[0],('PPSA10528','SAVE0','Old place','Old chapter'))
            self.assertEqual(rows[1][:2],('PPSA10528','SAVE5'));self.assertNotEqual(rows[1][2:],('Old place','Old chapter'))
            self.assertIn(b'PPSA10528',(payload/'SAVE5/sce_sys/param.sfo').read_bytes())

    def test_move_copies_an_existing_save_when_the_console_makes_short_containers(self):
        import sqlite3
        old=os.environ.get('PSCLOUD_TEST_SHORT_CONTAINER');os.environ['PSCLOUD_TEST_SHORT_CONTAINER']='1'
        try:
            with tempfile.TemporaryDirectory() as tmp:
                result,why,rows,images,payload,live=self.move_new(tmp,2,old_mode=0o770);self.assertEqual(result,0,why)
                self.assertEqual((payload/'SAVE5/SAVE5').stat().st_mode&0o777,0o777);self.assertFalse((payload/'SAVE5/SAVE0').exists())
                saved=Path(tmp)/'root/rollback/savedata-179a0cd8.db.before-create'
                self.assertTrue(saved.read_bytes().startswith(b'SQLite format 3'))
                self.assertEqual(images,['sdimg_SAVE0','sdimg_SAVE5'])
                self.assertEqual((live/'sdimg_SAVE5').stat().st_size,(live/'sdimg_SAVE0').stat().st_size)
                self.assertEqual((payload/'SAVE5/SAVE5').read_bytes(),b'moved progress')
                self.assertEqual((payload/'SAVE0/SAVE0').read_bytes(),b'mine')
                db=Path(tmp)/'system/system_data/savedata_prospero/179a0cd8/db/user/savedata.db'
                c=sqlite3.connect(db);sizes=dict((n,(b,f,k)) for n,b,f,k in c.execute('select dir_name,blocks,free_blocks,size_kib from savedata'));c.close()
                self.assertEqual(sizes['SAVE5'],sizes['SAVE0'])
        finally:
            if old is None:os.environ.pop('PSCLOUD_TEST_SHORT_CONTAINER',None)
            else:os.environ['PSCLOUD_TEST_SHORT_CONTAINER']=old

    def test_move_with_another_game_key_creates_nothing(self):
        for mode in (1,2):
            with self.subTest(mode=mode),tempfile.TemporaryDirectory() as tmp:
                result,why,rows,images,_payload,_=self.move_new(tmp,mode,keystone=b'X'*96)
                self.assertNotEqual(result,0);self.assertIn(b'different game key',why)
                self.assertEqual((images,len(rows)),(['sdimg_SAVE0'],1))

    def test_slot_without_game_files_is_backed_up_and_never_written(self):
        with tempfile.TemporaryDirectory() as tmp:
            f=self.fixture(Path(tmp));home,root,meta,live,payload,_=f
            for file in (payload/'save1').iterdir():
                if file.is_file():file.unlink()  # only sce_sys, like a new GTA VI slot
            result,published,_sha=self.run_share(f,0);self.assertEqual(result,0,self.lib.pscloud_share_error())
            data=(root/'share'/published).read_bytes();self.assertEqual(self.validate(data),0)
            package=zipfile.ZipFile(io.BytesIO(data));self.assertIn('SLOT=1:save1:',package.read('manifest.txt').decode())
            self.assertEqual(zipfile.ZipFile(io.BytesIO(package.read('slot-1.zip'))).namelist(),[])
            self.assertTrue(zipfile.ZipFile(io.BytesIO(package.read('sys-1.zip'))).namelist())
            (payload/'save1/newer-progress').write_bytes(b'keep me');(payload/'profile/stale-file').write_bytes(b'newer')
            before=(live/'sdimg_save1').read_bytes()
            for mode in (1,2):
                result,_p,_s=self.run_share(f,mode,data);self.assertEqual(result,0,self.lib.pscloud_share_error())
            self.assertEqual((payload/'save1/newer-progress').read_bytes(),b'keep me')
            self.assertEqual((live/'sdimg_save1').read_bytes(),before)

    def test_backup_with_no_game_files_at_all_writes_nothing(self):
        empty=zip_bytes([]);package=portable(empty)
        self.assertEqual(self.validate(package),0)
        with tempfile.TemporaryDirectory() as tmp:
            f=self.fixture(Path(tmp))
            self.assertNotEqual(self.run_share(f,2,package)[0],0)
            self.assertIn(b'no game files',self.lib.pscloud_share_error())

    def test_export_inventory_and_no_foreign_metadata(self):
        with tempfile.TemporaryDirectory() as tmp:
            f=self.fixture(Path(tmp));result,file,sha=self.run_share(f,0);self.assertEqual(result,0)
            data=(f[1]/'share'/file).read_bytes();self.assertEqual(hashlib.sha256(data).hexdigest(),sha);self.assertEqual(self.validate(data),0)
            with zipfile.ZipFile(io.BytesIO(data)) as z:
                self.assertEqual(z.namelist(),['manifest.txt','slot-0.zip','slot-1.zip','sys-0.zip','sys-1.zip'])
                for slot in z.namelist()[1:]:
                    with zipfile.ZipFile(io.BytesIO(z.read(slot))) as inner:self.assertFalse(any('sce_sys' in n for n in inner.namelist()))

    def test_packages_from_any_firmware_accepted_and_malformed_firmware_rejected(self):
        for firmware in ('01000000','04510000','09600000','11400000','13600000'):
            with self.subTest(firmware=firmware):self.assertEqual(self.validate(portable(firmware=firmware)),0)
        for firmware in ('00000000','1a000000','091a0000','11400001'):
            with self.subTest(firmware=firmware):self.assertNotEqual(self.validate(portable(firmware=firmware)),0)

    def test_untested_firmware_exports_and_checks_with_its_own_firmware_recorded(self):
        old=os.environ.get('PSCLOUD_TEST_FIRMWARE')
        try:
            os.environ['PSCLOUD_TEST_FIRMWARE']='09600000'
            with tempfile.TemporaryDirectory() as tmp:
                f=self.fixture(Path(tmp));result,file,_=self.run_share(f,0);self.assertEqual(result,0)
                with zipfile.ZipFile(io.BytesIO((f[1]/'share'/file).read_bytes())) as z:self.assertIn('SOURCE_FIRMWARE=09600000\n',z.read('manifest.txt').decode())
            with tempfile.TemporaryDirectory() as tmp:
                f=self.fixture(Path(tmp));self.assertEqual(self.run_share(f,1,portable(firmware='13600000'))[0],0)
                self.assertEqual((f[3]/'sdimg_save1').read_bytes(),b'\x02'+b'\0'*8191)
            os.environ['PSCLOUD_TEST_FIRMWARE']='1a000000'
            with tempfile.TemporaryDirectory() as tmp:
                f=self.fixture(Path(tmp));self.assertNotEqual(self.run_share(f,0)[0],0)
                self.assertIn(b'firmware',self.lib.pscloud_share_error())
        finally:
            if old is None:os.environ.pop('PSCLOUD_TEST_FIRMWARE',None)
            else:os.environ['PSCLOUD_TEST_FIRMWARE']=old

    def test_export_can_select_slots_and_refuses_bad_selection(self):
        with tempfile.TemporaryDirectory() as tmp:
            f=self.fixture(Path(tmp));result,file,_=self.run_share(f,0,only=b'profile');self.assertEqual(result,0)
            data=(f[1]/'share'/file).read_bytes();self.assertEqual(self.validate(data),0)
            with zipfile.ZipFile(io.BytesIO(data)) as z:
                self.assertEqual(z.namelist(),['manifest.txt','slot-0.zip','sys-0.zip'])
                self.assertIn(b'SLOT=0:profile:',z.read('manifest.txt'))
                self.assertNotIn(b'save1',z.read('manifest.txt'))
        for only in (b'missing',b'save1,save1',b'save1,../x',b',',b'save1,missing'):
            with self.subTest(only=only),tempfile.TemporaryDirectory() as tmp:
                f=self.fixture(Path(tmp));self.assertNotEqual(self.run_share(f,0,only=only)[0],0)
                self.assertEqual(list((f[1]/'share').glob('portable-*.zip')) if (f[1]/'share').exists() else [],[])
        with tempfile.TemporaryDirectory() as tmp:
            f=self.fixture(Path(tmp));self.assertNotEqual(self.run_share(f,1,portable(),only=b'save1')[0],0)

    def test_failed_unmount_retains_marker(self):
        with tempfile.TemporaryDirectory() as tmp:
            f=self.fixture(Path(tmp));os.environ['PSCLOUD_TEST_UNMOUNT_FAIL']='1'
            try:self.assertNotEqual(self.run_share(f,1,portable())[0],0)
            finally:os.environ.pop('PSCLOUD_TEST_UNMOUNT_FAIL')
            self.assertTrue((f[1]/'.mount-active').exists())

    def test_system_memory_layout_without_identity_fields_is_supported(self):
        with tempfile.TemporaryDirectory() as tmp:
            f=self.fixture(Path(tmp),slots=('sce_sdmemory',))
            sfo=f[4]/'sce_sdmemory/sce_sys/param.sfo'
            # Valid SFO table with one non-identity field, not a truncated file.
            key=b'TITLE\0';value=b'Memory\0'
            sfo.write_bytes(struct.pack('<IIIII',0x46535000,0x101,36,36+len(key),1)+struct.pack('<HHIII',0,0x0204,len(value),len(value),0)+key+value)
            before=sfo.read_bytes()
            self.assertEqual(self.run_share(f,1,portable(slots=('sce_sdmemory',)))[0],0)
            self.assertEqual(sfo.read_bytes(),before)

    def test_valid_metadata_without_identity_uses_local_container_anchor(self):
        with tempfile.TemporaryDirectory() as tmp:
            f=self.fixture(Path(tmp),slots=('save1',));sfo=f[4]/'save1/sce_sys/param.sfo'
            sfo.write_bytes(struct.pack('<IIIII',0x46535000,0x101,20,20,0))
            self.assertEqual(self.run_share(f,1,portable(slots=('save1',)))[0],0)

    def test_system_memory_zero_placeholder_and_corrupt_metadata(self):
        for corrupt in (False,True):
            with self.subTest(corrupt=corrupt),tempfile.TemporaryDirectory() as tmp:
                f=self.fixture(Path(tmp),slots=('sce_sdmemory',));sfo=f[4]/'sce_sdmemory/sce_sys/param.sfo'
                data=b'\0'*3072
                if corrupt:data=b'\0PSF'+data[4:]
                sfo.write_bytes(data)
                self.assertEqual(self.run_share(f,1,portable(slots=('sce_sdmemory',)))[0]!=0,corrupt)
                self.assertEqual(sfo.read_bytes(),data)

    def test_opaque_metadata_on_arbitrary_slots_is_preserved(self):
        with tempfile.TemporaryDirectory() as tmp:
            f=self.fixture(Path(tmp),slots=('arbitrary_game_slot',));sfo=f[4]/'arbitrary_game_slot/sce_sys/param.sfo'
            data=b'opaque layout'+b'\0'*400;sfo.write_bytes(data)
            self.assertEqual(self.run_share(f,1,portable(slots=('arbitrary_game_slot',)))[0],0)
            self.assertEqual(sfo.read_bytes(),data)

    def test_readable_wrong_identity_and_metadata_symlink_are_rejected(self):
        for link in (False,True):
            with self.subTest(link=link),tempfile.TemporaryDirectory() as tmp:
                f=self.fixture(Path(tmp),slots=('save1',));sys=f[4]/'save1/sce_sys'
                if link:(sys/'external').symlink_to(f[3]/'sdimg_save1')
                else:
                    sfo=sys/'param.sfo';sfo.write_bytes(sfo.read_bytes().replace(b'PPSA10528',b'PPSA99999'))
                self.assertNotEqual(self.run_share(f,1,portable(slots=('save1',)))[0],0)

    def test_metadata_guard_covers_non_sfo_files_and_nested_names(self):
        with tempfile.TemporaryDirectory() as tmp:
            f=self.fixture(Path(tmp),slots=('save1',));sys=f[4]/'save1/sce_sys';(sys/'nested').mkdir();extra=sys/'nested/account.bin';extra.write_bytes(b'local metadata')
            self.lib.pscloud_save_meta_local.argtypes=[ctypes.c_int,ctypes.c_void_p,ctypes.c_void_p]
            def guard():
                fd=os.open(f[4]/'save1',os.O_RDONLY|os.O_DIRECTORY);meta=ctypes.create_string_buffer(256);hash=ctypes.create_string_buffer(65)
                try:self.assertEqual(self.lib.pscloud_save_meta_local(fd,meta,hash),0);return hash.value
                finally:os.close(fd)
            before=guard();extra.write_bytes(b'changed metadata');self.assertNotEqual(guard(),before)

    def test_only_the_three_newest_restore_safety_copies_are_kept_per_game(self):
        with tempfile.TemporaryDirectory() as tmp:
            f=self.fixture(Path(tmp))
            for i in range(5):
                self.assertEqual(self.run_share(f,2,portable())[0],0)
                for d in f[1].glob('rollback/restore-*'):os.utime(d,(1000+i*10,1000+i*10)) if d.stat().st_mtime>2000 else None
            self.assertEqual(len(list(f[1].glob('rollback/restore-PPSA10528-179a0cd8-*'))),3)

    def test_restore_and_partial_rollback_retain_recovery_copies(self):
        for failure in (False,True):
            with self.subTest(failure=failure),tempfile.TemporaryDirectory() as tmp:
                f=self.fixture(Path(tmp))
                if failure:os.environ['PSCLOUD_TEST_GENERIC_COMMIT_FAIL']='1'
                try:result=self.run_share(f,2,portable())[0]
                finally:os.environ.pop('PSCLOUD_TEST_GENERIC_COMMIT_FAIL',None)
                self.assertEqual(result!=0,failure)
                if failure:self.assertEqual(len(list(f[1].glob('portable-stage-*/before-*.img'))),2)
                else:
                    # A completed replace keeps only the originals, labelled, under rollback/.
                    kept=list(f[1].glob('rollback/restore-PPSA10528-179a0cd8-*'));self.assertEqual(len(kept),1)
                    self.assertEqual(sorted(p.name for p in kept[0].iterdir()),['before-0.img','before-1.img','info.txt'])
                    self.assertIn('TITLE=PPSA10528',(kept[0]/'info.txt').read_text());self.assertFalse(list(f[1].glob('portable-stage-*')))
                self.assertFalse((f[1]/'.restore-active').exists())
                self.assertEqual(list(f[3].glob('.pscloud-*')),[])
                if failure:
                    for slot in ('save1','profile'):self.assertEqual((f[3]/('sdimg_'+slot)).read_bytes(),b'\x02'+b'\0'*8191)
