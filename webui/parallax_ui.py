#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Interface Web para Parallax Animator 3D
Cria uma interface moderna com upload drag-and-drop, preview em tempo real e controles avançados
"""

import io
import base64
import os
import sys
import time
import uuid
import threading
from pathlib import Path
from typing import Dict, Any, Optional

from flask import Flask, render_template, request, jsonify, send_from_directory, abort, g
from werkzeug.exceptions import RequestEntityTooLarge, TooManyRequests
from werkzeug.utils import secure_filename
from PIL import Image
import numpy as np

from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST

# Ensure project root is in path
ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from parallax_animator import ParallaxAnimator, PerformanceOptimizer

app = Flask(__name__, 
           template_folder=os.path.join(os.path.dirname(__file__), 'templates'),
           static_folder=os.path.join(os.path.dirname(__file__), 'static'))

# Configurações de segurança
app.config['MAX_CONTENT_LENGTH'] = int(os.environ.get('MAX_CONTENT_MB', '20')) * 1024 * 1024  # 20MB para vídeos
ALLOWED_MIMETYPES = {"image/jpeg", "image/png", "image/webp", "image/bmp"}

# Rate limiting
_storage_uri = os.environ.get('FLASK_LIMITER_STORAGE_URI')
if _storage_uri:
    limiter = Limiter(app=app, key_func=get_remote_address, 
                     default_limits=["100 per hour", "30 per minute"], 
                     storage_uri=_storage_uri)
else:
    limiter = Limiter(app=app, key_func=get_remote_address, 
                     default_limits=["100 per hour", "30 per minute"])

# Métricas Prometheus
REQUEST_COUNT = Counter('parallax_requests_total', 'Total de requisições', ['endpoint', 'method', 'status'])
REQUEST_LATENCY = Histogram('parallax_request_duration_seconds', 'Duração da requisição', ['endpoint', 'method'])

# Cache para previews e sessões
PREVIEW_CACHE = {}
SESSION_DATA = {}
MAX_CACHE_ITEMS = 20

# Instância global do animador (lazy loading)
_animator = None
_animator_lock = threading.Lock()

def get_animator():
    """Retorna instância do animador (singleton com lazy loading)"""
    global _animator
    if _animator is None:
        with _animator_lock:
            if _animator is None:
                _animator = ParallaxAnimator(
                    input_folder="./temp_uploads",
                    output_folder="./temp_videos",
                    use_cache=True,
                    max_workers=PerformanceOptimizer.get_optimal_threads()
                )
    return _animator

@app.before_request
def _start_timer():
    g._start_time = time.perf_counter()

@app.after_request
def _record_metrics(response):
    try:
        duration = time.perf_counter() - g._start_time
        endpoint = request.endpoint or 'unknown'
        method = request.method
        status = str(response.status_code)
        
        REQUEST_COUNT.labels(endpoint=endpoint, method=method, status=status).inc()
        REQUEST_LATENCY.labels(endpoint=endpoint, method=method).observe(duration)
        
        # Headers de segurança
        response.headers['Content-Security-Policy'] = (
            "default-src 'self'; "
            "img-src 'self' data: blob:; "
            "style-src 'self' 'unsafe-inline'; "
            "script-src 'self'; "
            "connect-src 'self'; "
            "object-src 'none'; "
            "base-uri 'self'; "
            "form-action 'self'; "
            "frame-ancestors 'none'"
        )
        response.headers['X-Content-Type-Options'] = 'nosniff'
        response.headers['X-Frame-Options'] = 'DENY'
        response.headers['Referrer-Policy'] = 'no-referrer'
        
    except Exception:
        pass
    return response

def encode_image_base64(img: Image.Image, format='PNG') -> str:
    """Converte imagem PIL para base64"""
    buffer = io.BytesIO()
    img.save(buffer, format=format, optimize=True)
    img_str = base64.b64encode(buffer.getvalue()).decode()
    return f"data:image/{format.lower()};base64,{img_str}"

def create_temp_dirs():
    """Cria diretórios temporários necessários"""
    Path("./temp_uploads").mkdir(exist_ok=True)
    Path("./temp_videos").mkdir(exist_ok=True)

@app.route('/')
def index():
    """Página principal do Parallax Animator"""
    from flask import make_response
    response = make_response(render_template('parallax_index.html'))
    # Adiciona headers para evitar cache de templates
    response.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate'
    response.headers['Pragma'] = 'no-cache'
    response.headers['Expires'] = '0'
    return response

@app.route('/upload', methods=['POST'])
@limiter.limit("20 per minute")
def upload_image():
    """Upload de imagem para processamento"""
    try:
        file = request.files.get('file')
        if not file:
            return jsonify({"error": "Nenhum arquivo enviado"}), 400
        
        if file.mimetype not in ALLOWED_MIMETYPES:
            return jsonify({"error": "Formato não suportado"}), 400
        
        # Gerar ID único para a sessão
        session_id = str(uuid.uuid4())
        
        # Salvar arquivo temporariamente
        create_temp_dirs()
        filename = secure_filename(file.filename)
        temp_path = Path("./temp_uploads") / f"{session_id}_{filename}"
        file.save(temp_path)
        
        # Carregar e validar imagem
        try:
            img = Image.open(temp_path)
            img.load()
            width, height = img.size
        except Exception as e:
            temp_path.unlink(missing_ok=True)
            return jsonify({"error": f"Imagem inválida: {e}"}), 400
        
        # Armazenar dados da sessão
        SESSION_DATA[session_id] = {
            'filename': filename,
            'temp_path': str(temp_path),
            'width': width,
            'height': height,
            'upload_time': time.time()
        }
        
        # Gerar preview da imagem original
        img.thumbnail((400, 400), Image.Resampling.LANCZOS)
        preview_b64 = encode_image_base64(img, 'JPEG')
        
        return jsonify({
            "success": True,
            "session_id": session_id,
            "filename": filename,
            "width": width,
            "height": height,
            "preview": preview_b64
        })
        
    except RequestEntityTooLarge:
        return jsonify({"error": "Arquivo muito grande"}), 413
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/preview_animation', methods=['POST'])
@limiter.limit("10 per minute")
def preview_animation():
    """Gera preview da animação parallax"""
    try:
        data = request.get_json()
        session_id = data.get('session_id')
        motion_type = data.get('motion_type', 'zoom_parallax')
        
        if not session_id or session_id not in SESSION_DATA:
            return jsonify({"error": "Sessão inválida"}), 400
        
        session_info = SESSION_DATA[session_id]
        temp_path = session_info['temp_path']
        
        if not Path(temp_path).exists():
            return jsonify({"error": "Arquivo não encontrado"}), 404
        
        # Cache key para preview
        cache_key = f"{session_id}_{motion_type}_preview"
        if cache_key in PREVIEW_CACHE:
            return jsonify(PREVIEW_CACHE[cache_key])
        
        start_time = time.time()
        
        # Carregar imagem
        img = Image.open(temp_path)
        img_cv = np.array(img.convert('RGB'))[:, :, ::-1]  # RGB to BGR
        
        # Obter animador
        animator = get_animator()
        
        # Remover marca d'água
        img_clean = animator.remove_watermark(img_cv)
        
        # Melhorar qualidade
        img_hq = animator.enhance_quality(img_clean)
        
        # Gerar depth map
        depth_map = animator.generate_depth_map(img_hq)
        
        # Criar apenas alguns frames para preview (mais rápido)
        original_frames = animator.num_frames
        animator.num_frames = 15  # Preview com menos frames
        
        try:
            frames = animator.create_parallax_animation(img_hq, depth_map, motion_type)
            
            # Aplicar efeitos cinematográficos
            frames_enhanced = animator.add_cinematic_effects(frames)
            
            # Converter frames para base64 (apenas alguns para preview)
            preview_frames = []
            step = max(1, len(frames_enhanced) // 8)  # Máximo 8 frames para preview
            
            for i in range(0, len(frames_enhanced), step):
                frame = frames_enhanced[i]
                frame_pil = Image.fromarray(frame[:, :, ::-1])  # BGR to RGB
                frame_pil.thumbnail((300, 533), Image.Resampling.LANCZOS)  # Manter aspect ratio 9:16
                frame_b64 = encode_image_base64(frame_pil, 'JPEG')
                preview_frames.append(frame_b64)
            
        finally:
            animator.num_frames = original_frames  # Restaurar configuração original
        
        processing_time = int((time.time() - start_time) * 1000)
        
        result = {
            "success": True,
            "frames": preview_frames,
            "motion_type": motion_type,
            "frame_count": len(preview_frames),
            "processing_ms": processing_time
        }
        
        # Cache do resultado
        PREVIEW_CACHE[cache_key] = result
        if len(PREVIEW_CACHE) > MAX_CACHE_ITEMS:
            # Remove oldest cache entry
            oldest_key = next(iter(PREVIEW_CACHE))
            del PREVIEW_CACHE[oldest_key]
        
        return jsonify(result)
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/generate_video', methods=['POST'])
@limiter.limit("3 per minute")
def generate_video():
    """Gera vídeo parallax com tratamento robusto de erros"""
    try:
        # Validação de entrada JSON
        data = request.get_json()
        session_id = data.get('session_id')
        motion_type = data.get('motion_type', 'zoom_parallax')
        quality = data.get('quality', 'medium')
        
        if not session_id or session_id not in SESSION_DATA:
            return jsonify({'error': 'Sessão inválida'}), 400
        
        session_info = SESSION_DATA[session_id]
        temp_path = session_info['temp_path']
        
        if not Path(temp_path).exists():
            return jsonify({'error': 'Arquivo não encontrado'}), 404
        
        # Validar parâmetros
        if motion_type not in ['zoom_parallax', 'pan_left', 'pan_right']:
            motion_type = 'zoom_parallax'
        
        if quality not in ['low', 'medium', 'high']:
            quality = 'medium'
        
        # Carregar imagem
        img = Image.open(temp_path)
        img_cv = np.array(img.convert('RGB'))[:, :, ::-1]  # RGB to BGR
        
        # Obter animador
        animator = get_animator()
        
        # Configurar qualidade
        if quality == 'high':
            animator.fps = 60
            animator.num_frames = 60
        elif quality == 'low':
            animator.fps = 24
            animator.num_frames = 30
        else:  # medium
            animator.fps = 30
            animator.num_frames = 45
        
        # Processar imagem
        start_time = time.time()
        
        # Remover marca d'água
        img_clean = animator.remove_watermark(img_cv)
        
        # Melhorar qualidade
        img_hq = animator.enhance_quality(img_clean)
        
        # Gerar depth map
        depth_map = animator.generate_depth_map(img_hq)
        
        # Criar animação parallax
        frames = animator.create_parallax_animation(img_hq, depth_map, motion_type)
        
        # Aplicar efeitos cinematográficos
        frames_enhanced = animator.add_cinematic_effects(frames)
        
        # Salvar vídeo
        timestamp = int(time.time())
        video_filename = f"{session_id}_{motion_type}_{timestamp}.mp4"
        output_path = Path("./temp_videos") / video_filename
        
        # Criar diretório se não existir
        output_path.parent.mkdir(exist_ok=True)
        
        animator.save_video(frames_enhanced, str(output_path), quality)
        
        processing_time = int((time.time() - start_time) * 1000)
        
        # Verificar resultado
        if output_path.exists():
            file_size = output_path.stat().st_size
            if file_size < 1024:  # Menos de 1KB indica erro
                return jsonify({'error': 'Vídeo gerado é inválido'}), 500
            
            # Retornar URL do vídeo
            video_url = f"/download_video/{session_id}/{video_filename}"
            
            return jsonify({
                'success': True,
                'video_url': video_url,
                'filename': video_filename,
                'file_size': file_size,
                'motion_type': motion_type,
                'quality': quality,
                'processing_ms': processing_time
            })
        else:
            return jsonify({'error': 'Falha na geração do vídeo'}), 500
            
    except Exception as e:
        return jsonify({'error': f'Erro interno do servidor: {str(e)}'}), 500

@app.route('/download_video/<session_id>/<filename>')
@limiter.limit("30 per minute")
def download_video(session_id: str, filename: str):
    """Download do vídeo gerado"""
    try:
        if session_id not in SESSION_DATA:
            abort(404)
        
        # Verificar se o arquivo existe
        video_path = Path("./temp_videos") / filename
        if not video_path.exists():
            abort(404)
        
        return send_from_directory(
            "./temp_videos",
            filename,
            as_attachment=True,
            download_name=filename,
            mimetype='video/mp4'
        )
        
    except Exception:
        abort(404)

@app.route('/motion_types')
def get_motion_types():
    """Retorna tipos de movimento disponíveis"""
    motion_types = [
        {
            "id": "zoom_parallax",
            "name": "Zoom Parallax",
            "description": "Zoom progressivo com efeito parallax baseado em profundidade"
        },
        {
            "id": "pan_left",
            "name": "Pan Esquerda",
            "description": "Movimento panorâmico para a esquerda com parallax"
        },
        {
            "id": "pan_right",
            "name": "Pan Direita",
            "description": "Movimento panorâmico para a direita com parallax"
        }
    ]
    
    return jsonify({"motion_types": motion_types})

@app.route('/cleanup/<session_id>', methods=['POST'])
def cleanup_session(session_id: str):
    """Limpa arquivos temporários da sessão"""
    try:
        if session_id in SESSION_DATA:
            session_info = SESSION_DATA[session_id]
            
            # Remover arquivo de upload
            temp_path = Path(session_info['temp_path'])
            temp_path.unlink(missing_ok=True)
            
            # Remover vídeos gerados
            video_dir = Path("./temp_videos")
            for video_file in video_dir.glob(f"*{session_id}*"):
                video_file.unlink(missing_ok=True)
            
            # Remover da sessão
            del SESSION_DATA[session_id]
            
            # Limpar cache relacionado
            cache_keys_to_remove = [k for k in PREVIEW_CACHE.keys() if session_id in k]
            for key in cache_keys_to_remove:
                del PREVIEW_CACHE[key]
        
        return jsonify({"success": True})
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/metrics')
def metrics():
    """Endpoint de métricas Prometheus"""
    return generate_latest(), 200, {'Content-Type': CONTENT_TYPE_LATEST}

@app.route('/healthz')
def healthz():
    """Health check endpoint"""
    return jsonify({"status": "ok", "service": "parallax_animator"})

@app.errorhandler(RequestEntityTooLarge)
def handle_413(e):
    return jsonify({"error": "Arquivo muito grande para o limite atual", "code": 413}), 413

@app.errorhandler(TooManyRequests)
def handle_429(e):
    return jsonify({"error": "Muitas requisições: aguarde e tente novamente", "code": 429}), 429

# Limpeza automática de arquivos antigos (executada periodicamente)
def cleanup_old_files():
    """Remove arquivos temporários antigos (mais de 1 hora)"""
    try:
        current_time = time.time()
        sessions_to_remove = []
        
        for session_id, session_info in SESSION_DATA.items():
            if current_time - session_info['upload_time'] > 3600:  # 1 hora
                sessions_to_remove.append(session_id)
        
        for session_id in sessions_to_remove:
            cleanup_session(session_id)
            
    except Exception:
        pass

if __name__ == '__main__':
    create_temp_dirs()
    port = int(os.environ.get('PORT', '8002'))
    
    # Iniciar thread de limpeza
    import threading
    cleanup_thread = threading.Thread(target=lambda: [cleanup_old_files() for _ in iter(lambda: time.sleep(1800), None)], daemon=True)
    cleanup_thread.start()
    
    print(f"🎬 Parallax Animator Web UI iniciado em http://127.0.0.1:{port}")
    app.run(host='127.0.0.1', port=port, debug=False)