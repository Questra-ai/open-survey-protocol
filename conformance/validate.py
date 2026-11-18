"""Document checks only: no survey runtime, server, client, or SDK."""
import copy
import json
import re
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse
from jsonschema import Draft202012Validator, FormatChecker
from openapi_spec_validator import validate

ROOT = Path(__file__).resolve().parents[1]
def read(path):
    return json.loads(path.read_text())
SCHEMA = read(ROOT / 'spec/schemas.json')
API = read(ROOT / 'spec/openapi.json')
Draft202012Validator.check_schema(SCHEMA)

def pointer(document, fragment):
    for key in fragment.removeprefix('/').split('/') if fragment else []:
        document = document[key.replace('~1', '/').replace('~0', '~')]
    return document

def walk_refs(node, source):
    if isinstance(node, dict):
        if '$ref' in node:
            filename, _, fragment = node['$ref'].partition('#')
            assert not urlparse(filename).scheme, 'Only local schema refs allowed'
            target = (source.parent / filename).resolve() if filename else source
            assert target.is_relative_to(ROOT), 'Ref escapes repository'
            pointer(read(target), fragment)
        for value in node.values():
            walk_refs(value, source)
    elif isinstance(node, list):
        for value in node:
            walk_refs(value, source)
for path in (ROOT / 'spec').glob('*.json'):
    walk_refs(read(path), path)

# Bundle external definitions in memory for an offline OpenAPI structural check.
bundled = copy.deepcopy(API)
bundled['components']['schemas'] = copy.deepcopy(SCHEMA['$defs'])
def rewrite(node):
    if isinstance(node, dict):
        if '$ref' in node:
            node['$ref'] = node['$ref'].replace('schemas.json#/$defs/', '#/components/schemas/').replace('#/$defs/', '#/components/schemas/')
        for value in node.values(): rewrite(value)
    elif isinstance(node, list):
        for value in node: rewrite(value)
rewrite(bundled)
validate(bundled)

cases = read(ROOT / 'conformance/schema-cases.json')
assert len({c['id'] for c in cases}) == len(cases)
for case in cases:
    validator = Draft202012Validator({**SCHEMA, '$ref': '#/$defs/' + case['schema']}, format_checker=FormatChecker())
    errors = list(validator.iter_errors(case['value']))
    assert (not errors) == case['valid'], (case['id'], [e.message for e in errors])
# Versioning: a receiver ignores members it does not recognise. schemas.json is the
# strict sender profile; the receiver profile is the same schema without the
# closed-object rule. Each case is a message a later revision of the same major
# version might send: the sender profile must refuse it, a receiver must accept it.
def receiver_profile(node):
    if isinstance(node, dict):
        return {k: receiver_profile(v) for k, v in node.items() if not (k == 'additionalProperties' and v is False)}
    if isinstance(node, list):
        return [receiver_profile(v) for v in node]
    return node
RECEIVER = receiver_profile(SCHEMA)
forward = read(ROOT / 'conformance/forward-compatibility-cases.json')
assert len({c['id'] for c in forward}) == len(forward)
for case in forward:
    assert case['receiver'] in {'server', 'client'}, case['id']
    strict = Draft202012Validator({**SCHEMA, '$ref': '#/$defs/' + case['schema']}, format_checker=FormatChecker())
    assert list(strict.iter_errors(case['value'])), (case['id'], 'carries no unrecognised member')
    tolerant = Draft202012Validator({**RECEIVER, '$ref': '#/$defs/' + case['schema']}, format_checker=FormatChecker())
    errors = list(tolerant.iter_errors(case['value']))
    assert not errors, (case['id'], [e.message for e in errors])
# The version is the major version only: a JSON integer, never a string or a fraction.
version = SCHEMA['$defs']['Discovery']['properties']['versions']['items']['properties']['osp_version']
assert version['type'] == 'integer' and version['minimum'] == 0
assert API['info']['version'] == '0'
for required_case in ['discovery-version-string', 'discovery-version-fractional', 'discovery-version-draft-identifier', 'discovery-version-negative']:
    assert any(c['id'] == required_case and not c['valid'] for c in cases), required_case
by_case = {c['id']: c for c in read(ROOT / 'conformance/stateful-cases.json')}
assert by_case['create-ignores-respondent-identity']['expected']['body'] == by_case['create-live']['expected']['body']
for artifact in ['spec/schemas.json', 'spec/openapi.json', 'conformance/discovery.json', 'conformance/discovery-policy-cases.json', 'conformance/schema-cases.json', 'conformance/stateful-cases.json']:
    text = (ROOT / artifact).read_text()
    assert '0.1-draft' not in text.replace('"osp_version": "0.1-draft"', ''), artifact
examples = [('discovery.json', 'Discovery'), ('session-success.json', 'SessionResult'), ('session-not-yet-open.json', 'NoSessionResult'), ('session-annotated.json', 'SessionResult'), ('session-complete-redirect.json', 'SessionResult')]
for filename, name in examples:
    Draft202012Validator({**SCHEMA, '$ref': '#/$defs/' + name}, format_checker=FormatChecker()).validate(read(ROOT / 'conformance' / filename))

expected = {'/v1/sessions/init': {'200','400','401','410'}, '/v1/sessions/advance': {'200','400','401','409','410','422'}, '/v1/sessions/back': {'200','400','401','409','410'}}
for path, statuses in expected.items():
    assert set(API['paths'][path]) == {'post'}
    operation = API['paths'][path]['post']
    assert set(operation['responses']) == statuses
    assert operation['requestBody']['required'] is True
    assert set(operation['requestBody']['content']) == {'application/json'}
    for response in operation['responses'].values():
        assert set(response['content']) == {'application/json'}
        assert response['headers']['Cache-Control']['schema']['const'] == 'no-store'
    # Only init create can answer 200 without a session (fielding window).
    result = 'InitResult' if path.endswith('/init') else 'SessionResult'
    assert operation['responses']['200']['content']['application/json']['schema']['$ref'].endswith('/' + result)
# Standard parameter names: every one but engine is a create-body member, and nothing else is.
STANDARD_PARAMETERS = ['engine', 'survey', 'mode', 'link', 'locale', 'debug_page']
create = SCHEMA['$defs']['CreateRequest']
assert set(create['properties']) == set(STANDARD_PARAMETERS) - {'engine'} and create['required'] == ['survey']
assert create['additionalProperties'] is False
spec_text = (ROOT / 'spec/osp.md').read_text()
for name in STANDARD_PARAMETERS:
    assert f'| `{name}` |' in spec_text, name
assert set(API['paths']['/.well-known/osp-configuration']) == {'get'}
# Server discovery is deferred past v1 (Appendix A); its artifacts stay marked and validated.
assert API['paths']['/.well-known/osp-configuration']['get']['x-osp-status'] == 'deferred'
assert 'Deferred past v1' in SCHEMA['$defs']['Discovery']['description']

# Validate transcript HTTP examples without claiming to execute state transitions.
transcripts = read(ROOT / 'conformance/stateful-cases.json')
for case in transcripts:
    if 'request' not in case: continue
    request, expected_response = case['request'], case['expected']
    operation = API['paths'][request['path']][request['method'].lower()]
    response_spec = operation['responses'][str(expected_response['status'])]
    schema_name = response_spec['content']['application/json']['schema']['$ref'].split('/')[-1]
    Draft202012Validator({**SCHEMA, '$ref': '#/$defs/' + schema_name}).validate(expected_response['body'])
    assert request['headers']['Content-Type'] == 'application/json'
    assert expected_response['headers']['Content-Type'] == 'application/json'
    assert expected_response['headers']['Cache-Control'] == 'no-store'
    if expected_response['status'] == 200:
        request_schema = operation['requestBody']['content']['application/json']['schema']['$ref'].split('/')[-1]
        # A receiver ignores members it does not recognise; what is left must be a valid request.
        ignored = case.get('unrecognised_members', [])
        assert all(member in request['body'] for member in ignored), case['id']
        recognised = {k: v for k, v in request['body'].items() if k not in ignored}
        Draft202012Validator({**SCHEMA, '$ref': '#/$defs/' + request_schema}).validate(recognised)
        # Debug jumps: honoured only in a debug session, where the packet is the requested page.
        body, target = expected_response['body'], request['body'].get('debug_page')
        if target and 'session_token' in body:
            if body['debug']:
                assert body['mode'] != 'live' and body['render_packet']['page_id'] == target, case['id']
            else:
                assert body['render_packet'].get('page_id') != target, case['id']
for required_case in ['debug-jump-create', 'debug-jump-resume', 'debug-page-ignored-live-create', 'debug-page-ignored-live-resume', 'debug-unknown-page']:
    assert any(c['id'] == required_case for c in transcripts), required_case

# No built-in copy: a client must be able to render every fixture from server strings alone.
def text(value):
    return isinstance(value, str) and value.strip() != ''
def check_packet(packet, where):
    actions = packet['actions']
    for action in ('advance', 'back'):
        assert not actions[action] or text(actions.get(action + '_label')), (where, action + '_label')
    assert 'progress' not in packet or text(packet['progress']['text']), (where, 'progress')
    for resource in packet['resources']:
        if resource['kind'] == 'terminate':
            assert text(resource.get('message')), (where, 'terminal text')
        for group in ('choices', 'rows', 'cols', 'items'):
            assert all(text(entry['label']) for entry in resource.get(group, [])), (where, group)
def check_error(body, where):
    assert text(body.get('code')) and text(body.get('message')), (where, 'code and message')
    for entry in body.get('validation', []):
        assert text(entry.get('field')) and text(entry.get('code')) and text(entry.get('message')), (where, entry)
def check_body(body, where):
    if 'render_packet' in body: check_packet(body['render_packet'], where)
    elif 'resources' in body: check_packet(body, where)
    else: check_error(body, where)
for case in cases:
    if case['valid'] and case['schema'] in {'RenderPacket', 'SessionResult', 'NoSessionResult', 'InitResult', 'Error', 'ValidationError'}:
        check_body(case['value'], case['id'])
for filename, name in examples:
    if name != 'Discovery': check_body(read(ROOT / 'conformance' / filename), filename)
# Error code registry: prose table and schema agree, and each transcript uses a code under its status.
registry = {code: int(status) for code, status in re.findall(r'^\| `([a-z_]+)` \| (\d{3}) \|', spec_text, re.M)}
assert set(registry) == set(SCHEMA['$defs']['ErrorCode']['anyOf'][0]['enum']), registry
for code in SCHEMA['$defs']['ValidationCode']['anyOf'][0]['enum']:
    assert f'`{code}`' in spec_text, code
for case in transcripts:
    if 'request' not in case: continue
    body, status = case['expected']['body'], case['expected']['status']
    check_body(body, case['id'])
    assert ('code' in body) == (status != 200), case['id']
    if status != 200 and not body['code'].startswith('x_'):
        assert registry[body['code']] == status, (case['id'], body['code'])

# Annotations: open contents on every resource and on the packet, and never needed to render.
resource_kinds = [ref['$ref'].split('/')[-1] for ref in SCHEMA['$defs']['Resource']['oneOf']]
for name in resource_kinds + ['RenderPacket']:
    assert SCHEMA['$defs'][name]['properties']['annotations'] == {'$ref': '#/$defs/Annotations'}, name
assert 'properties' not in SCHEMA['$defs']['Annotations'] and 'additionalProperties' not in SCHEMA['$defs']['Annotations']
def strip_annotations(packet):
    packet = {k: v for k, v in packet.items() if k != 'annotations'}
    packet['resources'] = [{k: v for k, v in r.items() if k != 'annotations'} for r in packet['resources']]
    return packet
annotated = read(ROOT / 'conformance/session-annotated.json')['render_packet']
bags = [annotated.get('annotations', {})] + [r.get('annotations', {}) for r in annotated['resources']]
assert any(key.startswith('x-unknown/') for bag in bags for key in bag), 'fixture needs an unknown annotation'
canonical = strip_annotations(annotated)
assert canonical != annotated
Draft202012Validator({**SCHEMA, '$ref': '#/$defs/RenderPacket'}).validate(canonical)
check_packet(canonical, 'session-annotated without annotations')
for required_case in ['annotations-pass-through', 'unknown-annotation-canonical-answer', 'annotation-does-not-change-answer-shape']:
    assert any(c['id'] == required_case for c in transcripts), required_case

# Terminal redirect: only on terminate, server-built, absolute https (loopback http for local development).
redirect_owners = [name for name, definition in SCHEMA['$defs'].items() if 'redirect_url' in json.dumps(definition)]
assert redirect_owners == ['terminate'], redirect_owners
assert SCHEMA['$defs']['terminate']['properties']['redirect_url'] == {'$ref': '#/$defs/RedirectUrl'}
assert 'redirect_url' not in SCHEMA['$defs']['terminate']['required']
def check_redirects(body, where):
    packet = body.get('render_packet', body)
    secrets = [body.get('session_token'), packet.get('screen_token')]
    seen = 0
    for resource in packet.get('resources', []):
        if 'redirect_url' not in resource: continue
        url = urlparse(resource['redirect_url'])
        loopback = url.scheme == 'http' and url.hostname in {'localhost', '127.0.0.1', '::1'}
        assert url.scheme == 'https' or loopback, (where, 'scheme')
        assert url.hostname and not url.username and not url.password, (where, 'authority')
        assert not any(secret and secret != 'none' and secret in resource['redirect_url'] for secret in secrets), (where, 'credential in redirect_url')
        assert packet['actions'] == {'advance': False, 'back': False}, (where, 'redirect on a non-terminal packet')
        seen += 1
    return seen
redirects = 0
for case in cases:
    if case['valid'] and case['schema'] in {'RenderPacket', 'SessionResult', 'NoSessionResult', 'InitResult'}:
        redirects += check_redirects(case['value'], case['id'])
    if case['valid'] and case['schema'] == 'Resource' and 'redirect_url' in case['value']:
        redirects += check_redirects({'resources': [case['value']], 'actions': {'advance': False, 'back': False}}, case['id'])
for filename, name in examples:
    if name != 'Discovery': redirects += check_redirects(read(ROOT / 'conformance' / filename), filename)
by_id = {c['id']: c for c in transcripts}
for case in transcripts:
    if 'request' in case and case['expected']['status'] == 200:
        redirects += check_redirects(case['expected']['body'], case['id'])
        assert case['request']['body'].get('link', '\0') not in json.dumps(case['expected']['body']), (case['id'], 'link identifier echoed')
assert redirects >= 10, redirects
for required_case in ['complete-with-redirect', 'resume-terminal-same-redirect', 'screened-out-with-redirect', 'quota-full-with-redirect', 'complete-without-redirect', 'create-closed-with-redirect', 'redirect-client-refuses-unsafe', 'redirect-client-ignores-other-sources']:
    assert required_case in by_id, required_case
# A resumed terminal session answers with the same redirect_url as the response that ended it.
assert by_id['resume-terminal-same-redirect']['expected']['body'] == by_id['complete-with-redirect']['expected']['body']
assert 'redirect_url' not in json.dumps(by_id['complete-without-redirect']['expected']['body'])
for required_case in ['redirect-http-not-loopback', 'redirect-relative', 'redirect-userinfo', 'redirect-javascript-scheme', 'redirect-on-non-terminal-resource']:
    assert any(c['id'] == required_case and not c['valid'] for c in cases), required_case

# Other-specify: only oneOf and manyOf choices may declare it, and only they have the object answer.
choice_refs = {}
for name in resource_kinds:
    for member in ('choices', 'rows', 'cols', 'items'):
        items = SCHEMA['$defs'][name]['properties'].get(member, {}).get('items')
        if items is not None: choice_refs[(name, member)] = items['$ref'].split('/')[-1]
assert {key for key, ref in choice_refs.items() if ref == 'Choice'} == {('oneOf', 'choices'), ('manyOf', 'choices')}, choice_refs
assert set(choice_refs.values()) == {'Choice', 'PlainChoice'}, choice_refs
assert set(SCHEMA['$defs']['Choice']['properties']['otherSpecify']['properties']) == {'prompt', 'required', 'entryTrace'}
assert SCHEMA['$defs']['OtherSpecifyAnswer']['required'] == ['value', 'otherText']
for required_case in ['other-specify-on-orderOf', 'other-specify-on-matrix-row', 'other-specify-answer-missing-text']:
    assert any(c['id'] == required_case and not c['valid'] for c in cases), required_case
for required_case, code in [('other-specify-required-text-missing', 'required'), ('other-specify-object-for-plain-choice', 'invalid_type'), ('other-specify-trace-not-declared', 'invalid_type')]:
    assert by_id[required_case]['expected']['body']['validation'][0]['code'] == code, required_case

# Content markup: authored content in every fixture stays inside the fixed vocabulary, and its URLs are https.
PLAIN_ELEMENTS = {'p', 'br', 'strong', 'em', 'u', 's', 'code', 'pre', 'blockquote', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'ul', 'ol', 'li', 'hr'}
ELEMENT_ATTRIBUTES = {**{tag: set() for tag in PLAIN_ELEMENTS}, 'span': {'style'}, 'a': {'href'}, 'img': {'src', 'alt'}, 'video': {'src', 'controls'}, 'audio': {'src', 'controls'}}
vocabulary = spec_text.split('## Content markup')[1].split('\n## ')[0]
assert all(f'`{tag}`' in vocabulary for tag in ELEMENT_ATTRIBUTES if tag not in {'h2', 'h3', 'h4', 'h5'}), 'vocabulary prose'
def content_url(value):
    url = urlparse(value)
    return bool(url.hostname) and url.username is None and value == value.strip() and (url.scheme == 'https' or (url.scheme == 'http' and url.hostname in {'localhost', '127.0.0.1', '::1'}))
class ContentVocabulary(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.problems, self.seen = [], set()
    def handle_starttag(self, tag, attrs):
        self.seen.add(tag)
        allowed = ELEMENT_ATTRIBUTES.get(tag)
        if allowed is None: return self.problems.append(tag)
        for name, value in attrs:
            if name not in allowed: self.problems.append(f'{tag} {name}')
            elif name in {'href', 'src'} and not content_url(value or ''): self.problems.append(f'{tag} {name} {value}')
            elif name == 'style' and not all(re.fullmatch(r'\s*(color|background-color)\s*:\s*[#\w][\w\s#%.,()/-]*', part) and 'url(' not in part for part in (value or '').rstrip('; ').split(';')): self.problems.append(f'style {value}')
            elif name == 'controls' and value not in (None, '', 'controls'): self.problems.append(f'controls {value}')
        if tag == 'a' and 'href' not in dict(attrs): self.problems.append('a without href')
        if tag in {'img', 'video', 'audio'} and 'src' not in dict(attrs): self.problems.append(f'{tag} without src')
    def handle_startendtag(self, tag, attrs): self.handle_starttag(tag, attrs)
    def handle_endtag(self, tag):
        if tag not in ELEMENT_ATTRIBUTES: self.problems.append('/' + tag)
    def handle_comment(self, data): self.problems.append('comment')
    def handle_decl(self, decl): self.problems.append('declaration')
    def handle_pi(self, data): self.problems.append('processing instruction')
    def unknown_decl(self, data): self.problems.append('declaration')
def content_problems(value):
    parser = ContentVocabulary()
    parser.feed(value); parser.close()
    return parser.problems, parser.seen
def content_fields(node):
    if isinstance(node, dict):
        if node.get('kind') in resource_kinds:
            yield from (node[field] for field in ('content', 'prompt', 'instructions', 'leftLabel', 'rightLabel') if isinstance(node.get(field), str))
            if node['kind'] == 'terminate' and isinstance(node.get('message'), str): yield node['message']
            if isinstance(node.get('noAnswer'), dict) and isinstance(node['noAnswer'].get('label'), str): yield node['noAnswer']['label']
            for group in ('choices', 'rows', 'cols', 'items'):
                entries = node.get(group)
                for entry in entries if isinstance(entries, list) else ():
                    if not isinstance(entry, dict): continue
                    if isinstance(entry.get('label'), str): yield entry['label']
                    if isinstance(entry.get('otherSpecify'), dict) and isinstance(entry['otherSpecify'].get('prompt'), str): yield entry['otherSpecify']['prompt']
        for value in node.values(): yield from content_fields(value)
    elif isinstance(node, list):
        for value in node: yield from content_fields(value)
content_checked = 0
for path in sorted((ROOT / 'conformance').glob('*.json')):
    for value in content_fields(read(path)):
        assert not content_problems(value)[0], (path.name, value, content_problems(value)[0])
        content_checked += 1
markup_case = next(c for c in cases if c['id'] == 'resource-present-content-markup')
assert markup_case['valid'] and set(ELEMENT_ATTRIBUTES) - content_problems(markup_case['value']['content'])[1] <= {'h1', 'h3', 'h4', 'h5', 'h6'}, 'markup fixture must exercise the vocabulary'
for refused in ['<script>x</script>', '<p onclick="x">x</p>', '<a href="javascript:x">x</a>', '<a href="/relative">x</a>', '<a>x</a>', '<img src="http://media.example/x" alt="x">', '<img src="data:image/png;base64,AAAA" alt="x">',
                '<span style="position: fixed">x</span>', '<span style="color: red; background-image: url(https://media.example/x)">x</span>', '<span class="x">x</span>', '<div>x</div>', '<table><tr><td>x</td></tr></table>', '<iframe src="https://media.example/x"></iframe>', '<video src="https://media.example/x" autoplay></video>', '<!-- x -->']:
    assert content_problems(refused)[0], refused
for removed in ['image', 'video', 'audio', 'file']:
    assert removed not in SCHEMA['$defs'] and removed not in resource_kinds, removed
    assert any(c['id'] == 'resource-removed-kind-' + removed and not c['valid'] for c in cases), removed

# Policy test vectors check trust decisions on synthetic URLs, never make requests.
def discovery_policy(case):
    document = case['document']
    identity = urlparse(case['expected_identity'])
    if document['server_identity'] != case['expected_identity']: return False
    if identity.username or identity.password or identity.path != '/' or identity.query or identity.fragment: return False
    local = case.get('local_development', False) and identity.hostname in {'localhost', '127.0.0.1', '::1'}
    if identity.scheme != 'https' and not (local and identity.scheme == 'http'): return False
    def origin(url):
        return (url.scheme, url.hostname, url.port or (443 if url.scheme == 'https' else 80))
    if case.get('redirect', False): return False
    if origin(urlparse(case['fetched_from'])) != origin(identity): return False
    versions = document['versions']
    if len({v['osp_version'] for v in versions}) != len(versions): return False
    for version in versions:
        for endpoint in version['endpoints'].values():
            parsed = urlparse(endpoint)
            if origin(parsed) != origin(identity) or parsed.username or parsed.password or parsed.query or parsed.fragment: return False
    return True
policies = read(ROOT / 'conformance/discovery-policy-cases.json')
for case in policies:
    assert discovery_policy(case) == case['valid'], case['id']

# Local Markdown links, including anchors; external links are intentionally offline.
links = 0
for path in ROOT.rglob('*.md'):
    for link in re.findall(r'\]\(([^)]+)\)', path.read_text()):
        if urlparse(link).scheme: continue
        filepart, _, fragment = link.partition('#')
        target = (path.parent / filepart).resolve() if filepart else path
        assert target.is_relative_to(ROOT) and target.is_file(), (path, link)
        if fragment:
            headings = re.findall(r'^#+\s+(.+)$', target.read_text(), re.M)
            anchors = [re.sub(r'[^\w\- ]', '', h.lower()).replace(' ', '-') for h in headings]
            assert fragment in anchors, (path, link)
        links += 1
print(f'PASS: OpenAPI 3.1, schema metaschema and all local refs; {len(cases)} schema fixtures; {len(forward)} forward-compatibility fixtures; {len(examples)} standalone examples; {len(policies)} discovery policy fixtures; HTTP contract and {len(transcripts)} transcript-document checks; {content_checked} content fields within the markup vocabulary; {links} local links.')
print('Stateful transcript cases are declarative review evidence, not executed runtime conformance.')
