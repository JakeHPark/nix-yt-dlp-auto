"""Exercise extraction and downloading against a local, synthetic media server."""

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Thread

EXTRACTOR_REFERER = 'https://extractor.example/video'
OPERATOR_REFERER = 'https://operator.example/page'

PLUGIN = r'''
from urllib.parse import urlsplit

from yt_dlp.extractor.common import InfoExtractor


class AutoRefererFixtureIE(InfoExtractor):
    _VALID_URL = r'http://127\.0\.0\.1:\d+/watch/(?P<id>[a-z]+)'

    def _real_extract(self, url):
        video_id = self._match_id(url)
        parts = urlsplit(url)
        base = f'{parts.scheme}://{parts.netloc}'
        headers = {'rEfErEr': 'https://extractor.example/video'} if video_id == 'extractor' else {}
        video = self._download_json(f'{base}/api/{video_id}', video_id, headers=headers)
        return {
            'id': video_id,
            'title': video_id,
            'url': base + video['path'],
            'ext': 'mp4',
            'http_headers': headers,
        }
'''


class Server(BaseHTTPRequestHandler):
    seen = {}

    def log_message(self, *_):
        pass

    def do_GET(self):
        self.seen.setdefault(self.path, []).append(self.headers.get('Referer'))
        if self.path.startswith('/api/'):
            content = json.dumps({'path': '/media/' + self.path.rsplit('/', 1)[1]}).encode()
            content_type = 'application/json'
        elif self.path.startswith('/media/'):
            content = b'synthetic test payload'
            content_type = 'video/mp4'
        else:
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header('Content-Type', content_type)
        self.send_header('Content-Length', str(len(content)))
        self.end_headers()
        self.wfile.write(content)


def main():
    with TemporaryDirectory() as temporary_dir, ThreadingHTTPServer(('127.0.0.1', 0), Server) as server:
        root = Path(temporary_dir)
        plugin = root / 'plugins' / 'fixture' / 'yt_dlp_plugins' / 'extractor' / 'referer_fixture.py'
        plugin.parent.mkdir(parents=True)
        plugin.write_text(PLUGIN, encoding='utf-8')
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            base = f'http://127.0.0.1:{server.server_port}'
            command = [
                sys.argv[1], '--ignore-config', '--no-plugin-dirs', '--plugin-dirs', str(root / 'plugins'),
                '--proxy', '', '--no-progress', '--fixup', 'never',
                '-o', str(root / '%(id)s.%(ext)s'),
            ]
            for video_id, expected, options in (
                ('fallback', f'{base}/watch/fallback?source=test', []),
                ('extractor', EXTRACTOR_REFERER, []),
                ('operator', OPERATOR_REFERER, ['--referer', OPERATOR_REFERER]),
            ):
                url = f'{base}/watch/{video_id}?source=test#not-sent'
                result = subprocess.run(command + options + [url], capture_output=True, text=True, timeout=30)
                if result.returncode:
                    raise RuntimeError(result.stdout + result.stderr)
                for path in (f'/api/{video_id}', f'/media/{video_id}'):
                    actual = Server.seen.get(path)
                    assert actual and set(actual) == {expected}, (path, expected, actual)
                assert (root / f'{video_id}.mp4').read_bytes() == b'synthetic test payload'
                print(f'Passed: {video_id}')
        finally:
            server.shutdown()
            thread.join()


if __name__ == '__main__':
    main()
