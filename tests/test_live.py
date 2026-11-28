"""One live smoke test against the real API; skipped when offline or refused."""

import pytest

from api import ApiError, PowerThesaurus


def test_live_queries_still_answer():
    pt = PowerThesaurus('https://api.powerthesaurus.org', 'https://www.powerthesaurus.org')
    try:
        term = pt.search_query_match('happy')
    except ApiError as e:
        pytest.skip('API not reachable or refusing us: {}'.format(e))
    assert term and term['word'] == 'happy'
    terms = pt.thesaurus_query(term['id'], 'synonym')
    assert terms and {'word', 'rating', 'parts_of_speech', 'url_synonyms'} <= set(terms[0])
