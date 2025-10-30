#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Parallax Animator 3D - Animador de Imagens Estáticas do Gemini
Cria efeitos parallax 3D profissionais para TikTok/Shorts

Funcionalidades:
- Remoção automática de marca d'água do Gemini
- Geração de depth map com Depth Anything V2
- Animação parallax 2.5D realista
- Melhorias de qualidade de imagem
- Efeitos cinematográficos
- Exportação otimizada para TikTok/Shorts (1080x1920, 30fps)

Autor: Gemini Image Processor Team
Licença: MIT - 100% Gratuito
"""

import cv2
import numpy as np
import os
import sys
import gc
import threading
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor
from pathlib import Path
from PIL import Image, ImageEnhance, ImageFilter
from tqdm import tqdm
import warnings
import logging
import time
import hashlib
import pickle

# Configurar logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Suprimir avisos desnecessários
warnings.filterwarnings("ignore", category=FutureWarning)
warnings.filterwarnings("ignore", category=UserWarning)

class PerformanceOptimizer:
    """Classe para otimizações de desempenho"""
    
    @staticmethod
    def get_optimal_threads():
        """Retorna número ótimo de threads baseado no hardware"""
        cpu_count = os.cpu_count()
        return min(cpu_count, 8) if cpu_count else 4
    
    @staticmethod
    def optimize_memory():
        """Força limpeza de memória"""
        gc.collect()
    
    @staticmethod
    def get_image_hash(image_path):
        """Gera hash único para cache de imagens"""
        with open(image_path, 'rb') as f:
            return hashlib.md5(f.read()).hexdigest()

class CacheManager:
    """Gerenciador de cache para modelos e resultados"""
    
    def __init__(self, cache_dir="./cache"):
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(exist_ok=True)
        self.depth_cache = {}
        self.model_cache = {}
    
    def get_depth_cache_path(self, image_hash):
        """Retorna caminho do cache para depth map"""
        return self.cache_dir / f"depth_{image_hash}.pkl"
    
    def save_depth_map(self, image_hash, depth_map):
        """Salva depth map no cache"""
        try:
            cache_path = self.get_depth_cache_path(image_hash)
            with open(cache_path, 'wb') as f:
                pickle.dump(depth_map, f)
        except Exception as e:
            logger.warning(f"⚠️ Erro ao salvar cache: {e}")
    
    def load_depth_map(self, image_hash):
        """Carrega depth map do cache"""
        try:
            cache_path = self.get_depth_cache_path(image_hash)
            if cache_path.exists():
                with open(cache_path, 'rb') as f:
                    return pickle.load(f)
        except Exception as e:
            logger.warning(f"⚠️ Erro ao carregar cache: {e}")
        return None

class ParallaxAnimator:
    """
    Classe principal para criar animações parallax 3D a partir de imagens estáticas
    """
    
    def __init__(self, input_folder="./gemini_images", output_folder="./videos_animados", use_cache=True, max_workers=None):
        """
        Inicializa o animador parallax
        
        Args:
            input_folder (str): Pasta com imagens de entrada
            output_folder (str): Pasta para salvar vídeos animados
            use_cache (bool): Usar cache para otimização
            max_workers (int): Número máximo de workers para processamento paralelo
        """
        self.input_folder = Path(input_folder)
        self.output_folder = Path(output_folder)
        self.output_folder.mkdir(exist_ok=True)
        
        # Configurações de vídeo para TikTok/Shorts
        self.target_width = 1080
        self.target_height = 1920
        self.fps = 30
        self.duration = 5.0  # segundos
        self.num_frames = int(self.fps * self.duration)
        
        # Otimizações de desempenho
        self.use_cache = use_cache
        self.max_workers = max_workers or PerformanceOptimizer.get_optimal_threads()
        self.cache_manager = CacheManager() if use_cache else None
        
        # Modelo de depth estimation (carregamento lazy)
        self.depth_model = None
        self._model_lock = threading.Lock()
        
        logger.info(f"🎬 Parallax Animator inicializado (OTIMIZADO)")
        logger.info(f"📁 Entrada: {self.input_folder}")
        logger.info(f"📁 Saída: {self.output_folder}")
        logger.info(f"🎯 Formato: {self.target_width}x{self.target_height} @ {self.fps}fps")
        logger.info(f"⚡ Workers: {self.max_workers}, Cache: {'✅' if use_cache else '❌'}")
    
    def _load_depth_model(self):
        """Carrega o modelo de depth estimation (lazy loading com thread safety)"""
        if self.depth_model is None:
            with self._model_lock:
                if self.depth_model is None:  # Double-check locking
                    try:
                        logger.info("🧠 Carregando Depth Anything V2...")
                        from transformers import pipeline
                        
                        # Detectar dispositivo disponível
                        device = "cuda" if self._is_cuda_available() else "cpu"
                        logger.info(f"🔧 Usando dispositivo: {device}")
                        
                        self.depth_model = pipeline(
                            "depth-estimation",
                            "depth-anything/Depth-Anything-V2-Small-hf",
                            device=device
                        )
                        logger.info("✅ Modelo carregado com sucesso!")
                    except ImportError:
                        logger.error("❌ Transformers não instalado. Execute: pip install transformers torch")
                        raise
                    except Exception as e:
                        logger.error(f"❌ Erro ao carregar modelo: {e}")
                        raise
    
    def _is_cuda_available(self):
        """Verifica se CUDA está disponível"""
        try:
            import torch
            return torch.cuda.is_available()
        except ImportError:
            return False
    
    def remove_watermark(self, image):
        """
        Remove a marca d'água "AI" do canto inferior direito das imagens do Gemini
        
        Args:
            image (np.ndarray): Imagem de entrada
            
        Returns:
            np.ndarray: Imagem sem marca d'água
        """
        try:
            h, w = image.shape[:2]
            
            # Região da marca d'água (canto inferior direito)
            watermark_region = image[h-60:h, w-80:w]
            
            # Detectar marca d'água "AI" usando template matching
            gray_region = cv2.cvtColor(watermark_region, cv2.COLOR_BGR2GRAY)
            
            # Se detectar texto na região, aplicar inpainting
            if np.std(gray_region) > 20:  # Há variação suficiente (possível texto)
                # Criar máscara para inpainting
                mask = np.zeros(image.shape[:2], np.uint8)
                mask[h-60:h, w-80:w] = 255
                
                # Aplicar inpainting para remover marca d'água
                result = cv2.inpaint(image, mask, 3, cv2.INPAINT_TELEA)
                logger.debug("🧹 Marca d'água removida")
                return result
            
            return image
            
        except Exception as e:
            logger.warning(f"⚠️ Erro ao remover marca d'água: {e}")
            return image
    
    def enhance_quality(self, image):
        """
        Melhora a qualidade da imagem com otimizações vetorizadas
        
        Args:
            image (np.ndarray): Imagem de entrada
            
        Returns:
            np.ndarray: Imagem com qualidade melhorada
        """
        try:
            # Converter para PIL para processamento mais eficiente
            img_pil = Image.fromarray(cv2.cvtColor(image, cv2.COLOR_BGR2RGB))
            
            # Aplicar melhorias usando PIL (mais rápido que OpenCV para estas operações)
            enhancer = ImageEnhance.Sharpness(img_pil)
            img_pil = enhancer.enhance(1.2)
            
            enhancer = ImageEnhance.Contrast(img_pil)
            img_pil = enhancer.enhance(1.1)
            
            enhancer = ImageEnhance.Color(img_pil)
            img_pil = enhancer.enhance(1.05)
            
            # Aplicar filtro de denoising suave
            img_pil = img_pil.filter(ImageFilter.SMOOTH_MORE)
            
            # Converter de volta para OpenCV
            enhanced = cv2.cvtColor(np.array(img_pil), cv2.COLOR_RGB2BGR)
            
            # Redimensionar para resolução alvo usando interpolação otimizada
            if enhanced.shape[:2] != (self.target_height, self.target_width):
                enhanced = cv2.resize(enhanced, (self.target_width, self.target_height), cv2.INTER_LANCZOS4)
            
            logger.debug("✨ Qualidade melhorada")
            return enhanced
            
        except Exception as e:
            logger.warning(f"⚠️ Erro ao melhorar qualidade: {e}")
            # Fallback: apenas redimensionar
            return cv2.resize(image, (self.target_width, self.target_height), cv2.INTER_LANCZOS4)
    
    def generate_depth_map(self, image, image_hash=None):
        """
        Gera mapa de profundidade usando Depth Anything V2 com cache
        
        Args:
            image (np.ndarray): Imagem de entrada
            image_hash (str): Hash da imagem para cache
            
        Returns:
            np.ndarray: Mapa de profundidade normalizado (0-255)
        """
        # Verificar cache primeiro
        if self.use_cache and image_hash and self.cache_manager:
            cached_depth = self.cache_manager.load_depth_map(image_hash)
            if cached_depth is not None:
                logger.debug("🗺️ Depth map carregado do cache")
                return cached_depth
        
        try:
            self._load_depth_model()
            
            # Converter para PIL RGB
            img_pil = Image.fromarray(cv2.cvtColor(image, cv2.COLOR_BGR2RGB))
            
            # Gerar depth map
            depth_result = self.depth_model(img_pil)
            depth_array = np.array(depth_result["depth"])
            
            # Normalizar para 0-255 usando operações vetorizadas
            depth_normalized = cv2.normalize(depth_array, None, 0, 255, cv2.NORM_MINMAX).astype(np.uint8)
            
            # Redimensionar para resolução alvo
            depth_resized = cv2.resize(depth_normalized, (self.target_width, self.target_height), cv2.INTER_LINEAR)
            
            # Salvar no cache
            if self.use_cache and image_hash and self.cache_manager:
                self.cache_manager.save_depth_map(image_hash, depth_resized)
            
            logger.debug("🗺️ Depth map gerado")
            return depth_resized
            
        except Exception as e:
            logger.warning(f"⚠️ Erro ao gerar depth map: {e}")
            # Fallback: criar depth map sintético otimizado
            h, w = self.target_height, self.target_width
            y, x = np.ogrid[:h, :w]
            center_y, center_x = h // 2, w // 2
            
            # Criar gradiente radial como depth map (vetorizado)
            distance = np.sqrt((x - center_x)**2 + (y - center_y)**2)
            max_distance = np.sqrt(center_x**2 + center_y**2)
            depth_fallback = (255 * (1 - distance / max_distance)).astype(np.uint8)
            
            return depth_fallback
    
    def create_parallax_animation_optimized(self, image, depth_map, motion_type="zoom_parallax"):
        """
        Cria animação parallax 2.5D otimizada com processamento paralelo
        
        Args:
            image (np.ndarray): Imagem de entrada
            depth_map (np.ndarray): Mapa de profundidade
            motion_type (str): Tipo de movimento
            
        Returns:
            list: Lista de frames da animação
        """
        try:
            # Normalizar depth map para 0-1
            depth_norm = depth_map.astype(np.float32) / 255.0
            
            # Criar coordenadas de mapeamento
            h, w = image.shape[:2]
            cx, cy = w // 2, h // 2
            
            # Pré-calcular coordenadas base
            y_coords, x_coords = np.ogrid[:h, :w]
            
            def generate_frame(frame_idx):
                """Gera um frame individual (para processamento paralelo)"""
                t = frame_idx / (self.num_frames - 1)  # 0 a 1
                
                # Criar mapas de coordenadas
                if motion_type == "zoom_parallax":
                    # Zoom progressivo com parallax
                    zoom_factor = 1.0 + (0.25 * t)
                    
                    # Aplicar zoom centralizado (vetorizado)
                    new_x = cx + (x_coords - cx) / zoom_factor
                    new_y = cy + (y_coords - cy) / zoom_factor
                    
                    # Aplicar parallax baseado na profundidade
                    parallax_strength = 20 * t
                    parallax_offset_x = (depth_norm - 0.5) * parallax_strength
                    parallax_offset_y = (depth_norm - 0.5) * parallax_strength * 0.5
                    
                    map_x = new_x + parallax_offset_x
                    map_y = new_y + parallax_offset_y
                    
                elif motion_type == "pan_left":
                    # Movimento panorâmico para esquerda
                    pan_amount = -50 * t
                    map_x = x_coords + pan_amount + (depth_norm - 0.5) * 15 * t
                    map_y = y_coords + (depth_norm - 0.5) * 8 * t
                    
                elif motion_type == "pan_right":
                    # Movimento panorâmico para direita
                    pan_amount = 50 * t
                    map_x = x_coords + pan_amount + (depth_norm - 0.5) * 15 * t
                    map_y = y_coords + (depth_norm - 0.5) * 8 * t
                
                # Aplicar remapeamento
                frame = cv2.remap(
                    image, map_x.astype(np.float32), map_y.astype(np.float32), 
                    cv2.INTER_LINEAR, 
                    borderMode=cv2.BORDER_REFLECT
                )
                
                return frame
            
            logger.info(f"🎬 Criando {self.num_frames} frames de animação (paralelo)...")
            
            # Processamento paralelo dos frames
            with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
                frames = list(tqdm(
                    executor.map(generate_frame, range(self.num_frames)),
                    total=self.num_frames,
                    desc="Gerando frames"
                ))
            
            logger.info("✅ Animação parallax criada")
            return frames
            
        except Exception as e:
            logger.error(f"❌ Erro ao criar animação parallax: {e}")
            # Fallback: retornar frames estáticos
            return [image] * self.num_frames
    
    # Alias para compatibilidade
    def create_parallax_animation(self, image, depth_map, motion_type="zoom_parallax"):
        return self.create_parallax_animation_optimized(image, depth_map, motion_type)

    def add_cinematic_effects(self, frames):
        """
        Adiciona efeitos cinematográficos como vinheta
        
        Args:
            frames (list): Lista de frames
            
        Returns:
            list: Frames com efeitos aplicados
        """
        try:
            enhanced_frames = []
            
            # Criar máscara de vinheta
            h, w = frames[0].shape[:2]
            
            # Criar kernels gaussianos para vinheta
            kernel_x = cv2.getGaussianKernel(w, w / 2.5)
            kernel_y = cv2.getGaussianKernel(h, h / 2.5)
            vignette_mask = (kernel_y * kernel_x.T)
            vignette_mask = vignette_mask / vignette_mask.max()
            
            # Expandir para 3 canais
            vignette_3ch = np.stack([vignette_mask] * 3, axis=-1)
            
            logger.info("🎭 Aplicando efeitos cinematográficos...")
            
            for frame in tqdm(frames, desc="Aplicando vinheta"):
                # Aplicar vinheta suave
                frame_with_vignette = (
                    frame.astype(np.float32) * vignette_3ch * 0.8 + 
                    frame.astype(np.float32) * 0.2
                ).astype(np.uint8)
                
                enhanced_frames.append(frame_with_vignette)
            
            logger.info("✅ Efeitos cinematográficos aplicados")
            return enhanced_frames
            
        except Exception as e:
            logger.warning(f"⚠️ Erro ao aplicar efeitos: {e}")
            return frames
    
    def save_video(self, frames, output_path, quality="high"):
        """
        Salva frames como vídeo MP4 otimizado para TikTok/Shorts
        
        Args:
            frames (list): Lista de frames
            output_path (str): Caminho de saída
            quality (str): Qualidade do vídeo ("high", "medium", "low")
        """
        try:
            # Configurar codec e qualidade
            if quality == "high":
                fourcc = cv2.VideoWriter_fourcc(*'mp4v')
            else:
                fourcc = cv2.VideoWriter_fourcc(*'XVID')
            
            # Criar writer de vídeo
            out = cv2.VideoWriter(
                str(output_path), 
                fourcc, 
                self.fps, 
                (self.target_width, self.target_height)
            )
            
            if not out.isOpened():
                raise Exception("Não foi possível abrir o writer de vídeo")
            
            logger.info(f"💾 Salvando vídeo: {output_path}")
            
            # Escrever frames
            for frame in tqdm(frames, desc="Salvando vídeo"):
                out.write(frame)
            
            out.release()
            
            # Verificar se o arquivo foi criado
            if Path(output_path).exists():
                file_size = Path(output_path).stat().st_size / (1024 * 1024)  # MB
                logger.info(f"✅ Vídeo salvo: {file_size:.1f}MB")
            else:
                raise Exception("Arquivo de vídeo não foi criado")
                
        except Exception as e:
            logger.error(f"❌ Erro ao salvar vídeo: {e}")
            raise
    
    def process_single_image(self, image_path, motion_type="zoom_parallax"):
        """
        Processa uma única imagem e cria animação parallax
        
        Args:
            image_path (str): Caminho da imagem
            motion_type (str): Tipo de movimento
            
        Returns:
            str: Caminho do vídeo gerado
        """
        try:
            image_path = Path(image_path)
            logger.info(f"🖼️ Processando: {image_path.name}")
            
            # 1. Carregar imagem
            image = cv2.imread(str(image_path))
            if image is None:
                raise Exception(f"Não foi possível carregar a imagem: {image_path}")
            
            # 2. Remover marca d'água do Gemini
            logger.info("🧹 Removendo marca d'água...")
            image_clean = self.remove_watermark(image)
            
            # 3. Melhorar qualidade
            logger.info("✨ Melhorando qualidade...")
            image_hq = self.enhance_quality(image_clean)
            
            # 4. Gerar depth map
            logger.info("🗺️ Gerando mapa de profundidade...")
            depth_map = self.generate_depth_map(image_hq)
            
            # 5. Criar animação parallax
            logger.info("🎬 Criando animação parallax...")
            frames = self.create_parallax_animation(image_hq, depth_map, motion_type)
            
            # 6. Adicionar efeitos cinematográficos
            logger.info("🎭 Adicionando efeitos cinematográficos...")
            frames_enhanced = self.add_cinematic_effects(frames)
            
            # 7. Salvar vídeo
            output_filename = f"{image_path.stem}_{motion_type}.mp4"
            output_path = self.output_folder / output_filename
            
            logger.info("💾 Salvando vídeo...")
            self.save_video(frames_enhanced, output_path)
            
            logger.info(f"🎉 Processamento concluído: {output_path}")
            return str(output_path)
            
        except Exception as e:
            logger.error(f"❌ Erro ao processar {image_path}: {e}")
            raise
    
    def batch_process(self, motion_types=None):
        """
        Processa todas as imagens da pasta de entrada em lote
        
        Args:
            motion_types (list): Lista de tipos de movimento a aplicar
        """
        if motion_types is None:
            motion_types = ["zoom_parallax"]
        
        # Encontrar todas as imagens
        image_extensions = {'.png', '.jpg', '.jpeg', '.bmp', '.tiff'}
        image_files = [
            f for f in self.input_folder.iterdir() 
            if f.suffix.lower() in image_extensions and f.is_file()
        ]
        
        if not image_files:
            logger.warning(f"⚠️ Nenhuma imagem encontrada em {self.input_folder}")
            return
        
        logger.info(f"📁 Encontradas {len(image_files)} imagens")
        logger.info(f"🎬 Tipos de movimento: {motion_types}")
        
        total_videos = len(image_files) * len(motion_types)
        processed = 0
        
        try:
            for image_file in image_files:
                for motion_type in motion_types:
                    try:
                        logger.info(f"\n{'='*60}")
                        logger.info(f"📊 Progresso: {processed + 1}/{total_videos}")
                        
                        output_path = self.process_single_image(image_file, motion_type)
                        processed += 1
                        
                        logger.info(f"✅ Vídeo criado: {Path(output_path).name}")
                        
                    except Exception as e:
                        logger.error(f"❌ Falha ao processar {image_file.name} com {motion_type}: {e}")
                        continue
            
            logger.info(f"\n🎉 Processamento em lote concluído!")
            logger.info(f"📊 {processed}/{total_videos} vídeos criados com sucesso")
            logger.info(f"📁 Vídeos salvos em: {self.output_folder}")
            
        except KeyboardInterrupt:
            logger.info("\n⏹️ Processamento interrompido pelo usuário")
        except Exception as e:
            logger.error(f"❌ Erro no processamento em lote: {e}")


def main():
    """Função principal do programa"""
    print("🎬 Parallax Animator 3D - Animador de Imagens do Gemini")
    print("=" * 60)
    print("✨ Cria efeitos parallax 3D profissionais para TikTok/Shorts")
    print("🆓 100% Gratuito - Sem marca d'água")
    print("=" * 60)
    
    try:
        # Verificar se as pastas existem
        input_folder = Path("./gemini_images")
        if not input_folder.exists():
            print(f"📁 Criando pasta de entrada: {input_folder}")
            input_folder.mkdir(exist_ok=True)
            print("ℹ️ Coloque suas imagens do Gemini na pasta 'gemini_images'")
            return
        
        # Criar animador
        animator = ParallaxAnimator(
            input_folder="./gemini_images",
            output_folder="./videos_animados"
        )
        
        # Tipos de movimento disponíveis
        motion_types = ["zoom_parallax", "pan_left", "pan_right"]
        
        print("\n🎯 Tipos de movimento disponíveis:")
        for i, motion in enumerate(motion_types, 1):
            print(f"  {i}. {motion}")
        
        print("\n🚀 Iniciando processamento em lote...")
        print("⏹️ Pressione Ctrl+C para interromper")
        
        # Processar com movimento padrão (zoom_parallax)
        animator.batch_process(motion_types=["zoom_parallax"])
        
    except KeyboardInterrupt:
        print("\n⏹️ Programa interrompido pelo usuário")
    except Exception as e:
        logger.error(f"❌ Erro fatal: {e}")
        print(f"\n❌ Erro: {e}")
        print("💡 Verifique se todas as dependências estão instaladas:")
        print("   pip install opencv-python numpy pillow torch transformers tqdm")


if __name__ == "__main__":
    main()