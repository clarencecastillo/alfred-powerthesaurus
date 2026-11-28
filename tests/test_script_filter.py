import json
import os

from conftest import FIXTURES, ROOT, SRC, fixture


def titles(output):
    return [i['title'] for i in output['items']]


def test_synonyms_in_rating_order_with_alfred5_fields(alfred, server):
    server.load_happy()
    out = alfred('synonym', 'happy')
    assert titles(out) == ['joyful', 'glad']
    first = out['items'][0]
    assert first['subtitle'] == '205 | joyful | adj. | #joy #merry'
    assert first['arg'] == 'joyful'                      # Enter: copy to clipboard
    assert first['autocomplete'] == 'joyful'
    assert first['valid'] is True
    assert first['icon'] == {'path': 'icon.png'}
    assert first['text'] == {'copy': 'joyful', 'largetype': 'joyful'}   # ⌘C and ⌘L
    assert first['quicklookurl'] == 'https://www.powerthesaurus.org/joyful/synonyms'  # Shift
    cmd = first['mods']['cmd']                            # ⌘↩ opens the browser
    assert cmd['variables'] == {'url': 'https://www.powerthesaurus.org/joyful/synonyms'}
    assert cmd['valid'] is True and cmd['subtitle'] == 'Open this term in your browser'


def test_antonyms_use_antonym_list_and_urls(alfred, server):
    server.load_happy()
    out = alfred('antonym', 'happy')
    assert titles(out) == ['sad', 'unhappy']
    assert out['items'][1]['subtitle'] == '80 | unhappy | adj. & adv. | #emotion'
    assert out['items'][0]['mods']['cmd']['variables']['url'] == 'https://www.powerthesaurus.org/sad/antonyms'
    assert server.posts('THESAURUSES_QUERY')[0][2]['variables']['list'] == 'ANTONYM'


def test_request_matches_what_the_api_expects(alfred, server):
    server.load_happy()
    alfred('synonym', 'happy')
    search, thesaurus = server.posts('SEARCH_QUERY')[0], server.posts('THESAURUSES_QUERY')[0]
    assert search[2]['variables'] == {'query': 'happy'}
    v = thesaurus[2]['variables']
    assert v['termID'] == '363' and v['sort'] == {'field': 'RATING', 'direction': 'DESC'} and v['first'] == 50
    assert search[3]['user-agent'] == 'Alfred-PowerThesaurus/3.0.0'
    assert 'THESAURUSES_QUERY' in thesaurus[2]['query']


def test_output_is_valid_script_filter_json(alfred, server):
    server.load_happy()
    out = alfred('synonym', 'happy')
    assert list(out) == ['items']
    allowed = {'title', 'subtitle', 'arg', 'autocomplete', 'valid', 'icon', 'text', 'quicklookurl', 'mods', 'uid'}
    for item in out['items']:
        assert set(item) <= allowed and isinstance(item['title'], str)


def test_second_search_is_served_from_cache(alfred, server):
    server.load_happy()
    alfred('synonym', 'happy')
    n = len(server.posts())
    out = alfred('synonym', 'happy')
    assert titles(out) == ['joyful', 'glad'] and len(server.posts()) == n


def test_cache_is_per_type_and_word(alfred, server):
    server.load_happy()
    alfred('synonym', 'happy')
    assert titles(alfred('antonym', 'happy')) == ['sad', 'unhappy']


def test_cache_keys_do_not_collide_for_accented_words():
    from powerthesaurus import build_cache_key
    assert build_cache_key('café', 'synonym') != build_cache_key('cafe', 'synonym')
    assert build_cache_key('give up', 'synonym') != build_cache_key('give-up', 'synonym')


def test_search_is_case_insensitive(alfred, server):          # bug: 'Happy' used to find nothing
    server.load_happy()
    assert titles(alfred('synonym', 'Happy')) == ['joyful', 'glad']
    assert titles(alfred('synonym', '  happy  ')) == ['joyful', 'glad']


def test_exact_match_need_not_be_first_result(alfred, server):
    server.load_happy()
    terms = [{'id': '1', 'name': 'happy go lucky'}, {'id': '363', 'name': 'happy'}]
    server.search['happy'] = {'data': {'search': {'terms': terms}}}
    assert titles(alfred('synonym', 'happy')) == ['joyful', 'glad']


def test_no_results_message(alfred, server):
    out = alfred('synonym', 'zzzqqxx')
    assert titles(out) == ['No synonyms found for "zzzqqxx"']
    assert out['items'][0]['valid'] is False
    assert not server.posts('THESAURUSES_QUERY')


def test_empty_query_prompts(alfred, server):
    assert titles(alfred('synonym', '')) == ['Search Powerthesaurus']
    assert not server.requests


def test_firewall_refusal_becomes_an_item(alfred, server):    # bug: used to crash with a traceback
    server.override = fixture('firewall')
    out = alfred('synonym', 'happy')
    assert titles(out) == ['Power Thesaurus is not answering']
    assert out['items'][0]['subtitle'] == 'Request has been forbidden by the server.'
    assert out['items'][0]['valid'] is False


def test_http_error_becomes_an_item(alfred, server):
    server.status = 500
    out = alfred('synonym', 'happy')
    assert out['items'][0]['subtitle'] == 'Power Thesaurus answered HTTP 500'


def test_unreachable_api_becomes_an_item(alfred):
    out = alfred('synonym', 'happy', {'ALFRED_PT_API_URL': 'http://127.0.0.1:9'})
    assert out['items'][0]['title'] == 'Power Thesaurus is not answering'


def test_unknown_part_of_speech_is_skipped(alfred, server):   # bug: KeyError
    server.load_happy()
    data = fixture('synonym_happy')
    data['data']['thesauruses']['edges'][0]['node']['relations']['parts_of_speech'] = [1, 9999]
    server.thesaurus[('363', 'SYNONYM')] = data
    assert alfred('synonym', 'happy')['items'][0]['subtitle'] == '205 | joyful | adj. | #joy #merry'


def test_ssl_verification_flag():                              # bug: 'False' used to enable verification
    from api import ssl_verification_enabled
    for value, expected in [(None, True), ('', True), ('True', True), ('1', True),
                            ('False', False), ('false', False), ('0', False), ('no', False)]:
        os.environ.pop('ALFRED_PT_SSL_VERIFICATION', None)
        if value is not None:
            os.environ['ALFRED_PT_SSL_VERIFICATION'] = value
        assert ssl_verification_enabled() is expected, value
    os.environ.pop('ALFRED_PT_SSL_VERIFICATION', None)


def test_runs_from_any_directory(alfred, server, tmp_path):   # version/queries are found relative to the script
    import subprocess, sys
    server.load_happy()
    env = {'PATH': '/usr/bin:/bin', 'ALFRED_PT_API_URL': server.url, 'alfred_workflow_cache': str(tmp_path / 'c')}
    r = subprocess.run([sys.executable, os.path.join(SRC, 'powerthesaurus.py'), 'synonym', 'happy'],
                       cwd=str(tmp_path), env=env, capture_output=True, text=True)
    assert json.loads(r.stdout)['items'][0]['title'] == 'joyful'


# --- update check ---

def test_update_item_when_newer_release_exists(alfred, server):
    server.load_happy()
    server.release = {'tag_name': 'v3.1.0', 'html_url': 'https://github.com/x/y/releases/tag/v3.1.0'}
    out = alfred('synonym', 'happy', {'alfred_workflow_version': '3.0.0'})
    assert out['items'][0]['title'] == 'Update available: Power Thesaurus 3.1.0'
    assert out['items'][0]['valid'] is False
    assert out['items'][0]['mods']['cmd']['variables']['url'] == 'https://github.com/x/y/releases/tag/v3.1.0'
    assert titles(out)[1:] == ['joyful', 'glad']


def test_no_update_item_when_current(alfred, server):
    server.load_happy()
    server.release = {'tag_name': 'v3.0.0', 'html_url': 'u'}
    assert titles(alfred('synonym', 'happy', {'alfred_workflow_version': '3.0.0'})) == ['joyful', 'glad']


def test_update_check_runs_once_a_day_and_survives_failure(alfred, server):
    server.load_happy()
    alfred('synonym', 'happy')                  # release endpoint 404s
    alfred('antonym', 'happy')
    assert len([r for r in server.requests if r[0] == 'GET']) == 1


# --- packaging ---

def test_version_files_agree():
    import plistlib
    with open(os.path.join(SRC, 'version')) as f:
        version = f.read().strip()
    with open(os.path.join(SRC, 'info.plist'), 'rb') as f:
        plist = plistlib.load(f)
    with open(os.path.join(ROOT, 'metadata.json')) as f:
        meta = json.load(f)
    assert plist['version'] == version == meta['alfredworkflow']['version']


def test_info_plist_wiring():
    import plistlib
    with open(os.path.join(SRC, 'info.plist'), 'rb') as f:
        plist = plistlib.load(f)
    objects = {o['uid']: o for o in plist['objects']}
    filters = {o['config']['keyword']: o for o in objects.values() if o['type'] == 'alfred.workflow.input.scriptfilter'}
    assert set(filters) == {'pows', 'powa'}
    for keyword, kind in (('pows', 'synonym'), ('powa', 'antonym')):
        cfg = filters[keyword]['config']
        assert cfg['script'] == '/usr/bin/python3 powerthesaurus.py {} "$1"'.format(kind)
        assert cfg['scriptargtype'] == 1
        links = plist['connections'][filters[keyword]['uid']]
        kinds = {objects[l['destinationuid']]['type']: l['modifiers'] for l in links}
        assert kinds == {'alfred.workflow.output.clipboard': 0, 'alfred.workflow.action.openurl': 1048576}
    assert [o['config']['url'] for o in objects.values() if o['type'] == 'alfred.workflow.action.openurl'] == ['{var:url}']
    assert [o['config']['clipboardtext'] for o in objects.values() if o['type'] == 'alfred.workflow.output.clipboard'] == ['{query}']


def test_no_python2_leftovers():
    for name in ('api.py', 'powerthesaurus.py'):
        text = open(os.path.join(SRC, name)).read()
        assert '/usr/bin/python\n' not in text and 'from workflow' not in text
