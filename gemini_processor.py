#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
Gemini Image Processor

Este programa processa fotos geradas pelo Gemini AI com as seguintes funcionalidades:
1. Remoção de marca d'água do Gemini
2. Upscaling e melhoria de qualidade
3. Otimização para TikTok e Shorts
4. Processamento em lote

Autor: AI Assistant
"""

import cv2
import numpy as np
from PIL import Image, ImageEnhance, ImageFilter
import os
import sys
import time
import argparse
from concurrent.futures import ThreadPoolExecutor
from tqdm import tqdm
import logging
import json

# Configurar logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("gemini_processor.log"),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger("GeminiProcessor")

# Inicialização preguiçosa de RealESRGAN: evitar import pesado na carga do módulo
REALESRGAN_AVAILABLE = False


class GeminiImageProcessor:
    """Classe para processar imagens geradas pelo Gemini AI."""
    
    def __init__(self, input_folder, output_folder, options=None):
        """
        Inicializa o processador de imagens Gemini.
        
        Args:
            input_folder (str): Pasta com as imagens originais
            output_folder (str): Pasta para salvar as imagens processadas
            options (dict, optional): Opções de configuração
        """
        self.input_folder = os.path.abspath(input_folder)
        self.output_folder = os.path.abspath(output_folder)
        
        # Configurações padrão
        self.default_options = {
            "watermark_removal_method": "TELEA",  # ou "NS"
            "watermark_radius": 5,
            "watermark_blend": 0.7,
            "upscale_factor": 4,
            "target_resolution": (1080, 1920),  # Formato TikTok/Shorts (9:16)
            "portrait_fit": "auto-crop",  # modo único ativo
            "sharpness_factor": 1.8,
            "contrast_factor": 1.3,
            "brightness_factor": 1.1,
            "saturation_factor": 1.2,
            "denoise_strength": 10,
            "jpeg_quality": 95,
            "debug_mode": False,
            "add_custom_watermark": False,
            "custom_watermark_text": "",
            "save_exif": True,
            "checkpoint_enabled": True
        }
        
        # Sobrescrever configurações padrão com as fornecidas
        self.options = self.default_options.copy()
        if options:
            self.options.update(options)
            
        # Criar pastas de saída se não existirem
        os.makedirs(self.output_folder, exist_ok=True)
        
        # Pasta para arquivos temporários e checkpoints
        self.temp_folder = os.path.join(self.output_folder, ".temp")
        os.makedirs(self.temp_folder, exist_ok=True)
        
        # Arquivo de checkpoint
        self.checkpoint_file = os.path.join(self.temp_folder, "checkpoint.json")
        
        # Inicializar modelo RealESRGAN apenas quando necessário
        self.esrgan_model = None
        self.realesrgan_available = False
        try:
            upscale_factor = int(self.options.get("upscale_factor", 1) or 1)
        except Exception:
            upscale_factor = 1
        if upscale_factor > 1:
            # Evitar tentativa se pesos não existirem
            weights_path = os.path.join("weights", "RealESRGAN_x4plus.pth")
            if os.path.isfile(weights_path):
                ok = self._init_esrgan_model(weights_path)
                self.realesrgan_available = bool(ok)
                if not self.realesrgan_available:
                    logger.warning("RealESRGAN indisponível; usando upscaling alternativo.")
            else:
                logger.warning("Peso RealESRGAN_x4plus.pth não encontrado; usando upscaling alternativo.")
        
        logger.info("Processador de imagens Gemini inicializado com sucesso.")
        logger.info(f"Pasta de entrada: {self.input_folder}")
        logger.info(f"Pasta de saída: {self.output_folder}")
    
    def _init_esrgan_model(self, model_path: str):
        """Inicializa o modelo RealESRGAN para upscaling."""
        try:
            from basicsr.archs.rrdbnet_arch import RRDBNet  # import leve apenas quando necessário
            from realesrgan import RealESRGANer
        except ImportError:
            logger.warning("RealESRGAN não encontrado. Upscaling será limitado.")
            return False
        try:
            model = RRDBNet(num_in_ch=3, num_out_ch=3, num_feat=64, num_block=23, num_grow_ch=32, scale=4)
            self.esrgan_model = RealESRGANer(
                scale=4,
                model_path=model_path,
                model=model,
                tile=0,
                tile_pad=10,
                pre_pad=0,
                half=True
            )
            logger.info("Modelo RealESRGAN inicializado com sucesso.")
            return True
        except Exception as e:
            logger.error(f"Erro ao inicializar modelo RealESRGAN: {e}")
            return False
    
    def detect_watermark(self, image):
        """
        Detecção aprimorada de marca d'água "AI" usando análise multi-canal,
        threshold adaptativo e contornos hierárquicos.

        Args:
            image (numpy.ndarray): Imagem em formato OpenCV (BGR)

        Returns:
            tuple: (mask, (x, y, w, h))
        """
        h, w = image.shape[:2]
        sensitivity = float(self.options.get("watermark_sensitivity", 0.6))
        sensitivity = max(0.1, min(1.0, sensitivity))

        # Região de interesse preferencial (canto inferior direito)
        roi_w = max(16, int(w * 0.20))
        roi_h = max(16, int(h * 0.20))
        rx = max(w - roi_w, 0)
        ry = max(h - roi_h, 0)

        bgr = image
        gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
        hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
        ycrcb = cv2.cvtColor(bgr, cv2.COLOR_BGR2YCrCb)

        # Recortar ROI
        gray_roi = gray[ry:h, rx:w]
        v_roi = hsv[ry:h, rx:w, 2]
        y_roi = ycrcb[ry:h, rx:w, 0]

        # Suavização leve
        ksize = 5
        gray_blur = cv2.GaussianBlur(gray_roi, (ksize, ksize), 0)
        v_blur = cv2.GaussianBlur(v_roi, (ksize, ksize), 0)
        y_blur = cv2.GaussianBlur(y_roi, (ksize, ksize), 0)

        # Threshold adaptativo com ganho conforme sensibilidade
        # C menor -> mais sensível; blockSize ajustado com tamanho
        block = 11
        C_base = 2.0
        C = max(0.5, C_base * (1.0 - sensitivity))
        th_gray = cv2.adaptiveThreshold(gray_blur, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                                        cv2.THRESH_BINARY, block, C)
        th_v = cv2.adaptiveThreshold(v_blur, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                                     cv2.THRESH_BINARY, block, C)
        th_y = cv2.adaptiveThreshold(y_blur, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                                     cv2.THRESH_BINARY, block, C)

        # Combinar mapas e reforçar bordas
        edges = cv2.Canny(gray_blur, 50, 150)
        combined = cv2.bitwise_or(edges, cv2.bitwise_or(th_gray, cv2.bitwise_or(th_v, th_y)))
        kernel = np.ones((3, 3), np.uint8)
        combined = cv2.morphologyEx(combined, cv2.MORPH_CLOSE, kernel, iterations=2)
        combined = cv2.dilate(combined, kernel, iterations=1)

        # Contornos hierárquicos
        contours, hierarchy = cv2.findContours(combined, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)
        min_area = int((roi_w * roi_h) * (0.005 * sensitivity))  # área mínima relativa
        best_rect = None
        best_area = 0
        mask_roi = np.zeros_like(combined, dtype=np.uint8)
        for cnt in contours:
            area = cv2.contourArea(cnt)
            if area < max(50, min_area):
                continue
            x, y, ww, hh = cv2.boundingRect(cnt)
            # Preferir padrões alongados e com tamanho moderado
            aspect = ww / float(hh + 1e-6)
            if 0.4 <= aspect <= 3.0:
                cv2.drawContours(mask_roi, [cnt], -1, 255, thickness=-1)
                if area > best_area:
                    best_area = area
                    best_rect = (x, y, ww, hh)

        # Fallback: se nada encontrado, usar toda a ROI com máscara suave
        if best_rect is None:
            mask_roi[:, :] = 255
            best_rect = (0, 0, roi_w, roi_h)

        # Montar máscara na imagem cheia
        mask = np.zeros((h, w), dtype=np.uint8)
        mask[ry:h, rx:w] = mask_roi
        wx, wy, ww, hh = best_rect
        watermark_coords = (rx + wx, ry + wy, ww, hh)

        if self.options["debug_mode"]:
            dbg = image.copy()
            cv2.rectangle(dbg, (rx, ry), (w, h), (0, 255, 0), 2)
            bx, by, bw, bh = watermark_coords
            cv2.rectangle(dbg, (bx, by), (bx + bw, by + bh), (0, 0, 255), 2)
            cv2.imwrite(os.path.join(self.temp_folder, "watermark_roi.png"), dbg)
            cv2.imwrite(os.path.join(self.temp_folder, "watermark_mask.png"), mask)

        return mask, watermark_coords
    
    def remove_watermark(self, image, mask):
        """
        Remoção híbrida inteligente + pós-processamento e blend de gradiente.

        Args:
            image (numpy.ndarray): BGR
            mask (numpy.ndarray): Máscara binária (0/255)
        Returns:
            numpy.ndarray: Imagem sem marca d'água
        """
        h, w = image.shape[:2]
        blend_alpha = float(self.options.get("watermark_blend", 0.7))
        blend_alpha = max(0.5, min(1.0, blend_alpha))

        # Área e bounding box
        ys, xs = np.where(mask > 0)
        if len(xs) == 0:
            return image.copy()
        x1, x2 = int(xs.min()), int(xs.max())
        y1, y2 = int(ys.min()), int(ys.max())
        bw, bh = x2 - x1 + 1, y2 - y1 + 1
        area = bw * bh

        # Métrica de textura local (variância do Laplaciano)
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        lap = cv2.Laplacian(gray[y1:y2+1, x1:x2+1], cv2.CV_32F)
        texture_var = float(lap.var())

        # Seleção de método
        filled = None
        if max(bw, bh) < 50:
            # Pequenas áreas: Inpainting TELEA rápido
            filled = cv2.inpaint(image, mask, 3, cv2.INPAINT_TELEA)
        elif max(bw, bh) <= 200:
            # Áreas médias: gerar preenchimento base e refinar com seamlessClone
            base = cv2.inpaint(image, mask, 5, cv2.INPAINT_NS)
            center = (x1 + bw // 2, y1 + bh // 2)
            # Máscara 3 canais para clone
            mask3 = cv2.merge([mask, mask, mask])
            try:
                filled = cv2.seamlessClone(base, image, mask3, center, cv2.MIXED_CLONE)
            except Exception:
                filled = base
        else:
            # Grandes áreas: fallback estilo PatchMatch (NS com raio maior)
            radius = max(7, int(max(bw, bh) * 0.05))
            # Ajuste conforme textura: regiões complexas -> maior raio
            if texture_var > 50.0:
                radius = int(radius * 1.3)
            filled = cv2.inpaint(image, mask, radius, cv2.INPAINT_NS)

        # Pós-processamento: filtros preservando borda e suavização
        work = filled.copy()
        try:
            work = cv2.edgePreservingFilter(work, flags=1, sigma_s=64, sigma_r=0.4)
        except Exception:
            # fallback
            pass
        work = cv2.bilateralFilter(work, d=9, sigmaColor=85, sigmaSpace=85)

        # Blend de gradiente com máscara de transição
        mask_float = (mask.astype(np.float32) / 255.0)
        sigma = max(2.0, 0.5 * max(bw, bh))
        soft = cv2.GaussianBlur(mask_float, (0, 0), sigma)
        soft3 = np.dstack([soft] * 3)

        # Correção gamma automática baseada em diferença de luminância
        src_lum = gray[y1:y2+1, x1:x2+1].mean()
        dst_lum = cv2.cvtColor(work, cv2.COLOR_BGR2GRAY)[y1:y2+1, x1:x2+1].mean()
        gamma = 1.0
        if dst_lum > 1e-3 and src_lum > 1e-3:
            ratio = src_lum / dst_lum
            gamma = max(0.7, min(1.3, ratio))
        # Aplicar gamma ao preenchimento antes do blend
        work_f = work.astype(np.float32) / 255.0
        work_gamma = np.clip(work_f ** (1.0 / gamma), 0.0, 1.0)

        # Mistura final
        out = (soft3 * (blend_alpha * (work_gamma * 255.0)) + (1.0 - soft3) * image.astype(np.float32)).astype(np.uint8)

        # Suavização local apenas na área dilatada
        dil = cv2.dilate(mask, np.ones((5, 5), np.uint8), iterations=1)
        out_sm = cv2.bilateralFilter(out, d=7, sigmaColor=65, sigmaSpace=65)
        dil3 = np.dstack([(dil / 255.0)] * 3)
        output = (dil3 * out_sm.astype(np.float32) + (1.0 - dil3) * out.astype(np.float32)).astype(np.uint8)

        logger.info(f"Remoção híbrida aplicada (area={area}, blend={blend_alpha:.2f}, gamma={gamma:.2f}).")

        if self.options["debug_mode"]:
            cv2.imwrite(os.path.join(self.temp_folder, "watermark_filled.png"), filled)
            cv2.imwrite(os.path.join(self.temp_folder, "watermark_output.png"), output)

        return output
    
    def upscale_image(self, image):
        """
        Aumenta a resolução da imagem usando RealESRGAN ou métodos alternativos.
        
        Args:
            image (numpy.ndarray): Imagem em formato OpenCV (BGR)
            
        Returns:
            numpy.ndarray: Imagem com resolução aumentada
        """
        # Se RealESRGAN estiver disponível, usar para upscaling
        if self.esrgan_model:
            try:
                # RealESRGAN espera imagem RGB
                img_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
                
                # Processar com RealESRGAN
                output, _ = self.esrgan_model.enhance(img_rgb)
                
                # Converter de volta para BGR
                upscaled = cv2.cvtColor(output, cv2.COLOR_RGB2BGR)
                
                if self.options["debug_mode"]:
                    cv2.imwrite(os.path.join(self.temp_folder, "upscaled_esrgan.png"), upscaled)
                
                return upscaled
            except Exception as e:
                logger.error(f"Erro no upscaling com RealESRGAN: {e}")
        # Método alternativo: Usar cv2.resize com interpolação
        logger.info("Usando método alternativo para upscaling (cv2.resize)")
        height, width = image.shape[:2]
        new_height = height * self.options["upscale_factor"]
        new_width = width * self.options["upscale_factor"]
        
        upscaled = cv2.resize(
            image, 
            (new_width, new_height), 
            interpolation=cv2.INTER_LANCZOS4
        )
        
        if self.options["debug_mode"]:
            cv2.imwrite(os.path.join(self.temp_folder, "upscaled_cv2.png"), upscaled)
            
        return upscaled
    
    def enhance_quality(self, image):
        """
        Melhora a qualidade da imagem (nitidez, contraste, cores).
        
        Args:
            image (numpy.ndarray): Imagem em formato OpenCV (BGR)
            
        Returns:
            numpy.ndarray: Imagem com qualidade melhorada
        """
        # Converter de OpenCV (BGR) para PIL (RGB)
        image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        pil_image = Image.fromarray(image_rgb)
        
        # 1. Redução de ruído (usando OpenCV)
        denoised = cv2.fastNlMeansDenoisingColored(
            image,
            None,
            h=self.options["denoise_strength"],
            hColor=self.options["denoise_strength"],
            templateWindowSize=7,
            searchWindowSize=21
        )
        
        # Converter de volta para PIL
        denoised_rgb = cv2.cvtColor(denoised, cv2.COLOR_BGR2RGB)
        pil_image = Image.fromarray(denoised_rgb)
        
        # 2. Aumentar nitidez
        enhancer = ImageEnhance.Sharpness(pil_image)
        pil_image = enhancer.enhance(self.options["sharpness_factor"])
        
        # 3. Melhorar contraste
        enhancer = ImageEnhance.Contrast(pil_image)
        pil_image = enhancer.enhance(self.options["contrast_factor"])
        
        # 4. Ajustar brilho
        enhancer = ImageEnhance.Brightness(pil_image)
        pil_image = enhancer.enhance(self.options["brightness_factor"])
        
        # 5. Ajustar saturação (cores mais vibrantes)
        enhancer = ImageEnhance.Color(pil_image)
        pil_image = enhancer.enhance(self.options["saturation_factor"])
        
        # 6. Aplicar filtro de detalhes
        pil_image = pil_image.filter(ImageFilter.DETAIL)
        
        # Converter de volta para OpenCV (BGR)
        enhanced = cv2.cvtColor(np.array(pil_image), cv2.COLOR_RGB2BGR)
        
        if self.options["debug_mode"]:
            cv2.imwrite(os.path.join(self.temp_folder, "enhanced.png"), enhanced)
            
        return enhanced
    
    def optimize_for_social(self, image):
        """
        Otimiza a imagem para redes sociais (TikTok/Shorts) em 1080x1920
        usando somente o modo auto-crop (preenche sem bordas e preserva proporção).
        """
        target_width, target_height = self.options["target_resolution"]

        height, width = image.shape[:2]
        target_ratio = target_width / target_height
        img_ratio = width / height

        # Crop central para atingir 9:16 sem distorção
        if img_ratio > target_ratio:
            new_w = int(target_ratio * height)
            x0 = max((width - new_w) // 2, 0)
            crop = image[:, x0:x0+new_w]
        else:
            new_h = int(width / target_ratio)
            y0 = max((height - new_h) // 2, 0)
            crop = image[y0:y0+new_h, :]

        canvas = cv2.resize(crop, (target_width, target_height), interpolation=cv2.INTER_LANCZOS4)
        logger.info(f"Portrait fit 'auto-crop' aplicado para {target_width}x{target_height}.")

        # Marca d'água personalizada opcional
        if self.options["add_custom_watermark"] and self.options["custom_watermark_text"]:
            text = self.options["custom_watermark_text"]
            font = cv2.FONT_HERSHEY_SIMPLEX
            font_scale = 1
            font_thickness = 2
            text_size = cv2.getTextSize(text, font, font_scale, font_thickness)[0]
            text_x = target_width - text_size[0] - 10
            text_y = target_height - 10
            cv2.putText(canvas, text, (text_x+2, text_y+2), font, font_scale, (0, 0, 0), font_thickness)
            cv2.putText(canvas, text, (text_x, text_y), font, font_scale, (255, 255, 255), font_thickness)

        if self.options["debug_mode"]:
            cv2.imwrite(os.path.join(self.temp_folder, "optimized_social.png"), canvas)
        return canvas
    
    def process_single_image(self, image_path):
        """
        Processa uma única imagem com o pipeline completo.
        
        Args:
            image_path (str): Caminho para a imagem a ser processada
            
        Returns:
            bool: True se o processamento foi bem-sucedido, False caso contrário
        """
        try:
            # Verificar se a imagem já foi processada
            rel_path = os.path.relpath(image_path, self.input_folder)
            output_path = os.path.join(self.output_folder, rel_path)
            
            # Criar diretório de saída se não existir
            os.makedirs(os.path.dirname(output_path), exist_ok=True)
            
            # Verificar se o arquivo já existe
            if os.path.exists(output_path):
                logger.info(f"Imagem já processada: {rel_path}")
                return True
            
            # Carregar imagem
            image = cv2.imread(image_path)
            if image is None:
                logger.error(f"Não foi possível carregar a imagem: {image_path}")
                return False
            
            # 1. Detectar marca d'água
            mask, watermark_coords = self.detect_watermark(image)
            
            # 2. Remover marca d'água
            image_no_watermark = self.remove_watermark(image, mask)
            
            # 3. Upscaling
            upscaled = self.upscale_image(image_no_watermark)
            
            # 4. Melhorar qualidade
            enhanced = self.enhance_quality(upscaled)
            
            # 5. Otimizar para redes sociais
            optimized = self.optimize_for_social(enhanced)
            
            # Salvar imagem processada
            cv2.imwrite(output_path, optimized, [cv2.IMWRITE_JPEG_QUALITY, self.options["jpeg_quality"]])
            
            logger.info(f"Imagem processada com sucesso: {rel_path}")
            return True
            
        except Exception as e:
            logger.error(f"Erro ao processar imagem {image_path}: {e}")
            return False
    
    def _get_image_files(self):
        """
        Obtém lista de arquivos de imagem na pasta de entrada.
        
        Returns:
            list: Lista de caminhos para arquivos de imagem
        """
        image_extensions = ['.jpg', '.jpeg', '.png', '.webp', '.bmp']
        image_files = []
        
        for root, _, files in os.walk(self.input_folder):
            for file in files:
                if any(file.lower().endswith(ext) for ext in image_extensions):
                    image_files.append(os.path.join(root, file))
        
        return image_files
    
    def _load_checkpoint(self):
        """
        Carrega o checkpoint de processamento.
        
        Returns:
            set: Conjunto de arquivos já processados
        """
        if not self.options["checkpoint_enabled"] or not os.path.exists(self.checkpoint_file):
            return set()
            
        try:
            with open(self.checkpoint_file, 'r') as f:
                checkpoint_data = json.load(f)
                return set(checkpoint_data.get("processed_files", []))
        except Exception as e:
            logger.error(f"Erro ao carregar checkpoint: {e}")
            return set()
    
    def _save_checkpoint(self, processed_files):
        """
        Salva o checkpoint de processamento.
        
        Args:
            processed_files (set): Conjunto de arquivos processados
        """
        if not self.options["checkpoint_enabled"]:
            return
            
        try:
            checkpoint_data = {
                "processed_files": list(processed_files),
                "timestamp": time.time()
            }
            
            with open(self.checkpoint_file, 'w') as f:
                json.dump(checkpoint_data, f)
                
        except Exception as e:
            logger.error(f"Erro ao salvar checkpoint: {e}")
    
    def batch_process(self, num_threads=4):
        """
        Processa todas as imagens em lote usando multi-threading.
        
        Args:
            num_threads (int): Número de threads para processamento paralelo
            
        Returns:
            tuple: (total de imagens, imagens processadas com sucesso)
        """
        # Obter lista de arquivos de imagem
        image_files = self._get_image_files()
        total_images = len(image_files)
        
        if total_images == 0:
            logger.warning(f"Nenhuma imagem encontrada na pasta: {self.input_folder}")
            return 0, 0
        
        # Carregar checkpoint
        processed_files = self._load_checkpoint()
        
        # Filtrar arquivos já processados
        pending_files = [f for f in image_files if f not in processed_files]
        
        if len(pending_files) == 0:
            logger.info("Todas as imagens já foram processadas.")
            return total_images, total_images
        
        logger.info(f"Processando {len(pending_files)} de {total_images} imagens...")
        
        # Processar imagens em paralelo
        successful = 0
        with ThreadPoolExecutor(max_workers=num_threads) as executor:
            # Usar tqdm para mostrar barra de progresso
            results = list(tqdm(
                executor.map(self.process_single_image, pending_files),
                total=len(pending_files),
                desc="Processando imagens"
            ))
            
            # Contar sucessos
            successful = sum(1 for r in results if r)
            
            # Atualizar checkpoint
            for i, result in enumerate(results):
                if result:
                    processed_files.add(pending_files[i])
            
            # Salvar checkpoint
            self._save_checkpoint(processed_files)
        
        logger.info(f"Processamento concluído: {successful} de {len(pending_files)} imagens processadas com sucesso.")
        return total_images, successful


def parse_arguments():
    """
    Analisa os argumentos da linha de comando.
    
    Returns:
        argparse.Namespace: Argumentos analisados
    """
    parser = argparse.ArgumentParser(description="Processador de imagens Gemini")
    
    parser.add_argument("--input", "-i", required=True, help="Pasta com as imagens originais")
    parser.add_argument("--output", "-o", required=True, help="Pasta para salvar as imagens processadas")
    parser.add_argument("--threads", "-t", type=int, default=4, help="Número de threads para processamento paralelo")
    
    # Opções de remoção de marca d'água
    parser.add_argument("--watermark-method", choices=["TELEA", "NS"], default="TELEA", 
                        help="Método de inpainting para remoção de marca d'água")
    parser.add_argument("--watermark-radius", type=int, default=5, 
                        help="Raio para inpainting da marca d'água")
    parser.add_argument("--watermark-blend", type=float, default=0.7, 
                        help="Fator de mistura do inpainting com o entorno (0.0-1.0)")
    parser.add_argument("--watermark-sensitivity", type=float, default=0.6,
                        help="Sensibilidade da detecção da marca d'água (0.1-1.0)")
    
    # Opções de upscaling
    parser.add_argument("--upscale-factor", type=int, default=4, 
                        help="Fator de upscaling")
    
    # Opções de qualidade
    parser.add_argument("--sharpness", type=float, default=1.8, 
                        help="Fator de nitidez (1.0 = sem alteração)")
    parser.add_argument("--contrast", type=float, default=1.3, 
                        help="Fator de contraste (1.0 = sem alteração)")
    parser.add_argument("--brightness", type=float, default=1.1, 
                        help="Fator de brilho (1.0 = sem alteração)")
    parser.add_argument("--saturation", type=float, default=1.2, 
                        help="Fator de saturação (1.0 = sem alteração)")
    
    # Opções de saída
    parser.add_argument("--jpeg-quality", type=int, default=95, 
                        help="Qualidade JPEG (0-100)")
    
    # Opções adicionais
    parser.add_argument("--debug", action="store_true", help="Ativar modo debug")
    parser.add_argument("--custom-watermark", help="Texto para marca d'água personalizada")
    parser.add_argument("--no-checkpoint", action="store_true", help="Desativar sistema de checkpoint")
    
    return parser.parse_args()


def main():
    """Função principal do programa."""
    # Analisar argumentos
    args = parse_arguments()
    
    # Configurar opções
    options = {
        "watermark_removal_method": args.watermark_method,
        "watermark_radius": args.watermark_radius,
        "watermark_blend": args.watermark_blend,
        "upscale_factor": args.upscale_factor,
        "sharpness_factor": args.sharpness,
        "contrast_factor": args.contrast,
        "brightness_factor": args.brightness,
        "saturation_factor": args.saturation,
        "jpeg_quality": args.jpeg_quality,
        "debug_mode": args.debug,
        "add_custom_watermark": bool(args.custom_watermark),
        "custom_watermark_text": args.custom_watermark or "",
        "checkpoint_enabled": not args.no_checkpoint,
        "portrait_fit": "auto-crop",
        "watermark_sensitivity": args.watermark_sensitivity
    }
    
    # Inicializar processador
    processor = GeminiImageProcessor(
        input_folder=args.input,
        output_folder=args.output,
        options=options
    )
    
    # Processar imagens
    total, successful = processor.batch_process(num_threads=args.threads)
    
    # Exibir resumo
    print(f"\nResumo do processamento:")
    print(f"- Total de imagens: {total}")
    print(f"- Processadas com sucesso: {successful}")
    print(f"- Falhas: {total - successful}")
    print(f"\nImagens processadas salvas em: {os.path.abspath(args.output)}")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nProcessamento interrompido pelo usuário.")
        sys.exit(1)
    except Exception as e:
        print(f"\nErro: {e}")
        sys.exit(1)