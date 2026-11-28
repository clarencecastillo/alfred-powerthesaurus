import json
import os
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'src')
FIXTURES = os.path.join(ROOT, 'tests', 'fixtures')
sys.path.insert(0, SRC)


def fixture(name):
    with open(os.path.join(FIXTURES, name + '.json'), encoding='utf-8') as f:
        return json.load(f)


class FakeServer:
    """Stands in for api.powerthesaurus.org and the GitHub releases API."""

    def __init__(self):
        self.requests = []
        self.search = {}      # lower-case query -> answer
        self.thesaurus = {}   # (term id, LIST) -> answer
        self.release = None   # answer of the releases endpoint
        self.status = 200
        self.override = None  # answer for every API call, e.g. the firewall's
        server = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def reply(self, status, payload):
                body = json.dumps(payload).encode()
                self.send_response(status)
                self.send_header('content-type', 'application/json')
                self.send_header('content-length', str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def do_GET(self):
                server.requests.append(('GET', self.path, None, {k.lower(): v for k, v in self.headers.items()}))
                if server.release is None:
                    return self.reply(404, {})
                self.reply(200, server.release)

            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers['content-length'])))
                server.requests.append(('POST', self.path, body, {k.lower(): v for k, v in self.headers.items()}))
                if server.status != 200:
                    return self.reply(server.status, {})
                if server.override is not None:
                    return self.reply(200, server.override)
                variables = body['variables']
                if body['operationName'] == 'SEARCH_QUERY':
                    answer = server.search.get(variables['query'].lower(), fixture('search_none'))
                else:
                    answer = server.thesaurus[(variables['termID'], variables['list'])]
                self.reply(200, answer)

        self.httpd = HTTPServer(('127.0.0.1', 0), Handler)
        self.url = 'http://127.0.0.1:{}'.format(self.httpd.server_port)
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()

    def posts(self, operation=None):
        return [r for r in self.requests if r[0] == 'POST' and (operation is None or r[2]['operationName'] == operation)]

    def load_happy(self):
        self.search['happy'] = fixture('search_happy')
        self.thesaurus[('363', 'SYNONYM')] = fixture('synonym_happy')
        self.thesaurus[('363', 'ANTONYM')] = fixture('antonym_happy')


@pytest.fixture
def server():
    s = FakeServer()
    yield s
    s.httpd.shutdown()


@pytest.fixture
def alfred(server, tmp_path):
    """Run the script filter like Alfred 5 does: same argv, same environment variables."""
    env = {
        'PATH': '/usr/bin:/bin',
        'alfred_version': '5.5',
        'alfred_workflow_bundleid': 'me.clarencecastillo.alfred-powerthesaurus',
        'alfred_workflow_cache': str(tmp_path / 'cache'),
        'alfred_workflow_data': str(tmp_path / 'data'),
        'ALFRED_PT_API_URL': server.url,
        'ALFRED_PT_RELEASES_URL': server.url + '/releases/latest',
    }

    def run(query_type, query, extra_env=None):
        result = subprocess.run(
            [sys.executable, 'powerthesaurus.py', query_type, query],
            cwd=SRC, env=dict(env, **(extra_env or {})), capture_output=True, text=True, timeout=60)
        assert result.returncode == 0, result.stderr
        return json.loads(result.stdout)

    run.cache_dir = tmp_path / 'cache'
    return run
