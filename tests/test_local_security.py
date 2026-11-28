"""Local browser boundaries and redaction, with no external model requests."""
import stat

import pytest


@pytest.mark.parametrize('origin', ['null', 'https://untrusted.example', 'http://localhost.untrusted.example:8000', 'http://127.0.0.1:9999'])
def test_untrusted_origins_cannot_read_or_preflight_local_api(client, origin):
    headers = {'Origin': origin}
    assert client.get('/api/health', headers=headers).status_code == 403
    response = client.options('/api/workspace/model/test', headers={**headers,
        'Access-Control-Request-Method': 'POST', 'Access-Control-Request-Headers': 'Authorization,Content-Type'})
    assert response.status_code == 403
    assert 'access-control-allow-origin' not in response.headers


def test_cross_site_navigation_without_origin_and_dns_rebinding_host_are_rejected(client):
    assert client.get('/api/health', headers={'Sec-Fetch-Site': 'cross-site'}).status_code == 403
    assert client.get('/api/health', headers={'Host': 'untrusted.example'}).status_code == 400
    assert client.get('/api/health').status_code == 200


def test_validation_never_echoes_secret_input_values(client):
    secret = 'test-only-sensitive-password-' * 50
    response = client.post('/api/auth/register', json={'student_id': 'security-test',
        'name': 'Security test', 'major': 'Security', 'password': {'value': secret}})
    assert response.status_code == 422
    assert secret not in response.text and '"input"' not in response.text
    response = client.post('/api/workspace/model/test', json={
        'model_config_override': {'api_key': secret, 'api_url': 'https://llm.example/v1', 'model': 'test'}})
    # Authentication runs before body validation on protected routes.
    assert response.status_code in (401, 422)
    assert secret not in response.text


def test_html_allows_local_scripts_only_and_ships_its_chart_library(client):
    response = client.get('/')
    assert response.status_code == 200
    policy = response.headers['content-security-policy']
    assert "script-src 'self';" in policy and "frame-ancestors 'none'" in policy
    assert response.headers['x-content-type-options'] == 'nosniff'
    assert response.headers['referrer-policy'] == 'no-referrer'
    assert '<script src="https:' not in response.text and 'onclick=' not in response.text
    assert client.get('/vendor/echarts/echarts.min.js').status_code == 200
    assert client.get('/theme-init.js').status_code == 200
    assert 'no-store' in client.get('/api/health').headers['cache-control']
    for path in ('/.env', '/.local/workspace.sqlite3'):
        assert client.get(path).status_code == 404


def test_database_is_private_to_the_os_user(isolated_workspace):
    assert stat.S_IMODE(isolated_workspace.path.stat().st_mode) == 0o600
