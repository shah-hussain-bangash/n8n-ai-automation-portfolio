"""Disposable website -> actual n8n webhook -> native Odoo CRM rehearsal.

Python standard library and Docker Compose are required. No production credentials.
"""
import argparse
from copy import deepcopy
from datetime import datetime, timezone
from http.client import HTTPConnection
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import ipaddress
import hashlib
from pathlib import Path
import secrets
import subprocess
import time
from uuid import uuid4
from enquiry_delivery import Ledger, request_key, submit, reconcile
from enquiry_fields import canonical, from_elementor

ROOT = Path(__file__).resolve().parents[1]
STATE = ROOT / '.local-web-crm'
SOURCE = ROOT / 'workflows/01-ai-real-estate-lead-management/workflow.json'
ENTRY = 'Lead Webhook (HTTP)'
LOOKUP = 'Duplicate Lead Check (Odoo)'
CREATE = 'Create New Lead in Odoo'
UPDATE = 'Update Existing Lead in Odoo'
SELECTED = {ENTRY, LOOKUP, CREATE, UPDATE, 'Validate Required Fields',
            'Duplicate Found?', 'Invalid Lead - Missing Fields'}


def run(*args, data=None, timeout=180):
    result = subprocess.run(args, input=data, text=True, capture_output=True, timeout=timeout)
    if result.returncode:
        # Never print credential-bearing command arguments or stdin.
        raise RuntimeError(f'{args[0]} command failed: {result.stderr[-1500:]}')
    return result.stdout


def config():
    return json.loads((STATE / 'state.json').read_text())


def compose(c, *args, timeout=240):
    return run('docker', 'compose', '-p', c['project'], '-f', str(STATE / 'compose.json'),
               *args, timeout=timeout)


def container(c, service):
    return compose(c, 'ps', '-q', service).strip()


def api(port, path, body=None, headers=None):
    connection = HTTPConnection('127.0.0.1', port, timeout=20)
    try:
        connection.request('GET' if body is None else 'POST', path,
                           None if body is None else json.dumps(body),
                           {'Content-Type': 'application/json', **(headers or {})})
        response = connection.getresponse()
        raw = response.read()
        try:
            value = json.loads(raw)
        except ValueError:
            value = {'error': 'Non-JSON upstream response'}
        return response.status, value
    finally:
        connection.close()


def wait_for(check, label, seconds=120):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        try:
            if check():
                return
        except (OSError, ValueError):
            pass
        time.sleep(1)
    raise RuntimeError(f'Timed out waiting for {label}')


def make_workflow(source):
    nodes = [deepcopy(n) for n in source['nodes'] if n['name'] in SELECTED]
    if {n['name'] for n in nodes} != SELECTED:
        raise ValueError('The exported CRM slice changed; review before running.')
    for node in nodes:
        if node['name'] == ENTRY:
            node['webhookId'] = 'ba803b0b-c1d2-4217-90e8-ce9985cc73d2'
            node['parameters'].update(path='portfolio-website-enquiry',
                                      responseMode='responseNode', authentication='headerAuth')
            node['credentials'] = {'httpHeaderAuth': {'id': 'web-demo-hook', 'name': 'web-demo-hook'}}
        if node['name'] in {LOOKUP, CREATE, UPDATE}:
            if node['type'] != 'n8n-nodes-base.odoo':
                raise ValueError('Expected native Odoo nodes')
            node['credentials'] = {'odooApiKeyApi': {'id': 'web-demo-odoo', 'name': 'web-demo-odoo'}}
    connections = {
        name: {'main': [[link for link in branch if link['node'] in SELECTED]
                        for branch in output['main']]}
        for name, output in source['connections'].items() if name in SELECTED
    }
    for index, (terminal, status, code) in enumerate([
        (CREATE, 'created', 201), (UPDATE, 'updated', 200),
        ('Invalid Lead - Missing Fields', 'invalid', 400),
    ]):
        name = f'Respond {status}'
        body = json.dumps({'status': status}) if status == 'invalid' else (
            "={{ JSON.stringify({status: " + json.dumps(status) + ", crm_record_id: $json.id}) }}"
        )
        nodes.append({'id': f'respond-{status}', 'name': name,
                      'type': 'n8n-nodes-base.respondToWebhook', 'typeVersion': 1.4,
                      'position': [1100, index * 200], 'parameters': {
                          'respondWith': 'json', 'responseBody': body,
                          'options': {'responseCode': code}}})
        connections[terminal] = {'main': [[{'node': name, 'type': 'main', 'index': 0}]]}
    return {'id': 'websiteCrmDemo', 'name': 'LOCAL synthetic website CRM rehearsal',
            'active': False, 'nodes': nodes, 'connections': connections,
            'settings': {'executionOrder': 'v1'}}


def prepare():
    if STATE.exists():
        raise RuntimeError('Existing rehearsal state found. Stop it with down before preparing again.')
    STATE.mkdir(mode=0o700)
    c = {'project': 'portfolio-web-crm-' + secrets.token_hex(4),
         'db': 'portfolio_rehearsal', 'postgres_password': secrets.token_urlsafe(28),
         'webhook_key': secrets.token_urlsafe(32), 'odoo_port': 18769, 'n8n_port': 18778,
         'form_port': 18779}
    save_state(c)
    network_ids = run('docker', 'network', 'ls', '-q').split()
    networks = json.loads(run('docker', 'network', 'inspect', *network_ids))
    allocated = [ipaddress.ip_network(entry['Subnet']) for net in networks
                 for entry in (net.get('IPAM', {}).get('Config') or []) if entry.get('Subnet')]
    subnet = next(str(candidate) for candidate in ipaddress.ip_network('10.245.232.0/24').subnets(new_prefix=28)
                  if not any(candidate.overlaps(other) for other in allocated if other.version == 4))
    specification = {'services': {
        'db': {'image': 'postgres:16-alpine', 'environment': {
            'POSTGRES_USER': 'odoo', 'POSTGRES_PASSWORD': c['postgres_password'],
            'POSTGRES_DB': 'postgres'}, 'volumes': ['pgdata:/var/lib/postgresql/data'],
            'healthcheck': {'test': ['CMD-SHELL', 'pg_isready -U odoo'], 'interval': '2s',
                            'timeout': '3s', 'retries': 40}},
        'odoo': {'image': 'odoo:19.0', 'environment': {
            'HOST': 'db', 'USER': 'odoo', 'PASSWORD': c['postgres_password']},
            'ports': [f'127.0.0.1:{c["odoo_port"]}:8069'], 'volumes': ['odoodata:/var/lib/odoo'],
            'depends_on': {'db': {'condition': 'service_healthy'}}},
        'n8n': {'image': 'docker.n8n.io/n8nio/n8n:2.50.6',
            'entrypoint': ['/bin/sh'], 'command': ['-c', 'sleep infinity'],
            'ports': [f'127.0.0.1:{c["n8n_port"]}:5678'],
            'environment': {'N8N_DIAGNOSTICS_ENABLED': 'false',
                'N8N_VERSION_NOTIFICATIONS_ENABLED': 'false', 'N8N_TEMPLATES_ENABLED': 'false',
                'N8N_SECURE_COOKIE': 'false', 'N8N_ENFORCE_SETTINGS_FILE_PERMISSIONS': 'true'},
            'volumes': ['n8ndata:/home/node/.n8n']},
    }, 'volumes': {'pgdata': {}, 'odoodata': {}, 'n8ndata': {}},
        'networks': {'default': {'ipam': {'config': [{'subnet': subnet}]}}}}
    (STATE / 'compose.json').write_text(json.dumps(specification, indent=2))
    print('Starting disposable database; initialization can take several minutes.', flush=True)
    compose(c, 'up', '-d', 'db', 'n8n')
    compose(c, 'run', '--rm', '-T', 'odoo', 'odoo', '-d', c['db'], '-i', 'crm,rpc',
            '--without-demo=all', '--stop-after-init', timeout=360)
    compose(c, 'up', '-d', 'odoo')
    wait_for(lambda: api(c['odoo_port'], '/web/version')[0] == 200, 'Odoo')
    # Created inside this disposable database only; short-lived key is never logged.
    setup = """from datetime import datetime, timedelta
u = env['res.users'].create({'name':'Synthetic CRM Integration','login':'synthetic-integration@example.invalid','group_ids':[(6,0,[env.ref('base.group_user').id,env.ref('sales_team.group_sale_salesman_all_leads').id])]})
k = env['res.users.apikeys'].with_user(u)._generate('rpc','Local website rehearsal',datetime.now()+timedelta(hours=4))
env.cr.commit()
print('REHEARSAL_KEY='+k)
"""
    result = run('docker', 'exec', '-i', container(c, 'odoo'), '/entrypoint.sh',
                 'odoo', 'shell', '-d', c['db'], '--no-http', data=setup)
    c['odoo_key'] = next(line.split('=', 1)[1] for line in result.splitlines()
                         if line.startswith('REHEARSAL_KEY='))
    save_state(c)
    credentials = [{'id': 'web-demo-odoo', 'name': 'web-demo-odoo', 'type': 'odooApiKeyApi',
                    'data': {'url': 'http://odoo:8069', 'db': c['db'], 'apiKey': c['odoo_key']}},
                   {'id': 'web-demo-hook', 'name': 'web-demo-hook', 'type': 'httpHeaderAuth',
                    'data': {'name': 'X-Rehearsal-Key', 'value': c['webhook_key']}}]
    n8n = container(c, 'n8n')
    for name, content, command in [('credentials', credentials, 'import:credentials'),
                                 ('workflow', [make_workflow(json.loads(SOURCE.read_text()))],
                                  'import:workflow')]:
        target = f'/tmp/web-demo-{name}.json'
        run('docker', 'exec', '-i', n8n, 'sh', '-c', f'umask 077; cat > {target}',
            data=json.dumps(content))
        try:
            run('docker', 'exec', n8n, 'n8n', command, '--input=' + target)
        finally:
            run('docker', 'exec', n8n, 'rm', target)
    run('docker', 'exec', n8n, 'n8n', 'publish:workflow', '--id=websiteCrmDemo')
    run('docker', 'exec', '-d', n8n, 'sh', '-c', 'n8n start > /tmp/web-demo-runtime.log 2>&1')
    wait_for(lambda: api(c['n8n_port'], '/healthz')[0] == 200, 'n8n')
    wait_for(lambda: api(c['n8n_port'], '/webhook/portfolio-website-enquiry', {})[0] == 403,
             'protected production webhook')
    print('Prepared. Run: python scripts/website_crm_demo.py serve', flush=True)


def save_state(c):
    target = STATE / 'state.json'
    target.touch(mode=0o600, exist_ok=True)
    target.write_text(json.dumps(c))


def forward(c, body):
    return api(c['n8n_port'], '/webhook/portfolio-website-enquiry', body,
               {'X-Rehearsal-Key': c['webhook_key']})


def valid(body):
    try:
        canonical(body)
        return True
    except ValueError:
        return False


def serve():
    c = config()
    ledger = Ledger(STATE / 'requests.sqlite')
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_args):
            pass

        def send(self, code, value, kind='application/json'):
            data = value if isinstance(value, bytes) else json.dumps(value).encode()
            self.send_response(code)
            self.send_header('Content-Type', kind)
            self.send_header('Content-Length', str(len(data)))
            self.send_header('Cache-Control', 'no-store')
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            if self.headers.get('Host') != f'127.0.0.1:{c["form_port"]}':
                return self.send(403, {'error': 'Host rejected'})
            if self.path.startswith('/api/requests/'):
                key = self.path.removeprefix('/api/requests/')
                row = ledger.get(key) if request_key(key) else None
                return self.send(200 if row else 404,
                                 {'request_id': key, 'status': row['state']} if row else {'error': 'Not found'})
            if self.path != '/':
                return self.send(404, {'error': 'Not found'})
            self.send(200, (ROOT / 'examples/website-enquiry/index.html').read_bytes(),
                      'text/html; charset=utf-8')

        def do_POST(self):
            if self.path not in ('/api/enquiry', '/api/elementor-enquiry'):
                return self.send(404, {'error': 'Not found'})
            expected = f'http://127.0.0.1:{c["form_port"]}'
            if (self.headers.get('Origin', expected) != expected or
                    self.headers.get('Host') != f'127.0.0.1:{c["form_port"]}'):
                return self.send(403, {'error': 'Origin rejected'})
            try:
                size = int(self.headers.get('Content-Length', '0'))
                if not 0 < size <= 8192:
                    return self.send(413, {'error': 'Invalid body size'})
                body = json.loads(self.rfile.read(size))
                if self.path == '/api/elementor-enquiry':
                    try:
                        body = from_elementor(body)
                    except ValueError as error:
                        return self.send(400, {'error': str(error)})
                if not valid(body):
                    return self.send(400, {'error': 'Use required fields and a synthetic @example.invalid email'})
                code, result = submit(ledger, self.headers.get('Idempotency-Key'), body,
                                      lambda payload: forward(c, payload))
                self.send(code, result)
            except (ValueError, OSError, TimeoutError):
                self.send(502, {'error': 'Delivery unconfirmed; inspect CRM before retrying'})
    print(f'Local synthetic form: http://127.0.0.1:{c["form_port"]}/', flush=True)
    ThreadingHTTPServer(('127.0.0.1', c['form_port']), Handler).serve_forever()


def rows(c, email):
    code, result = api(c['odoo_port'], '/json/2/crm.lead/search_read',
                       {'domain': [['email_from', '=', email]], 'fields': ['id', 'description', 'phone']},
                       {'Authorization': 'bearer ' + c['odoo_key'], 'X-Odoo-Database': c['db']})
    if code != 200:
        raise RuntimeError(f'Independent CRM read failed: HTTP {code}')
    return result


def verify():
    output = ROOT / 'examples/website-enquiry/verification.json'
    output.unlink(missing_ok=True)
    c = config()
    email = 'demo-' + secrets.token_hex(6) + '@example.invalid'
    lead = {'name': 'Synthetic Enquiry', 'email': email, 'message': 'Initial synthetic enquiry', 'phone': ''}
    observed = []
    # Test native validation directly as well as the browser-facing gateway.
    code, result = forward(c, {**lead, 'email': ''})
    assert code == 400 and result['status'] == 'invalid' and rows(c, email) == []
    observed.append({'case': 'native-missing-email', 'http': code, 'matching_records': 0})
    code, _ = api(c['form_port'], '/api/enquiry', {**lead, 'email': 'real@example.com'})
    assert code == 400 and rows(c, email) == []
    observed.append({'case': 'gateway-non-synthetic-email', 'http': code, 'matching_records': 0})
    code, _ = api(c['form_port'], '/api/enquiry', lead, {'Origin': 'https://untrusted.example.invalid'})
    assert code == 403 and rows(c, email) == []
    observed.append({'case': 'gateway-untrusted-origin', 'http': code, 'matching_records': 0})
    code, _ = api(c['form_port'], '/api/enquiry', [])
    assert code == 400 and rows(c, email) == []
    observed.append({'case': 'gateway-invalid-body-type', 'http': code, 'matching_records': 0})
    lead_id = None
    for label, message, expected in [('create', 'Initial synthetic enquiry', 201),
                                      ('sequential-replay', 'Updated synthetic enquiry', 200)]:
        code, result = api(c['form_port'], '/api/enquiry', {**lead, 'message': message},
                           {'Idempotency-Key': str(uuid4())})
        current = rows(c, email)
        assert code == expected and len(current) == 1 and message in current[0]['description']
        assert lead_id is None or lead_id == current[0]['id']
        lead_id = current[0]['id']
        assert type(result.get('crm_record_id')) is int and result['crm_record_id'] == lead_id
        observed.append({'case': label, 'http': code, 'matching_records': len(current),
                         'record_id': lead_id, 'response': result})
    code, _ = api(c['n8n_port'], '/webhook/portfolio-website-enquiry', lead)
    assert code == 403
    observed.append({'case': 'missing-webhook-key', 'http': code})
    result = {'recorded_at': datetime.now(timezone.utc).isoformat(),
              'scope': 'Local HTTP form gateway, real n8n webhook, native Odoo CRM, independent JSON-2 read',
              'n8n_version': '2.50.6', 'odoo_image': 'odoo:19.0', 'cases': observed,
              'source_workflow_sha256': hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
              'odoo_version': api(c['odoo_port'], '/web/version')[1],
              'images': {name: json.loads(run('docker', 'image', 'inspect', image))[0]['RepoDigests']
                         for name, image in [('n8n', 'docker.n8n.io/n8nio/n8n:2.50.6'),
                                             ('odoo', 'odoo:19.0'), ('postgres', 'postgres:16-alpine')]},
              'replay_preserved_record_id': True,
              'excluded': ['live websites', 'cloud n8n', 'AI', 'human approval', 'outbound messaging',
                           'direct-webhook concurrent duplicate prevention', 'production readiness']}
    output.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8', newline='\n')
    print(json.dumps(result, indent=2))


def down():
    c = config()
    if not c['project'].startswith('portfolio-web-crm-'):
        raise ValueError('Unexpected project identity')
    if (STATE / 'compose.json').exists():
        compose(c, 'down', '--volumes', '--remove-orphans')
    elif run('docker', 'ps', '-aq', '--filter', 'label=com.docker.compose.project=' + c['project']).strip():
        raise RuntimeError('Containers exist but compose file is missing; inspect before cleanup.')
    for name in ('state.json', 'compose.json', 'requests.sqlite', 'requests.sqlite-wal', 'requests.sqlite-shm'):
        (STATE / name).unlink(missing_ok=True)
    STATE.rmdir()
    print('Removed only this disposable rehearsal project and its volumes.')


def reconcile_delivery(key):
    if not request_key(key):
        raise ValueError('Provide a canonical request UUID')
    c = config()
    ledger = Ledger(STATE / 'requests.sqlite')
    row = ledger.get(key)
    if not row or row['state'] != 'unknown':
        raise ValueError('Request must exist and be unknown; processing requests remain held for investigation')
    print(json.dumps(reconcile(ledger, key, rows(c, row['email'])), indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=['prepare', 'serve', 'verify', 'down', 'reconcile'])
    parser.add_argument('--request-id')
    args = parser.parse_args()
    if args.command == 'reconcile':
        reconcile_delivery(args.request_id)
    else:
        globals()[args.command]()
