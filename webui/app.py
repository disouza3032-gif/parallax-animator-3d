import io
import base64
from typing import Tuple, Optional

from flask import Flask, render_template, request, jsonify, send_from_directory, abort, Response, g
from werkzeug.exceptions import RequestEntityTooLarge, TooManyRequests
from PIL import Image, PngImagePlugin, ImageOps
import numpy as np

import os
import sys
import time

from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST

# Ensure project root is in path
ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from gemini_processor import GeminiImageProcessor  # type: ignore


app = Flask(__name__, template_folder=os.path.join(os.path.dirname(__file__), 'templates'),
            static_folder=os.path.join(os.path.dirname(__file__), 'static'))

# Segurança: limitar tamanho de upload (10MB) e tipos permitidos
app.config['MAX_CONTENT_LENGTH'] = int(os.environ.get('MAX_CONTENT_MB', '10')) * 1024 * 1024
ALLOWED_MIMETYPES = {"image/jpeg", "image/png", "image/webp"}

# Rate limiting (memória por padrão; pode usar storage externo via env)
_storage_uri = os.environ.get('FLASK_LIMITER_STORAGE_URI')
if _storage_uri:
    limiter = Limiter(app=app, key_func=get_remote_address, default_limits=["200 per hour", "50 per minute"], storage_uri=_storage_uri)
else:
    limiter = Limiter(app=app, key_func=get_remote_address, default_limits=["200 per hour", "50 per minute"])

# Métricas Prometheus
REQUEST_COUNT = Counter('webui_requests_total', 'Total de requisições', ['endpoint', 'method', 'status'])
REQUEST_LATENCY = Histogram('webui_request_duration_seconds', 'Duração da requisição em segundos', ['endpoint', 'method'])

@app.before_request
def _start_timer():
    g._start_time = time.perf_counter()

@app.after_request
def _record_metrics(response):
    try:
        endpoint = request.endpoint or 'unknown'
        method = request.method
        start = getattr(g, '_start_time', None)
        if start is not None:
            elapsed = time.perf_counter() - start
            REQUEST_LATENCY.labels(endpoint=endpoint, method=method).observe(elapsed)
        REQUEST_COUNT.labels(endpoint=endpoint, method=method, status=str(response.status_code)).inc()
    except Exception:
        pass
    # Cabeçalhos de segurança
    response.headers.setdefault('Content-Security-Policy', "default-src 'self'; img-src 'self' data: blob:; style-src 'self' 'unsafe-inline'; script-src 'self'; connect-src 'self'; object-src 'none'; base-uri 'self'; form-action 'self'; frame-ancestors 'none'")
    response.headers.setdefault('X-Content-Type-Options', 'nosniff')
    response.headers.setdefault('X-Frame-Options', 'DENY')
    response.headers.setdefault('Referrer-Policy', 'no-referrer')
    return response

# Cache simples de preview (até 16 entradas)
PREVIEW_CACHE = {}
PREVIEW_KEYS = []
MAX_CACHE_ITEMS = 16

def _cache_get(key: str):
    return PREVIEW_CACHE.get(key)

def _cache_set(key: str, value):
    if key not in PREVIEW_CACHE:
        PREVIEW_KEYS.append(key)
    PREVIEW_CACHE[key] = value
    while len(PREVIEW_KEYS) > MAX_CACHE_ITEMS:
        old = PREVIEW_KEYS.pop(0)
        PREVIEW_CACHE.pop(old, None)

try:
    # Disponível apenas no contexto Flask
    from werkzeug.utils import secure_filename
except Exception:
    def secure_filename(name: str) -> str:
        return os.path.basename(name).replace('..', '').replace('/', '_').replace('\\', '_')


def pil_to_cv(img: Image.Image) -> np.ndarray:
    return np.array(img.convert('RGB'))[:, :, ::-1].copy()  # RGB -> BGR


def cv_to_pil(img_bgr: np.ndarray) -> Image.Image:
    return Image.fromarray(img_bgr[:, :, ::-1])  # BGR -> RGB


def encode_image(img: Image.Image, fmt: str = 'PNG') -> str:
    buf = io.BytesIO()
    img.save(buf, format=fmt)
    buf.seek(0)
    return base64.b64encode(buf.read()).decode('utf-8')


def auto_orient(img: Image.Image) -> Image.Image:
    # Corrige orientação baseada em EXIF quando presente
    try:
        return ImageOps.exif_transpose(img)
    except Exception:
        return img


def apply_auto_crop(pil_img: Image.Image, target_size: Tuple[int, int] = (1080, 1920),
                    offset_xy: Tuple[float, float] = (0.0, 0.0)) -> Image.Image:
    # Center-crop to match 9:16 and then resize to target_size; with optional offsets
    w, h = pil_img.size
    target_ratio = target_size[0] / target_size[1]  # 1080/1920
    src_ratio = w / h
    # Determine crop box maintaining target ratio
    if src_ratio > target_ratio:
        # Wider than target: crop width
        new_w = int(h * target_ratio)
        cx = w // 2 + int(offset_xy[0] * (w // 2))
        x1 = max(0, cx - new_w // 2)
        x2 = min(w, x1 + new_w)
        y1, y2 = 0, h
    else:
        # Taller than target: crop height
        new_h = int(w / target_ratio)
        cy = h // 2 + int(offset_xy[1] * (h // 2))
        y1 = max(0, cy - new_h // 2)
        y2 = min(h, y1 + new_h)
        x1, x2 = 0, w
    cropped = pil_img.crop((x1, y1, x2, y2))
    return cropped.resize(target_size, Image.Resampling.LANCZOS)


def remove_watermark_simple(pil_img: Image.Image, processor: GeminiImageProcessor) -> Image.Image:
    # Use processor's watermark detection + inpaint/blend, without other steps
    img_bgr = pil_to_cv(pil_img)
    mask, roi = processor.detect_watermark(img_bgr)
    if roi is None:
        # No watermark detected; return original
        return pil_img.copy()
    # remove_watermark já aplica inpainting e blend suave conforme opções
    output_bgr = processor.remove_watermark(img_bgr, mask)
    return cv_to_pil(output_bgr)


def preserve_metadata_save(pil_img: Image.Image, original: Image.Image, out_path: str, fmt_hint: Optional[str] = None, strip_exif: bool = False) -> None:
    # Try to preserve EXIF (JPEG/WebP) and PNG info when available
    fmt = fmt_hint or (original.format or 'PNG')
    fmt = fmt.upper()
    save_kwargs = {}
    if fmt == 'JPEG' or fmt == 'JPG':
        if not strip_exif:
            exif = original.info.get('exif')
            if exif:
                save_kwargs['exif'] = exif
        pil_img = pil_img.convert('RGB')
    elif fmt == 'PNG':
        if not strip_exif:
            pnginfo = PngImagePlugin.PngInfo()
            for k, v in original.info.items():
                # Skip keys que PIL trata internamente
                if k not in ('interlace', 'transparency', 'gamma', 'dpi', 'chunks'):
                    try:
                        pnginfo.add_text(str(k), str(v))
                    except Exception:
                        pass
            save_kwargs['pnginfo'] = pnginfo
    elif fmt == 'WEBP':
        if not strip_exif:
            exif = original.info.get('exif')
            if exif:
                save_kwargs['exif'] = exif
    pil_img.save(out_path, format=fmt, **save_kwargs)


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/preview', methods=['POST'])
@limiter.limit("30 per minute")
def preview():
    try:
        file = request.files.get('file')
        mode = request.form.get('mode', 'auto_crop')
        offset_x = float(request.form.get('offset_x', '0') or 0)
        offset_y = float(request.form.get('offset_y', '0') or 0)
        if not file:
            return jsonify({"error": "Nenhum arquivo enviado."}), 400
        if file.mimetype not in ALLOWED_MIMETYPES:
            return jsonify({"error": "Formato não suportado."}), 400
        raw = file.read()
        # Verificação defensiva de tamanho quando Content-Length não é aplicado
        try:
            max_len = app.config.get('MAX_CONTENT_LENGTH')
            if max_len and len(raw) > int(max_len):
                raise RequestEntityTooLarge()
        except Exception:
            pass
        cache_key = f"{mode}:{offset_x}:{offset_y}:" + str(hash(raw))
        cached = _cache_get(cache_key)
        if cached:
            return jsonify(cached)
        img = Image.open(io.BytesIO(raw))
        img.load()
        img = auto_orient(img)
        # Instantiate processor (lightweight options)
        # Optional tuning from UI for watermark-only mode
        try:
            wm_sens = float(request.form.get('watermark_sensitivity', '0.6') or 0.6)
        except Exception:
            wm_sens = 0.6
        wm_sens = max(0.1, min(1.0, wm_sens))
        try:
            wm_blend = float(request.form.get('watermark_blend', '0.7') or 0.7)
        except Exception:
            wm_blend = 0.7
        wm_blend = max(0.5, min(1.0, wm_blend))
        processor = GeminiImageProcessor(
            input_folder='.',
            output_folder=os.path.join(ROOT_DIR, 'processed_images_ui'),
            options={
                'portrait_fit': 'auto-crop',
                'debug_mode': False,
                'save_exif': True,
                'upscale_factor': 1,
                'watermark_blend': wm_blend,
                'watermark_sensitivity': wm_sens,
            }
        )
        if mode == 'watermark_only':
            out_img = remove_watermark_simple(img, processor)
        else:
            out_img = apply_auto_crop(img, (1080, 1920), (offset_x, offset_y))
        # Choose preview format (PNG to avoid JPEG compression during preview)
        b64 = encode_image(out_img, fmt='PNG')
        processing_ms = int((time.perf_counter() - getattr(g, '_start_time', time.perf_counter())) * 1000)
        payload = {
            "image_base64": f"data:image/png;base64,{b64}",
            "width": out_img.width,
            "height": out_img.height,
            "processing_ms": processing_ms,
        }
        _cache_set(cache_key, payload)
        return jsonify(payload)
    except RequestEntityTooLarge:
        raise
    except Exception as e:
        return jsonify({"error": f"Falha ao gerar preview: {str(e)}"}), 500


@app.route('/apply', methods=['POST'])
@limiter.limit("10 per minute")
def apply():
    try:
        file = request.files.get('file')
        mode = request.form.get('mode', 'auto_crop')
        offset_x = float(request.form.get('offset_x', '0') or 0)
        offset_y = float(request.form.get('offset_y', '0') or 0)
        out_name = request.form.get('filename') or 'processed_image'
        if not file:
            return jsonify({"error": "Nenhum arquivo enviado."}), 400
        if file.mimetype not in ALLOWED_MIMETYPES:
            return jsonify({"error": "Formato não suportado."}), 400
        raw = file.read()
        # Verificação defensiva de tamanho quando Content-Length não é aplicado
        try:
            max_len = app.config.get('MAX_CONTENT_LENGTH')
            if max_len and len(raw) > int(max_len):
                raise RequestEntityTooLarge()
        except Exception:
            pass
        img = Image.open(io.BytesIO(raw))
        img.load()
        img = auto_orient(img)
        original_fmt = (img.format or 'PNG').upper()
        preserve_exif_flag = request.form.get('preserve_exif', 'true').lower() == 'true'
        # Processor instance
        # Optional tuning from UI for watermark-only mode
        try:
            wm_sens = float(request.form.get('watermark_sensitivity', '0.6') or 0.6)
        except Exception:
            wm_sens = 0.6
        wm_sens = max(0.1, min(1.0, wm_sens))
        try:
            wm_blend = float(request.form.get('watermark_blend', '0.7') or 0.7)
        except Exception:
            wm_blend = 0.7
        wm_blend = max(0.5, min(1.0, wm_blend))
        processor = GeminiImageProcessor(
            input_folder='.',
            output_folder=os.path.join(ROOT_DIR, 'processed_images_ui'),
            options={
                'portrait_fit': 'auto-crop',
                'debug_mode': False,
                'save_exif': True,
                'upscale_factor': 1,
                'watermark_blend': wm_blend,
                'watermark_sensitivity': wm_sens,
            }
        )
        if mode == 'watermark_only':
            out_img = remove_watermark_simple(img, processor)
        else:
            out_img = apply_auto_crop(img, (1080, 1920), (offset_x, offset_y))
        os.makedirs(processor.output_folder, exist_ok=True)
        # Build output filename with original extension
        ext = 'jpg' if original_fmt in ('JPG', 'JPEG') else ('png' if original_fmt == 'PNG' else 'webp')
        safe_name = secure_filename(out_name) or 'processed_image'
        file_name = f"{safe_name}.{ext}"
        out_path = os.path.join(processor.output_folder, file_name)
        preserve_metadata_save(out_img, img, out_path, fmt_hint=original_fmt, strip_exif=(not preserve_exif_flag))
        processing_ms = int((time.perf_counter() - getattr(g, '_start_time', time.perf_counter())) * 1000)
        return jsonify({
            "message": "Imagem processada e salva.",
            "file_name": file_name,
            "download_url": f"/download/{file_name}",
            "processing_ms": processing_ms,
        })
    except RequestEntityTooLarge:
        raise
    except Exception as e:
        return jsonify({"error": f"Falha ao aplicar processamento: {str(e)}"}), 500


if __name__ == '__main__':
    port = int(os.environ.get('PORT', '8001'))
    app.run(host='127.0.0.1', port=port, debug=False)

@app.route('/download/<path:filename>', methods=['GET'])
@limiter.limit("60 per minute")
def download_file(filename: str):
    # Permitir download apenas de arquivos na pasta de saída
    output_dir = os.path.join(ROOT_DIR, 'processed_images_ui')
    safe = secure_filename(filename)
    if not safe or os.path.sep in safe or safe.startswith('.'):
        abort(400)
    file_path = os.path.join(output_dir, safe)
    if not os.path.isfile(file_path):
        abort(404)
    return send_from_directory(output_dir, safe, as_attachment=True)


@app.route('/metrics')
def metrics():
    return Response(generate_latest(), mimetype=CONTENT_TYPE_LATEST)


@app.errorhandler(RequestEntityTooLarge)
def handle_413(e):
    limit_mb = int(os.environ.get('MAX_CONTENT_MB', '10'))
    return jsonify({
        "error": "Arquivo muito grande.",
        "detail": f"Tamanho máximo permitido é {limit_mb}MB.",
        "code": 413
    }), 413


@app.errorhandler(TooManyRequests)
def handle_429(e):
    return jsonify({
        "error": "Muitas requisições.",
        "detail": "Aguarde alguns segundos e tente novamente.",
        "code": 429
    }), 429


@app.route('/healthz')
def healthz():
    return jsonify({"status": "ok"})