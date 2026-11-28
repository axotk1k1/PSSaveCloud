"""Host test of what the game cards need from /api/games, and of the page's sidebar icon."""
import http.client
import json
import os
import subprocess
import unittest

import test_home_icon as tile


class LibraryFieldsTest(tile.HomeIconTest):
    # Only the build is shared with the tile tests.
    test_creates_and_updates_the_tile = test_replaces_the_tile_of_an_earlier_version = None
    test_reads_the_application_list_and_keeps_the_first_copy = test_reports_an_unreadable_application_list = None
    test_leaves_another_application_alone = test_does_not_follow_a_link = None
    test_serves_the_picture_as_favicon_without_a_warning = None

    def test_games_report_save_time_and_kept_backup(self):
        for title, stamp in (('PPSA00001', 1700000000), ('PPSA00002', 1710000000), ('PPSA00003', 1720000000)):
            folder = self.root / 'home/1eb70483/savedata_prospero' / title
            folder.mkdir(parents=True)
            image = folder / 'sdimg_Slot0'
            image.write_bytes(b'\0' * 64)
            os.utime(image, (stamp, stamp))
        spool = self.root / 'pscloud/spool'
        spool.mkdir()
        (spool / ('portable-PPSA00002-' + 'a' * 32 + '.zip.ready')).write_bytes(b'waiting')
        (spool / ('ps5-11.40-PPSA00003-' + 'c' * 32 + '.zip.sent')).write_bytes(b'uploaded')
        (spool / ('portable-PPSA00001-' + 'b' * 32 + '.zip.part')).write_bytes(b'unfinished')
        (spool / ('portable-PPSA00001-' + 'b' * 32 + '.zip.identity')).write_bytes(b'description only')
        process = subprocess.Popen([str(self.binary), str(self.root / 'pscloud'), str(self.root / 'home'), '0'],
                                   env={}, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        try:
            port = next(int(line.split('=')[1]) for line in process.stdout
                        if line.startswith('PSCLOUD_DASHBOARD_PORT='))

            def get(path, headers):
                connection = http.client.HTTPConnection('127.0.0.1', port, timeout=10)
                connection.request('GET', path, headers=headers)
                response = connection.getresponse()
                result = response.getheader('Set-Cookie'), response.read().decode()
                connection.close()
                return result

            cookie, page = get('/', {})
            self.assertIn('<img src="data:image/png;base64,', page)
            self.assertNotIn('__ICON__', page)
            games = json.loads(get('/api/games', {'Cookie': cookie.split(';')[0], 'X-PSCloud-Request': '1'})[1])
        finally:
            process.kill()
            process.communicate(timeout=10)
        found = {g['title']: (g['modified'], g['backup']) for g in games['games']}
        self.assertEqual(found, {'PPSA00001': (1700000000, False), 'PPSA00002': (1710000000, True),
                                 'PPSA00003': (1720000000, True)})


if __name__ == '__main__':
    unittest.main()
