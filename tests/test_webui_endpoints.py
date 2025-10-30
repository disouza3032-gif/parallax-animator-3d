import io
import os
import sys
from PIL import Image
import pytest
import numpy as np

# Garantir que o diretório do projeto esteja no sys.path
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)


def make_image_bytes(fmt='PNG', size=(640, 480), color=(128, 128, 128)):
    img = Image.new('RGB', size, color)
    buf = io.BytesIO()
    img.save(buf, format=fmt)
    buf.seek(0)
    return buf.getvalue()


@pytest.fixture()
def client():
    os.environ['PORT'] = '8001'
    os.environ['MAX_CONTENT_MB'] = '1'
    from webui.app import app
    app.config['TESTING'] = True
    return app.test_client()


def test_metrics_endpoint(client):
    resp = client.get('/metrics')
    assert resp.status_code == 200
    # Content-Type de Prometheus: text/plain; version=0.0.4; charset=utf-8
    assert 'text/plain' in resp.content_type
    body = resp.data.decode('utf-8')
    assert 'webui_requests_total' in body


def test_preview_png(client):
    data = {
        'mode': 'auto_crop',
        'offset_x': '0',
        'offset_y': '0',
    }
    file_data = {'file': (io.BytesIO(make_image_bytes('PNG')), 'test.png')}
    resp = client.post('/preview', data={**data, **file_data}, content_type='multipart/form-data')
    assert resp.status_code == 200
    j = resp.get_json()
    assert 'image_base64' in j
    assert j['width'] == 1080 and j['height'] == 1920
    assert 'processing_ms' in j and isinstance(j['processing_ms'], int) and j['processing_ms'] >= 0


def test_apply_and_download(client, tmp_path):
    data = {
        'mode': 'auto_crop',
        'offset_x': '0',
        'offset_y': '0',
        'filename': 'my_image',
        'preserve_exif': 'false',
    }
    file_data = {'file': (io.BytesIO(make_image_bytes('JPEG')), 'test.jpg')}
    resp = client.post('/apply', data={**data, **file_data}, content_type='multipart/form-data')
    assert resp.status_code == 200
    j = resp.get_json()
    assert 'download_url' in j and 'file_name' in j
    assert 'processing_ms' in j and isinstance(j['processing_ms'], int) and j['processing_ms'] >= 0
    # Try to download
    dresp = client.get(j['download_url'])
    assert dresp.status_code == 200
    assert int(dresp.headers.get('Content-Length', '0')) > 0
def test_healthz(client):
    r = client.get('/healthz')
    assert r.status_code == 200
    j = r.get_json()
    assert j.get('status') == 'ok'


def test_headers_present(client):
    r = client.get('/')
    assert 'Content-Security-Policy' in r.headers
    assert r.headers.get('X-Frame-Options') == 'DENY'
    assert r.headers.get('X-Content-Type-Options') == 'nosniff'
    assert r.headers.get('Referrer-Policy') == 'no-referrer'


def test_413_large_upload_preview(client):
    # Com limite 1MB via env, gera uma imagem PNG de ruído >1MB
    arr = np.random.randint(0, 255, (4000, 4000, 3), dtype=np.uint8)
    img = Image.fromarray(arr, 'RGB')
    buf = io.BytesIO()
    img.save(buf, format='PNG')
    buf.seek(0)
    # Garantir que o payload excede 1MB
    assert buf.getbuffer().nbytes > (1 * 1024 * 1024)
    data = {
        'mode': 'auto_crop',
        'offset_x': '0',
        'offset_y': '0',
    }
    file_data = {'file': (buf, 'big.png')}
    resp = client.post('/preview', data={**data, **file_data}, content_type='multipart/form-data')
    assert resp.status_code == 413
    j = resp.get_json()
    assert j['code'] == 413
    assert 'Arquivo muito grande' in j['error']