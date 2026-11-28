"""Power Thesaurus GraphQL client (standard library only)."""

import json
import os
import ssl
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
FALSE_VALUES = ('0', 'false', 'no', 'off')


class ApiError(Exception):
    """The API could not be reached or refused the request."""


def read_version():
    # Alfred exposes the version from info.plist; the file is the fallback
    version = os.getenv('alfred_workflow_version')
    if version:
        return version.strip()
    with open(os.path.join(HERE, 'version')) as f:
        return f.readline().strip()


def ssl_verification_enabled():
    """SSL is verified unless ALFRED_PT_SSL_VERIFICATION is set to a false value."""
    value = os.getenv('ALFRED_PT_SSL_VERIFICATION', '')
    return value.strip().lower() not in FALSE_VALUES


class PowerThesaurus:

    GQL_THESAURUS_QUERY = 'thesaurus_query'
    GQL_SEARCH_QUERY = 'search_query'
    TIMEOUT = 15  # seconds

    def __init__(self, api_url, web_url, gql_queries_dir=None, pos_file_path=None, logger=None):
        self.api_url = api_url
        self.web_url = web_url
        self.logger = logger
        self.gql_queries = self.read_gql_queries(gql_queries_dir or os.path.join(HERE, 'gql_queries'))
        self.pos_mapping = self.read_pos_mapping(pos_file_path or os.path.join(HERE, 'pos.json'))
        self.request_headers = self.build_request_headers()

    def debug(self, message):
        if self.logger:
            self.logger.debug(message)

    def build_url(self, slug, query_type):
        return '{}/{}/{}'.format(self.web_url, slug, query_type)

    def build_request_headers(self):
        return {
            'user-agent': 'Alfred-PowerThesaurus/' + read_version(),
            'content-type': 'application/json'
        }

    def read_pos_mapping(self, file_path):
        with open(file_path, encoding='utf-8') as file:
            return {pos['id']: pos for pos in json.load(file)}

    def read_gql_queries(self, directory):
        gql_queries = {}
        for filename in os.listdir(directory):
            with open(os.path.join(directory, filename), encoding='utf-8') as file:
                gql_queries[os.path.splitext(filename)[0]] = file.read()
        return gql_queries

    def build_search_query_params(self, query):
        return {
            'operationName': 'SEARCH_QUERY',
            'variables': {'query': query},
            'query': self.gql_queries[self.GQL_SEARCH_QUERY]
        }

    def build_thesaurus_query_params(self, term_id, query_type):
        return {
            'operationName': 'THESAURUSES_QUERY',
            'variables': {
                'list': query_type.upper(),
                'termID': term_id,
                'sort': {
                    'field': 'RATING',
                    'direction': 'DESC'
                },
                'limit': 50,
                'syllables': None,
                'query': None,
                'posID': None,
                'first': 50,
                'after': ''
            },
            'query': self.gql_queries[self.GQL_THESAURUS_QUERY]
        }

    def post(self, params):
        """POST a GraphQL request and return the decoded `data` object."""
        request = urllib.request.Request(
            self.api_url, data=json.dumps(params).encode('utf-8'),
            headers=self.request_headers, method='POST')
        context = None
        if not ssl_verification_enabled():
            context = ssl._create_unverified_context()
        try:
            with urllib.request.urlopen(request, timeout=self.TIMEOUT, context=context) as response:
                self.debug('{}: {}'.format(params['operationName'], response.status))
                payload = json.loads(response.read().decode('utf-8'))
        except urllib.error.HTTPError as e:
            raise ApiError('Power Thesaurus answered HTTP {}'.format(e.code)) from e
        except (urllib.error.URLError, OSError) as e:
            raise ApiError('Could not reach Power Thesaurus ({})'.format(getattr(e, 'reason', e))) from e
        except ValueError as e:
            raise ApiError('Power Thesaurus sent an unreadable answer') from e
        errors = payload.get('errors') if isinstance(payload, dict) else None
        if errors:
            raise ApiError(errors[0].get('message') or 'Power Thesaurus refused the request')
        if not isinstance(payload, dict) or not payload.get('data'):
            raise ApiError('Power Thesaurus sent an empty answer')
        return payload['data']

    def parse_thesaurus_query_response(self, data):
        edges = data['thesauruses']['edges']
        terms = []
        for edge in edges:
            node = edge['node']
            target = node['targetTerm']
            relations = node.get('relations') or {}
            pos_ids = relations.get('parts_of_speech') or []
            terms.append({
                'id': target['id'],
                'word': target['name'],
                'slug': target['slug'],
                'parts_of_speech': [self.pos_mapping[p]['shorter'] for p in pos_ids if p in self.pos_mapping],
                'tags': relations.get('tags') or [],
                'synonyms_count': target['counters']['synonyms'],
                'antonyms_count': target['counters']['antonyms'],
                'rating': node['rating'],
                'url_synonyms': self.build_url(target['slug'], 'synonyms'),
                'url_antonyms': self.build_url(target['slug'], 'antonyms')
            })
        return terms

    def thesaurus_query(self, term_id, query_type):
        if not term_id:
            return []
        data = self.post(self.build_thesaurus_query_params(term_id, query_type))
        return self.parse_thesaurus_query_response(data)

    def parse_search_query_response(self, data):
        terms = (data.get('search') or {}).get('terms') or []
        return [{'id': t['id'], 'word': t['name']} for t in terms]

    def search_query(self, query):
        return self.parse_search_query_response(self.post(self.build_search_query_params(query)))

    def search_query_match(self, query):
        """The term whose name equals `query` (ignoring case), else None."""
        wanted = query.strip().casefold()
        for term in self.search_query(query):
            if term['word'].casefold() == wanted:
                return term
        return None
