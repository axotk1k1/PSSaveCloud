"""The release version, its badge beside the logo, and the check for newer releases."""
import re
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VERSION = (ROOT / 'VERSION').read_text().strip()
HTML = (ROOT / 'ps5/ui.html').read_text(encoding='utf-8')

NODE_FIXTURE = r"""
const fs=require('fs'),vm=require('vm'),assert=require('assert');
const html=fs.readFileSync('ps5/ui.html','utf8');
const start=html.indexOf('const Updates=(()=>{'),end=html.indexOf("updateInfo=Updates.saved();renderUpdate();checkUpdates(false);");
assert(start>0&&end>start);
const store=new Map(),nodes=new Map(),calls=[];let reply;
const node=()=>({textContent:'',hidden:false,classList:{toggle(name,on){this.owner.hidden=!!on;}},addEventListener(e,fn){this.click=fn;}});
const $=id=>{if(!nodes.has(id)){const n=node();n.classList.owner=n;n.classList={toggle:(name,on)=>{n.hidden=!!on;}};nodes.set(id,n);}return nodes.get(id);};
const ctx={$,serverStopped:false,AbortController,setTimeout,clearTimeout,JSON,Date,
 localStorage:{getItem:k=>store.has(k)?store.get(k):null,setItem:(k,v)=>store.set(k,v)},
 fetch:async(url,options)=>{calls.push([url,options]);if(reply instanceof Error)throw reply;return {status:reply.status,ok:reply.status===200,json:async()=>reply.body};}};
vm.createContext(ctx);
vm.runInContext(html.slice(start,end).replace(/__VERSION__/g,'1.0.0')+';this.U=Updates;',ctx);
const U=ctx.U,run=code=>vm.runInContext(code,ctx);
(async()=>{
 for(const [a,b,want] of [['1.0.1','1.0.0',1],['v1.0.1','1.0.0',1],['1.0.0','v1.0.0',0],['1.0.0','1.0.1',-1],['1.10.0','1.9.9',1],['2.0.0','1.99.99',1],
   ['1.0.0','0.34.44',1],['1.0.0-rc.1','1.0.0',-1],['1.0.0','1.0.0-rc.1',1],['1.0.0-rc.10','1.0.0-rc.9',1],['1.0.0-alpha','1.0.0-1',1],['1.0.0+build.2','1.0.0',0],
   ['latest','1.0.0',null],['1.0','1.0.0',null],['','1.0.0',null]])assert.strictEqual(U.compare(a,b),want,a+' '+b);
 const hour=3600*1000,banner=()=>!$('updateBanner').hidden,status=()=>$('updateStatus').textContent;
 // Offline: nothing on the main screen, no error thrown.
 reply=Error('offline');await run('checkUpdates(false)');assert(!banner());assert(status().startsWith('Could not check GitHub'));
 // No releases yet.
 store.clear();reply={status:404,body:{}};await run('checkUpdates(true)');assert(!banner());assert.strictEqual(status(),'No releases have been published yet.');
 // Up to date, and an older release.
 for(const tag of ['v1.0.0','0.34.44','nightly']){store.clear();reply={status:200,body:{tag_name:tag}};await run('checkUpdates(true)');assert(!banner(),tag);}
 // Newer: banner, notes as plain text, status.
 store.clear();reply={status:200,body:{tag_name:'v1.0.1',body:'## Changes\r\n- **Faster** `sync`\r\n\r\n<img src=x onerror=alert(1)>'}};
 await run('checkUpdates(true)');assert(banner());
 assert.strictEqual($('updateBannerTitle').textContent,'PSSaveCloud 1.0.1 is available. You have 1.0.0.');
 assert.strictEqual($('updateBannerNotes').textContent,'Changes\n• Faster sync\n<img src=x onerror=alert(1)>');
 assert.strictEqual(status(),'Version 1.0.1 is available.');
 const [url,options]=calls.at(-1);assert.strictEqual(url,'https://api.github.com/repos/axotk1k1/PSSaveCloud/releases/latest');
 assert.strictEqual(options.credentials,'omit');assert(options.signal);
 // Cached for six hours; the button asks again; a later failure keeps what was seen.
 const asked=calls.length,now=Date.now();await U.check(false,now+5*hour);assert.strictEqual(calls.length,asked);
 reply=Error('offline');const kept=await U.check(false,now+7*hour);assert.strictEqual(calls.length,asked+1);assert.strictEqual(kept.version,'1.0.1');assert(kept.failed);
 await U.check(false,now+7.5*hour);assert.strictEqual(calls.length,asked+1);await U.check(false,now+8.5*hour);assert.strictEqual(calls.length,asked+2);
 await run('checkUpdates(true)');assert.strictEqual(calls.length,asked+3);assert(banner());
 // The console was updated: the banner goes away.
 run("showVersion('1.0.1')");assert(!banner());assert.strictEqual($('versionBadge').textContent,'v1.0.1');
 // A broken cache is ignored.
 store.set('pscloud_update','{broken');assert.strictEqual(U.saved(),null);
 console.log('Update check fixtures passed');
})().catch(e=>{console.error(e);process.exit(1);});
"""


class VersionTest(unittest.TestCase):
    def test_release_version_is_the_same_everywhere(self):
        self.assertRegex(VERSION, r'^\d+\.\d+\.\d+$')
        self.assertIn(f'Version-{VERSION}-', (ROOT / 'README.md').read_text(encoding='utf-8'))
        self.assertIn(f'## Version {VERSION}', (ROOT / 'CHANGELOG.md').read_text(encoding='utf-8'))

    def test_version_badge_beside_the_logo(self):
        brand = HTML[HTML.index('<div class="brand">'):HTML.index('<button class="nav active"')]
        self.assertIn('<span id="versionBadge" class="versionbadge">v__VERSION__</span>', brand)
        self.assertIn('.versionbadge{', HTML)
        narrow = HTML[HTML.index('/* Smaller screens'):HTML.index('@media(max-width:520px)')]
        self.assertNotIn('.versionbadge{display:none', narrow)
        self.assertIn('.brandname,.nav span', narrow)

    def test_telegram_support_link(self):
        link = 'https://t.me/hdrezkaps5'
        top = (ROOT / 'README.md').read_text(encoding='utf-8').split('<a id="english"></a>')[0]
        for text in (f'Support &amp; Community (Telegram): <a href="{link}">', f'Поддержка и обсуждение (Telegram): <a href="{link}">'):
            self.assertIn(text, top)
        about = HTML[HTML.index('<div id="aboutCard"'):HTML.index('<div id="serverControl"')]
        self.assertIn(f'href="{link}" target="_blank" rel="noopener noreferrer">💬 Telegram support group ↗</a>', about)
        self.assertIn("'💬 Telegram support group ↗':'💬 Группа поддержки в Telegram ↗'", HTML)

    def test_the_page_may_ask_github_only(self):
        source = (ROOT / 'ps5/dashboard.c').read_text(encoding='utf-8')
        self.assertIn("connect-src 'self' https://api.github.com;", source)

    def test_update_check_and_version_order(self):
        node = shutil.which('node')
        if not node:
            self.skipTest('Node.js is required for the UI fixture')
        run = subprocess.run([node, '-e', NODE_FIXTURE], cwd=ROOT, capture_output=True, text=True, timeout=60)
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)


if __name__ == '__main__':
    unittest.main()
