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
# A case for an answer targets its own answer shape, such as OtherSpecifyAnswer, and not
# AdvanceRequest: the Answer union admits any object, because a custom answer can be one
# (CustomAnswer, D10), so inside a request the strict profile accepts an object answer
# whatever its members (osp.md, Typed resources and answers). If the union is ever tied
# to the resource's kind, this fails, and such a case should target the request again.
answer_shapes = {ref['$ref'].split('/')[-1] for ref in SCHEMA['$defs']['Answer']['anyOf'] if '$ref' in ref}
answer_forward = [case for case in forward if case['schema'] in answer_shapes]
assert answer_forward, 'an answer needs a forward-compatibility case'
for case in answer_forward:
    request = {'screen_token': 'example-screen', 'answers': {'Q': case['value']}}
    assert Draft202012Validator({**SCHEMA, '$ref': '#/$defs/AdvanceRequest'}).is_valid(request), (case['id'], 'target AdvanceRequest again')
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
examples = [('discovery.json', 'Discovery'), ('session-success.json', 'SessionResult'), ('session-not-yet-open.json', 'NoSessionResult'), ('session-annotated.json', 'SessionResult'), ('session-complete-redirect.json', 'SessionResult'), ('session-custom.json', 'SessionResult'), ('session-confirmation.json', 'SessionResult')]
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
def prose(section):  # a section's text with its line breaks folded, so reflowing it changes nothing
    return ' '.join(section.split())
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
    if 'text' in packet.get('progress', {}):
        assert text(packet['progress']['text']), (where, 'progress')
    inputs = {r['name'] for r in packet['resources'] if r['kind'] not in ('present', 'terminate')}
    for prompt in packet.get('confirmation', []):
        assert prompt['field'] in inputs and text(prompt['message']), (where, 'confirmation')
    for resource in packet['resources']:
        if resource['kind'] == 'terminate':
            assert text(resource.get('message')), (where, 'terminal text')
        for group in ('choices', 'rows', 'columns', 'items', 'markers', 'optOut'):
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
# Validate the actual walkthrough a reader copies. Independently valid JSON
# bodies can still refer to the wrong screen, field or choice.
readme = (ROOT / 'README.md').read_text()
walkthrough = readme.split('## One answer, one new screen\n', 1)[1].split('\n## ', 1)[0]
exchange = [json.loads(body) for body in re.findall(r'^```json\n(.*?)\n```$', walkthrough, re.M | re.S)]
for name, body in zip(('CreateRequest', 'SessionResult', 'AdvanceRequest', 'SessionResult'), exchange, strict=True):
    Draft202012Validator({**SCHEMA, '$ref': '#/$defs/' + name}, format_checker=FormatChecker()).validate(body)
    if name == 'SessionResult':
        check_body(body, 'README.md')
create, first, advance, second = exchange
initial, following = first['render_packet'], second['render_packet']
assert create['mode'] == first['mode'] == second['mode']
assert initial['actions']['advance'] and initial['screen_token'] == advance['screen_token']
assert following['screen_token'] != initial['screen_token']
assert following['screen_index'] == initial['screen_index'] + 1
question, = initial['resources']
followup, = following['resources']
assert set(advance['answers']) == {question['name']}
selected, = [c for c in question['choices'] if c['value'] == advance['answers'][question['name']]]
assert selected['label'] in followup['prompt'], 'README.md: the selected label should appear in the next prompt'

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

# Check the write-in boundary on both standalone choices and group members.
other = {'value': 1, 'label': 'Other', 'otherSpecify': {'required': True}}
for name in resource_kinds:
    for member in ('choices', 'rows', 'columns', 'items'):
        shape = SCHEMA['$defs'][name]['properties'].get(member)
        if not shape: continue
        validator = Draft202012Validator({**SCHEMA, **shape})
        permits_write_in = name in ('oneOf', 'manyOf', 'orderOf')
        assert validator.is_valid([other]) == permits_write_in, (name, member)
        assert validator.is_valid([{'label': 'Group', 'choices': [other]}]) == permits_write_in, (name, member)
assert set(SCHEMA['$defs']['Choice']['properties']['otherSpecify']['properties']) == {'prompt', 'required', 'entryTrace'}
assert SCHEMA['$defs']['OtherSpecifyAnswer']['required'] == ['value', 'otherText']
for required_case in ['other-specify-on-cardSort', 'other-specify-on-matrix-row', 'other-specify-answer-missing-text']:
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
def entry_content(entry):
    if not isinstance(entry, dict): return
    for field in ('label', 'leftLabel', 'rightLabel', 'content'):
        if isinstance(entry.get(field), str): yield entry[field]
    if isinstance(entry.get('otherSpecify'), dict) and isinstance(entry['otherSpecify'].get('prompt'), str):
        yield entry['otherSpecify']['prompt']
    for child in entry.get('choices', []): yield from entry_content(child)

def content_fields(node):
    if isinstance(node, dict):
        if node.get('kind') in resource_kinds:
            yield from (node[field] for field in ('content', 'prompt', 'instructions', 'mostLabel', 'leastLabel') if isinstance(node.get(field), str))
            if node['kind'] == 'terminate' and isinstance(node.get('message'), str): yield node['message']
            if isinstance(node.get('noAnswer'), dict) and isinstance(node['noAnswer'].get('label'), str): yield node['noAnswer']['label']
            for group in ('choices', 'rows', 'columns', 'items', 'markers', 'optOut', 'segments'):
                entries = node.get(group, [])
                if not isinstance(entries, list): continue
                for entry in entries:
                    yield from entry_content(entry)
        for value in node.values(): yield from content_fields(value)
    elif isinstance(node, list):
        for value in node: yield from content_fields(value)
content_checked = 0
documents = [(path.name, read(path)) for path in sorted((ROOT / 'conformance').glob('*.json'))]
for filename, document in [*documents, ('README.md', exchange)]:
    for value in content_fields(document):
        assert not content_problems(value)[0], (filename, value, content_problems(value)[0])
        content_checked += 1
markup_case = next(c for c in cases if c['id'] == 'resource-present-content-markup')
assert markup_case['valid'] and set(ELEMENT_ATTRIBUTES) - content_problems(markup_case['value']['content'])[1] <= {'h1', 'h3', 'h4', 'h5', 'h6'}, 'markup fixture must exercise the vocabulary'
for refused in ['<script>x</script>', '<p onclick="x">x</p>', '<a href="javascript:x">x</a>', '<a href="/relative">x</a>', '<a>x</a>', '<img src="http://media.example/x" alt="x">', '<img src="data:image/png;base64,AAAA" alt="x">',
                '<span style="position: fixed">x</span>', '<span style="color: red; background-image: url(https://media.example/x)">x</span>', '<span class="x">x</span>', '<div>x</div>', '<table><tr><td>x</td></tr></table>', '<iframe src="https://media.example/x"></iframe>', '<video src="https://media.example/x" autoplay></video>', '<!-- x -->']:
    assert content_problems(refused)[0], refused
for removed in ['image', 'video', 'audio', 'file']:
    assert removed not in SCHEMA['$defs'] and removed not in resource_kinds, removed
    assert any(c['id'] == 'resource-removed-kind-' + removed and not c['valid'] for c in cases), removed

# Time, text grid and custom resources: every kind is listed everywhere a kind is, each
# fixture resource keeps the rules the specification states beyond its shape, and each
# transcript's outcome follows from its resource and the validation codes the
# specification names for that kind.
NEW_KINDS = ['time', 'textGrid', 'custom']
discovery_kinds = SCHEMA['$defs']['Discovery']['properties']['versions']['items']['properties']['resource_types']['items']['enum']
assert discovery_kinds == resource_kinds and read(ROOT / 'conformance/discovery.json')['versions'][0]['resource_types'] == resource_kinds, discovery_kinds
for kind in NEW_KINDS:
    assert kind in resource_kinds and f'| `{kind}` |' in spec_text, kind
TIME_FORM = r'([01][0-9]|2[0-3])(:[0-5][0-9]){0,2}'
TIME_LIKE = r'[0-9]{2}(:[0-9]{2}){0,2}'  # the form a no-answer code may not have, valid time or not
PRECISION_PARTS = {'hour': 1, 'minute': 2, 'second': 3}
assert SCHEMA['$defs']['TimeAnswer']['pattern'] == '^' + TIME_FORM + '$'
assert SCHEMA['$defs']['time']['properties']['precision']['enum'] == list(PRECISION_PARTS)
# The sender profile refuses a time no-answer code of that form, as the specification says.
time_no_answer = SCHEMA['$defs']['time']['properties']['noAnswer']['allOf']
assert time_no_answer == [{'$ref': '#/$defs/NoAnswer'}, {'properties': {'code': {'not': {'pattern': '^' + TIME_LIKE + '$'}}}}], time_no_answer
# A custom answer is valid against one schema built from the resource's outputs. A shape
# rule failing is invalid_type; otherwise the failing keyword names the code.
SHAPE_KEYWORDS = {'type', 'required', 'additionalProperties'}
KEYWORD_CODES = {'minimum': 'out_of_range', 'maximum': 'out_of_range', 'minItems': 'too_few', 'maxItems': 'too_many', 'enum': 'invalid_choice', 'minLength': 'constraint_failed', 'maxLength': 'constraint_failed'}
subset = set().union(*(branch['properties'] for branch in SCHEMA['$defs']['OutputSchema']['oneOf']))
assert subset == {'type', 'required', 'items', 'properties'} | set(KEYWORD_CODES), subset
assert sorted(branch['properties']['type']['const'] for branch in SCHEMA['$defs']['OutputSchema']['oneOf']) == ['array', 'boolean', 'integer', 'number', 'object', 'string']
for keyword in subset:
    assert f'`{keyword}`' in spec_text.split('### Custom resources')[1].split('\n## ')[0], keyword
def outputs_schema(outputs):
    return {'type': 'object', 'properties': outputs, 'required': list(outputs), 'additionalProperties': False}
def check_output_schema(schema, where):
    Draft202012Validator.check_schema(schema)
    for low, high in (('minimum', 'maximum'), ('minLength', 'maxLength'), ('minItems', 'maxItems')):
        assert schema.get(low, float('-inf')) <= schema.get(high, float('inf')), (where, low, high)
    assert set(schema.get('required', [])) <= set(schema.get('properties', {})), (where, 'required')
    for child in list(schema.get('properties', {}).values()) + ([schema['items']] if 'items' in schema else []):
        check_output_schema(child, where)
def resources_of(node):
    if isinstance(node, dict):
        if node.get('kind') in NEW_KINDS: yield node
        for value in node.values(): yield from resources_of(value)
    elif isinstance(node, list):
        for value in node: yield from resources_of(value)
def strings_of(node):
    if isinstance(node, str): yield node
    elif isinstance(node, dict):
        for value in node.values(): yield from strings_of(value)
    elif isinstance(node, list):
        for value in node: yield from strings_of(value)
def leaves(entries):
    for entry in entries:
        if 'choices' in entry: yield from entry['choices']
        else: yield entry

def axis_keys(entries):
    return {entry.get('answerKey', entry['value']) for entry in leaves(entries)}

positives = [c['value'] for c in cases if c['valid']] + [read(ROOT / 'conformance' / f) for f, _ in examples] + forward + transcripts
seen_kinds = set()
for resource in (r for node in positives for r in resources_of(node)):
    seen_kinds.add(resource['kind'])
    if resource['kind'] == 'textGrid':
        for axis in ('rows', 'columns'):
            entries = resource.get(axis, [])
            keys = axis_keys(entries)
            assert all(isinstance(k, str) for k in keys)
            assert len(keys) == len(list(leaves(entries))), (resource['name'], axis)
    if resource['kind'] == 'time' and 'noAnswer' in resource:
        assert not re.fullmatch(TIME_LIKE, resource['noAnswer']['code']), (resource['name'], 'noAnswer code has the form of a time')
    if resource['kind'] == 'custom':
        Draft202012Validator.check_schema(outputs_schema(resource['outputs']))
        if 'initial' in resource:
            Draft202012Validator(outputs_schema(resource['outputs'])).validate(resource['initial'])
        for name, schema in resource['outputs'].items():
            check_output_schema(schema, (resource['name'], name))
        # A URL in a prop is held to the scheme rule for content URLs, so every prop
        # value in a fixture that names a scheme is one a component may load.
        for value in strings_of(resource.get('props', {})):
            if re.match(r'[A-Za-z][A-Za-z0-9+.-]*:', value):
                assert content_url(value), (resource['name'], 'prop URL', value)
assert seen_kinds == set(NEW_KINDS), seen_kinds
def has_no_answer(resource, answer):
    return 'noAnswer' in resource and answer == resource['noAnswer']['code']
def time_codes(resource, answer):
    if not isinstance(answer, str): return {'invalid_type'}
    if has_no_answer(resource, answer): return set()
    if re.fullmatch(TIME_FORM, answer) and answer.count(':') + 1 == PRECISION_PARTS[resource['precision']]: return set()
    return {'invalid_format'}
def text_grid_codes(resource, answer):
    if has_no_answer(resource, answer): return set()
    if not isinstance(answer, dict): return {'invalid_type'}
    rows = axis_keys(resource['rows'])
    cols = axis_keys(resource['columns']) if 'columns' in resource else None
    codes = set()
    for row, cells in answer.items():
        if row not in rows: codes.add('invalid_choice')
        if cols is None: cells = {None: cells}
        elif cells is None: continue
        elif not isinstance(cells, dict):
            codes.add('invalid_type')
            continue
        for col, cell in cells.items():
            if cols is not None and col not in cols: codes.add('invalid_choice')
            if cell is not None and not isinstance(cell, str): codes.add('invalid_type')
    return codes
def custom_codes(resource, answer):
    failing = {error.validator for error in Draft202012Validator(outputs_schema(resource['outputs'])).iter_errors(answer)}
    return {'invalid_type'} if failing & SHAPE_KEYWORDS else {KEYWORD_CODES[keyword] for keyword in failing}
ANSWER_CODES = {'time': time_codes, 'textGrid': text_grid_codes, 'custom': custom_codes}
# Each transcript names its resource fixture and, when its outcome rests on a rule the
# packet does not disclose (a bound, a required cell, a further rule), that rule's code.
NEW_KIND_TRANSCRIPTS = {
    'time-accepted': ('resource-time', None), 'time-no-answer-code': ('resource-time-second-noAnswer', None),
    'time-wrong-precision': ('resource-time', None), 'time-locale-format': ('resource-time', None),
    'time-not-a-string': ('resource-time', None), 'time-null': ('resource-time', None), 'time-out-of-range': ('resource-time', 'out_of_range'),
    'text-grid-accepted': ('resource-textGrid', None), 'text-grid-rows-only-accepted': ('resource-textGrid-rows-only', None),
    'text-grid-no-answer': ('resource-textGrid-rows-only', None), 'text-grid-unknown-column': ('resource-textGrid', None),
    'text-grid-cell-not-text': ('resource-textGrid', None), 'text-grid-object-for-cell': ('resource-textGrid-rows-only', None), 'text-grid-null': ('resource-textGrid', None),
    'text-grid-required-cell-blank': ('resource-textGrid', 'required'),
    'text-grid-all-blank': ('resource-textGrid', None), 'text-grid-all-blank-required': ('resource-textGrid', 'required'),
    'text-grid-unoffered-row-blank': ('resource-textGrid', None), 'text-grid-blank-text-for-row': ('resource-textGrid', None),
    'custom-outputs-accepted': ('resource-custom', None), 'custom-output-missing': ('resource-custom', None),
    'custom-undeclared-output': ('resource-custom', None), 'custom-output-wrong-type': ('resource-custom', None),
    'custom-output-null': ('resource-custom', None), 'custom-null': ('resource-custom', None), 'custom-nested-required-missing': ('resource-custom', None),
    'custom-output-out-of-range': ('resource-custom', None), 'custom-output-too-many': ('resource-custom', None),
    'custom-output-not-in-enum': ('resource-custom', None), 'custom-several-failures': ('resource-custom', None),
    'custom-no-answer': ('resource-custom', 'required'), 'custom-server-rule': ('resource-custom', 'constraint_failed'),
}
named = {c['id'] for c in transcripts if 'request' in c and c['id'].startswith(('time-', 'text-grid-', 'custom-'))}
assert named == set(NEW_KIND_TRANSCRIPTS), named ^ set(NEW_KIND_TRANSCRIPTS)
codes_seen = {kind: set() for kind in NEW_KINDS}
by_case_id = {c['id']: c for c in cases}
for transcript_id, (fixture, rule) in NEW_KIND_TRANSCRIPTS.items():
    resource, transcript = by_case_id[fixture]['value'], by_id[transcript_id]
    assert by_case_id[fixture]['valid'] and fixture in transcript['given'], transcript_id
    answers, expected = transcript['request']['body']['answers'], transcript['expected']
    codes = ANSWER_CODES[resource['kind']](resource, answers[resource['name']]) if resource['name'] in answers else set()
    if not codes and rule is None:
        assert expected['status'] == 200, transcript_id
        continue
    assert expected['status'] == 422 and len(expected['body']['validation']) == 1, transcript_id
    entry = expected['body']['validation'][0]
    assert entry['field'] == resource['name'] and entry['code'] in (codes or {rule}), (transcript_id, entry['code'], codes or rule)
    codes_seen[resource['kind']].add(entry['code'])
assert codes_seen == {'time': {'invalid_type', 'invalid_format', 'out_of_range'}, 'textGrid': {'invalid_type', 'invalid_choice', 'required'},
                      'custom': {'invalid_type', 'out_of_range', 'too_many', 'invalid_choice', 'required', 'constraint_failed'}}, codes_seen
for required_case in ['time-missing-precision', 'scalar-type-time', 'time-no-answer-code-is-a-time', 'time-no-answer-code-is-an-hour',
                      'time-no-answer-code-has-time-form', 'text-grid-empty-columns', 'other-specify-on-textGrid-row', 'custom-missing-component',
                      'custom-component-white-space', 'custom-empty-outputs', 'custom-output-outside-subset', 'output-schema-pattern',
                      'output-schema-minimum-on-string', 'time-answer-zone', 'time-answer-24', 'text-grid-answer-mixed-forms', 'custom-answer-empty']:
    assert any(c['id'] == required_case and not c['valid'] for c in cases), required_case
for required_case in ['custom-client-missing-component', 'custom-client-outputs-differ', 'custom-client-outputs-match-in-any-member-order',
                      'custom-client-answer-check-fails', 'custom-client-props-are-data', 'custom-client-props-do-not-fit',
                      'custom-client-unrecognised-output-keyword', 'text-grid-client-all-blank']:
    assert required_case in by_id, required_case
# A text grid whose every cell is blank is no answer: a client leaves it out, and a server
# treats an object of blank cells exactly as omitted, so its outcome is the omission
# outcome, accepted with no answer kept, or required where an answer is needed.
# Membership and shape come first: the rule applies only to an answer whose keys were all
# offered and whose rows and cells all take the right form.
def text_grid_cells(resource, answer):
    for row in answer.values():
        if 'columns' not in resource: yield row
        elif isinstance(row, dict): yield from row.values()
        elif row is not None: yield row
def text_grid_cells_blank(resource, answer):
    return isinstance(answer, dict) and all(cell is None or (isinstance(cell, str) and not cell.strip()) for cell in text_grid_cells(resource, answer))
def text_grid_all_blank(resource, answer):
    return text_grid_cells_blank(resource, answer) and not text_grid_codes(resource, answer)
blank_grids, rejected_blank_grids = set(), set()
for transcript_id, (fixture, rule) in NEW_KIND_TRANSCRIPTS.items():
    resource, transcript = by_case_id[fixture]['value'], by_id[transcript_id]
    answer = transcript['request']['body']['answers'].get(resource['name'])
    if resource['kind'] != 'textGrid' or not text_grid_cells_blank(resource, answer): continue
    expected = transcript['expected']
    if not text_grid_all_blank(resource, answer):
        # Every cell it holds is blank, yet a key was not offered or a row or cell has the
        # wrong form: rejected for that, never taken as no answer, even when optional.
        rejected_blank_grids.add(transcript_id)
        assert rule is None and 'optional' in transcript['given'], transcript_id
        assert expected['status'] == 422 and expected['body']['validation'][0]['code'] in text_grid_codes(resource, answer), transcript_id
        continue
    blank_grids.add(transcript_id)
    assert rule in (None, 'required'), transcript_id
    assert (expected['status'] == 200) == (rule is None), transcript_id
assert blank_grids == {'text-grid-all-blank', 'text-grid-all-blank-required'}, blank_grids
assert rejected_blank_grids == {'text-grid-unoffered-row-blank', 'text-grid-blank-text-for-row'}, rejected_blank_grids
assert {by_id[t]['expected']['body']['validation'][0]['code'] for t in rejected_blank_grids} == {'invalid_choice', 'invalid_type'}
text_grid_section = prose(spec_text.split('### Text grid answers')[1].split('\n### ')[0])
assert 'Membership and shape come first' in text_grid_section and 'before the every-cell-blank rule' in text_grid_section
# A server keeps every blank cell as null, whichever form it was sent in.
assert 'MUST keep every blank cell as `null`, whichever form it was sent in' in text_grid_section
for transcript_id in ['text-grid-accepted', 'text-grid-rows-only-accepted']:
    assert any('stored as null' in line for line in by_id[transcript_id]['expected']['assertions']), transcript_id
assert 'resource-textGrid' in by_id['text-grid-client-all-blank']['given']
assert by_id['text-grid-all-blank']['expected']['body'] == by_id['text-grid-accepted']['expected']['body']
# Props fit a component only when they are valid against the props schema it is declared
# with: null where the schema calls for a string does not fit, and a string there does.
props_case = by_id['custom-client-props-do-not-fit']
declared_props, fixture_props = props_case['declared_props'], by_case_id['resource-custom']['value']['props']
Draft202012Validator.check_schema(declared_props)
assert 'resource-custom' in props_case['given'], props_case['id']
assert [list(error.absolute_path) for error in Draft202012Validator(declared_props).iter_errors(fixture_props)] == [['startRegion']], props_case['id']
assert Draft202012Validator(declared_props).is_valid({**fixture_props, 'startRegion': 'brand-a'}), props_case['id']
# A server does not interpret props, so the component is bound by the client's scheme
# rule for content URLs: it loads or navigates to a URL from a prop only when it is an
# absolute https: URL (loopback http: apart) and never repairs one. The props-are-data
# transcript holds it to that, with a fixture picture URL that keeps the rule.
custom_section = prose(spec_text.split('### Custom resources')[1].split('\n## ')[0])
assert ('MUST NOT load or navigate to a URL taken from a prop unless the URL is absolute and its scheme is `https:`, '
        'the loopback `http:` exception of [Content markup](#content-markup) apart, and MUST NOT repair such a value') in custom_section
assert 'when it or its component fetches a URL from a prop' in custom_section
props_are_data = by_id['custom-client-props-are-data']
assert 'resource-custom' in props_are_data['given'] and content_url(fixture_props['image']), props_are_data['id']
assert any(all(term in line for term in ('https:', 'loopback', 'data:', 'javascript:', 'relative', 'navigates', 'repair'))
           for line in props_are_data['assertions']), props_are_data['id']
assert 'Custom resources' in prose(spec_text.split('## Content and privacy')[1].split('\n## ')[0])
# Output names are non-empty; a member name inside a nested properties may be any string.
assert SCHEMA['$defs']['custom']['properties']['outputs']['propertyNames'] == {'minLength': 1}
assert 'each output name, a non-empty string' in spec_text.split('### Custom resources')[1].split('\n## ')[0]
assert any(c['id'] == 'custom-empty-output-name' and not c['valid'] for c in cases)
assert any(c['id'] == 'output-schema-nested-empty-name' and c['valid'] for c in cases)
# A custom answer is closed at its top level: the rule that a receiver ignores members it
# does not recognise covers members whose names this specification sets, not the outputs
# a resource declares, so a server rejects an undeclared member instead of ignoring it.
versioning_section = prose(re.split(r'\n#+ ', spec_text.split('### Versioning')[1])[0])
d01 = prose(next(line for line in (ROOT / 'spec/issues.md').read_text().splitlines() if line.startswith('| D01 |')))
for where, text in [('Versioning', versioning_section), ('D01', d01)]:
    assert '`custom` answer is closed at its top level' in text, where
    assert 'a server rejects a member that is not a declared output (`invalid_type`) instead of ignoring it' in text, where
assert by_id['custom-undeclared-output']['expected']['body']['validation'][0]['code'] == 'invalid_type'
# A component's declared outputs match a resource's when they are equal as JSON Schema
# compares instances: objects in any member order, arrays in order, numbers by value,
# and a boolean never equal to a number.
def json_equal(a, b):
    if isinstance(a, bool) or isinstance(b, bool): return type(a) is type(b) and a == b
    if isinstance(a, (int, float)) and isinstance(b, (int, float)): return a == b
    if isinstance(a, dict) and isinstance(b, dict): return a.keys() == b.keys() and all(json_equal(a[k], b[k]) for k in a)
    if isinstance(a, list) and isinstance(b, list): return len(a) == len(b) and all(json_equal(x, y) for x, y in zip(a, b))
    return type(a) is type(b) and a == b
assert json_equal({'a': [1, {'b': 2.0}]}, {'a': [1.0, {'b': 2}]}) and not json_equal([1, 2], [2, 1]) and not json_equal(True, 1) and not json_equal({'a': 1}, {'a': 1, 'b': 1})
for case_id, matches in [('custom-client-outputs-differ', False), ('custom-client-outputs-match-in-any-member-order', True)]:
    declared = by_id[case_id]['declared_outputs']
    check_output_schema(outputs_schema(declared), case_id)
    assert 'resource-custom' in by_id[case_id]['given'], case_id
    assert json_equal(declared, by_case_id['resource-custom']['value']['outputs']) == matches, case_id
# The outputs are compared as received: a keyword the client does not recognise stays in,
# so they do not match a declaration without it, although they would once it was dropped.
def recognised_only(schema):
    kept = {k: v for k, v in schema.items() if k in subset}
    if 'items' in kept: kept['items'] = recognised_only(kept['items'])
    if 'properties' in kept: kept['properties'] = {name: recognised_only(child) for name, child in kept['properties'].items()}
    return kept
keyword_case = by_id['custom-client-unrecognised-output-keyword']
received = next(c for c in forward if c['id'] == 'custom-output-schema-unrecognised-keyword')['value']['outputs']
assert 'custom-output-schema-unrecognised-keyword' in keyword_case['given'], keyword_case['id']
declared = keyword_case['declared_outputs']
check_output_schema(outputs_schema(declared), keyword_case['id'])
assert all(Draft202012Validator({**SCHEMA, '$ref': '#/$defs/OutputSchema'}).is_valid(schema) for schema in declared.values()), keyword_case['id']
assert not json_equal(declared, received), keyword_case['id']
assert json_equal(declared, {name: recognised_only(schema) for name, schema in received.items()}), keyword_case['id']
# A top-level null is never an answer to these kinds: it is invalid_type, even for an optional question.
for transcript_id in ['time-null', 'text-grid-null', 'custom-null']:
    assert list(by_id[transcript_id]['request']['body']['answers'].values()) == [None], transcript_id
    assert by_id[transcript_id]['expected']['body']['validation'][0]['code'] == 'invalid_type', transcript_id

# Both representations of a blank optional checkbox have the same outcome.
assert by_id['checkbox-empty']['expected'] == by_id['checkbox-omitted']['expected']

# Check the proposed answers against their actual screen, including the retry and
# resume that must preserve a pending confirmation and the revalidation after edits.
pending = read(ROOT / 'conformance/session-confirmation.json')
review = by_id['confirm-custom']
for case_id in ('confirm-custom', 'confirm-replay', 'confirm-resume'):
    assert by_id[case_id]['expected']['body'] == pending
assert review['request'] == by_id['confirm-replay']['request']
packet = pending['render_packet']
component, = packet['resources']
assert component['initial'] == review['request']['body']['answers'][component['name']]
assert packet['screen_token'] != review['request']['body']['screen_token']
for case_id in ('confirm-unchanged', 'confirm-edited', 'confirm-invalid', 'confirm-missing'):
    case = by_id[case_id]
    body = case['request']['body']
    assert body['screen_token'] == packet['screen_token']
    assert body.get('idempotency_key') != review['request']['body']['idempotency_key']
    errors = custom_codes(component, body['answers'][component['name']])
    expected = case['expected']
    if 'confirm' not in body:
        assert expected['status'] == 400
    elif errors:
        assert expected['status'] == 422 and expected['body']['validation'][0]['code'] in errors
    else:
        assert expected['status'] == 200

# Membership is typed. In particular False is not the number zero.
grid = by_case_id['numeric-grid']['value']
for case_id in ('opt-out-valid', 'opt-out-conflict', 'opt-out-wrong-type'):
    case = by_id[case_id]
    body = case['request']['body']
    selected = body['optOut'][grid['name']]
    offered = any(json_equal(selected, option['value']) for option in grid['optOut'])
    conflict = grid['name'] in body['answers']
    code = 'invalid_type' if conflict else None if offered else 'invalid_choice'
    assert case['expected']['status'] == (422 if code else 200)
    if code: assert case['expected']['body']['validation'][0]['code'] == code

restored, = by_id['back-restores-grid']['expected']['body']['render_packet']['resources']
assert json_equal(restored, dict(grid, initialOptOut=by_id['opt-out-valid']['request']['body']['optOut'][grid['name']]))
for case_id in ('grid-flat', 'grid-sum'):
    case = by_id[case_id]
    cells = case['request']['body']['answers'][grid['name']]
    assert cells.keys() == axis_keys(grid['rows'])
    correct = sum(cells.values()) == grid['matrixAnswer']['columnSum']['target']
    assert case['expected']['status'] == (200 if correct else 422)

rank = by_case_id['rank-write-in']['value']
for case_id in ('rank-write-in-valid', 'rank-missing-write-in'):
    case = by_id[case_id]
    picks = case['request']['body']['answers'][rank['name']]
    values = [pick['value'] if isinstance(pick, dict) else pick for pick in picks]
    assert rank['min'] <= len(picks) <= rank['max']
    missing = False
    for value, pick in zip(values, picks):
        choice, = [c for c in leaves(rank['choices']) if json_equal(c['value'], value)]
        if choice.get('otherSpecify', {}).get('required'):
            missing |= not isinstance(pick, dict) or not pick.get('otherText', '').strip()
    assert case['expected']['status'] == (422 if missing else 200)
    if missing: assert case['expected']['body']['validation'][0]['code'] == 'required'

passage = by_case_id['highlight']['value']
units = [segment['key'] for segment in passage['segments'] if 'key' in segment]
assert len(units) == len(set(units)) >= 2
for case_id in ('highlight-valid', 'highlight-bad-marker', 'highlight-bad-unit'):
    case = by_id[case_id]
    answer = case['request']['body']['answers'][passage['name']]
    offered = all(unit in units and any(json_equal(value, marker['value']) for marker in passage['markers'])
                  for unit, value in answer.items())
    assert case['expected']['status'] == (200 if offered else 422)
    if not offered: assert case['expected']['body']['validation'][0]['code'] == 'invalid_choice'

upload = API['paths']['/v1/sessions/recordings']['post']
form = upload['requestBody']['content']['multipart/form-data']['schema']
assert upload['security'] == [{'SessionBearer': []}]
assert set(upload['responses']) == {'200', '400', '401', '409', '410', '422'}
for response in upload['responses'].values():
    assert response['headers']['Cache-Control']['schema']['const'] == 'no-store'
assert upload['responses']['200']['content']['application/json']['schema']['$ref'].endswith('/RecordingResult')
clip = by_case_id['recording-audio']['value']
parts = {'field': clip['name'], 'screen_token': 'example-screen', 'file': 'synthetic binary part'}
Draft202012Validator(form).validate(parts)
assert not Draft202012Validator(form).is_valid({**parts, 'seconds': 10})
assert by_id['recording-advance']['request']['body']['answers'][clip['name']] == by_case_id['recording-uploaded']['value']['id']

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
print(f'PASS: OpenAPI 3.1, schema metaschema and all local refs; {len(cases)} schema fixtures; {len(forward)} forward-compatibility fixtures; {len(examples)} standalone examples; {len(exchange)} README messages; {len(policies)} discovery policy fixtures; HTTP contract and {len(transcripts)} transcript-document checks; {len(NEW_KIND_TRANSCRIPTS)} time, text grid and custom answers checked against their resources; {content_checked} content fields within the markup vocabulary; {links} local links.')
print('Stateful transcript cases are declarative review evidence, not executed runtime conformance.')
