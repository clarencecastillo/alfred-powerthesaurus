"""Record real Power Thesaurus answers into tests/fixtures (run rarely, by hand).

Sleeps between requests: the API sits behind a firewall that refuses bursts.
Usage: python3 scripts/record_fixtures.py [word ...]
"""

import json
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'src'))

from api import PowerThesaurus  # noqa: E402

WORDS = sys.argv[1:] or ['happy']
OUT = os.path.join(ROOT, 'tests', 'fixtures')
PAUSE = 20


def main():
    pt = PowerThesaurus('https://api.powerthesaurus.org', 'https://www.powerthesaurus.org')
    first = True
    for word in WORDS:
        for name, params in (
            ('search_' + word, pt.build_search_query_params(word)),
            ('synonym_' + word, None), ('antonym_' + word, None)):
            if not first:
                time.sleep(PAUSE)
            first = False
            if params is None:
                term = pt.search_query_match(word)
                params = pt.build_thesaurus_query_params(term['id'], name.split('_')[0])
                time.sleep(PAUSE)
            data = pt.post(params)
            with open(os.path.join(OUT, name + '.json'), 'w') as f:
                json.dump({'data': data}, f, indent=1, ensure_ascii=False)
            print('recorded', name)


if __name__ == '__main__':
    main()
