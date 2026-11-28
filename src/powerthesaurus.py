#!/usr/bin/python3
"""Alfred 5 script filter: search Power Thesaurus for synonyms or antonyms.

Usage: powerthesaurus.py (synonym|antonym) <word>
Prints the script filter JSON on stdout.
"""

import hashlib
import json
import logging
import os
import sys
import tempfile
import time
import traceback
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from api import ApiError, PowerThesaurus, read_version  # noqa: E402

GITHUB_SLUG = 'clarencecastillo/alfred-powerthesaurus'
ICON = {'path': 'icon.png'}
HELP_URL = 'https://github.com/' + GITHUB_SLUG
API_URL = os.getenv('ALFRED_PT_API_URL') or 'https://api.powerthesaurus.org'
WEB_URL = 'https://www.powerthesaurus.org'
RELEASES_URL = os.getenv('ALFRED_PT_RELEASES_URL') or 'https://api.github.com/repos/{}/releases/latest'.format(GITHUB_SLUG)

QUERY_TYPES = ('synonym', 'antonym')
CACHE_MAX_AGE = 7200  # seconds
UPDATE_CHECK_INTERVAL = 86400  # seconds
UPDATE_RETRY_INTERVAL = 3600  # seconds, after a failed check


def cache_dir():
    path = os.getenv('alfred_workflow_cache') or os.path.join(tempfile.gettempdir(), 'alfred-powerthesaurus')
    os.makedirs(path, exist_ok=True)
    return path


def read_cache(name, max_age):
    path = os.path.join(cache_dir(), name)
    try:
        if time.time() - os.path.getmtime(path) > max_age:
            return None
        with open(path, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def write_cache(name, data):
    path = os.path.join(cache_dir(), name)
    tmp = '{}.{}.tmp'.format(path, os.getpid())
    try:
        with open(tmp, 'w', encoding='utf-8') as f:
            json.dump(data, f)
        os.replace(tmp, path)
    except OSError:
        pass


def build_cache_key(query, query_type):
    # hashed: sanitising the text would map different words onto one file
    digest = hashlib.sha1(query.strip().casefold().encode('utf-8')).hexdigest()
    return '{}_{}.json'.format(query_type, digest)


def build_thesaurus_item_subtitle(term):
    pos = ' & '.join(term['parts_of_speech'])
    tags = ' '.join('#{}'.format(t) for t in term['tags'])
    return ' | '.join([str(term['rating']), term['word']] + [s for s in (pos, tags) if s.strip()])


def build_thesaurus_item(term, query_type):
    url = term['url_' + query_type + 's']
    return {
        'title': term['word'],
        'subtitle': build_thesaurus_item_subtitle(term),
        'autocomplete': term['word'],
        'text': {'copy': term['word'], 'largetype': term['word']},
        'valid': True,
        'quicklookurl': url,
        'icon': ICON,
        'arg': term['word'],
        'mods': {
            'cmd': {
                'valid': True,
                'arg': term['word'],
                'subtitle': 'Open this term in your browser',
                'variables': {'url': url}
            }
        }
    }


def message_item(title, subtitle=''):
    return {'title': title, 'subtitle': subtitle, 'valid': False, 'icon': ICON}


def parse_version(text):
    parts = []
    for piece in text.strip().lstrip('vV').split('.'):
        digits = ''.join(c for c in piece if c.isdigit())
        parts.append(int(digits) if digits else 0)
    return tuple(parts)


def latest_release():
    """The newest GitHub release as {'version', 'url'}, checked at most daily."""
    cached = read_cache('update.json', UPDATE_CHECK_INTERVAL)
    if cached is not None:
        return cached or None
    try:
        request = urllib.request.Request(RELEASES_URL, headers={
            'accept': 'application/vnd.github+json',
            'user-agent': 'Alfred-PowerThesaurus/' + read_version()})
        with urllib.request.urlopen(request, timeout=3) as response:
            release = json.loads(response.read().decode('utf-8'))
        result = {'version': release['tag_name'].lstrip('vV'), 'url': release['html_url']}
    except (OSError, ValueError, KeyError):
        # remember the failure so a typing session doesn't retry on every keystroke
        write_cache('update.json', {})
        os.utime(os.path.join(cache_dir(), 'update.json'),
                 (time.time() - UPDATE_CHECK_INTERVAL + UPDATE_RETRY_INTERVAL,) * 2)
        return None
    write_cache('update.json', result)
    return result


def update_item():
    release = latest_release()
    if not release or parse_version(release['version']) <= parse_version(read_version()):
        return None
    item = message_item('Update available: Power Thesaurus {}'.format(release['version']),
                        '⌘↩ to open the download page')
    item['quicklookurl'] = release['url']
    item['mods'] = {'cmd': {'valid': True, 'arg': release['url'],
                            'subtitle': 'Open the download page',
                            'variables': {'url': release['url']}}}
    return item


def search(pt, query, query_type, logger):
    key = build_cache_key(query, query_type)
    terms = read_cache(key, CACHE_MAX_AGE)
    if terms is not None:
        logger.debug('cache: found {} {}s for {!r}'.format(len(terms), query_type, query))
        return terms
    term = pt.search_query_match(query)
    logger.debug('search: matching term for {!r}: {!r}'.format(query, term))
    terms = pt.thesaurus_query((term or {}).get('id'), query_type)
    logger.debug('thesaurus: found {} {}s for {!r}'.format(len(terms), query_type, query))
    write_cache(key, terms)
    return terms


def run(args, logger):
    """Return the script filter JSON (as a dict) for the given arguments."""
    query_type = args[0] if args else ''
    query = ' '.join(args[1:]).strip()
    if query_type not in QUERY_TYPES:
        return {'items': [message_item('Unknown search type {!r}'.format(query_type))]}

    items = []
    if not query:
        return {'items': [message_item('Search Powerthesaurus')]}

    update = update_item()
    if update:
        items.append(update)

    try:
        pt = PowerThesaurus(API_URL, WEB_URL, logger=logger)
        terms = search(pt, query, query_type, logger)
    except ApiError as e:
        logger.error('api error: {}'.format(e))
        items.append(message_item('Power Thesaurus is not answering', str(e)))
        return {'items': items}

    items.extend(build_thesaurus_item(t, query_type) for t in terms)
    if not terms:
        items.append(message_item('No {}s found for "{}"'.format(query_type, query),
                                  'Try searching for another word...'))
    return {'items': items}


def main(argv):
    logging.basicConfig(stream=sys.stderr, level=logging.DEBUG, format='%(message)s')
    logger = logging.getLogger('powerthesaurus')
    try:
        result = run(argv, logger)
    except Exception as e:  # never leave Alfred with an empty list
        traceback.print_exc()
        result = {'items': [message_item('Power Thesaurus failed', '{}: {}'.format(type(e).__name__, e))]}
    sys.stdout.write(json.dumps(result, ensure_ascii=False))
    sys.stdout.flush()
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
