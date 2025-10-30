#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Demo do Parallax Animator 3D
Script de demonstração para testar a animação parallax
"""

import os
import sys
from pathlib import Path
import logging

# Configurar logging para demo
logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')
logger = logging.getLogger(__name__)

def check_dependencies():
    """Verifica se todas as dependências estão instaladas"""
    required_packages = [
        'cv2', 'numpy', 'PIL', 'transformers', 'torch', 'tqdm'
    ]
    
    missing_packages = []
    
    for package in required_packages:
        try:
            if package == 'cv2':
                import cv2
            elif package == 'PIL':
                from PIL import Image
            else:
                __import__(package)
        except ImportError:
            missing_packages.append(package)
    
    if missing_packages:
        print("❌ Dependências faltando:")
        for pkg in missing_packages:
            print(f"   - {pkg}")
        print("\n💡 Instale com:")
        print("   pip install -r requirements-parallax.txt")
        return False
    
    print("✅ Todas as dependências estão instaladas!")
    return True

def create_sample_image():
    """Cria uma imagem de exemplo se não houver imagens na pasta"""
    try:
        import cv2
        import numpy as np
        
        # Criar imagem de exemplo com gradiente
        height, width = 1920, 1080
        image = np.zeros((height, width, 3), dtype=np.uint8)
        
        # Criar gradiente colorido
        for y in range(height):
            for x in range(width):
                r = int(255 * (x / width))
                g = int(255 * (y / height))
                b = int(255 * ((x + y) / (width + height)))
                image[y, x] = [b, g, r]  # BGR para OpenCV
        
        # Adicionar alguns círculos para simular objetos em diferentes profundidades
        cv2.circle(image, (270, 480), 100, (255, 255, 255), -1)
        cv2.circle(image, (810, 480), 80, (200, 200, 200), -1)
        cv2.circle(image, (540, 960), 120, (150, 150, 150), -1)
        
        # Adicionar texto simulando marca d'água do Gemini
        cv2.putText(image, "AI", (width - 100, height - 50), 
                   cv2.FONT_HERSHEY_SIMPLEX, 2, (100, 100, 100), 3)
        
        # Salvar imagem de exemplo
        sample_path = Path("gemini_images/sample_image.png")
        sample_path.parent.mkdir(exist_ok=True)
        cv2.imwrite(str(sample_path), image)
        
        print(f"📸 Imagem de exemplo criada: {sample_path}")
        return str(sample_path)
        
    except Exception as e:
        logger.error(f"Erro ao criar imagem de exemplo: {e}")
        return None

def run_demo():
    """Executa a demonstração do Parallax Animator"""
    print("🎬 Demo do Parallax Animator 3D")
    print("=" * 50)
    
    # Verificar dependências
    if not check_dependencies():
        return
    
    try:
        # Importar o animador
        from parallax_animator import ParallaxAnimator
        
        # Verificar se há imagens na pasta
        input_folder = Path("gemini_images")
        image_files = list(input_folder.glob("*.png")) + list(input_folder.glob("*.jpg"))
        
        if not image_files:
            print("📁 Nenhuma imagem encontrada, criando exemplo...")
            sample_image = create_sample_image()
            if not sample_image:
                print("❌ Não foi possível criar imagem de exemplo")
                return
            image_files = [Path(sample_image)]
        
        # Criar animador
        animator = ParallaxAnimator(
            input_folder="./gemini_images",
            output_folder="./videos_demo"
        )
        
        print(f"\n🖼️ Processando {len(image_files)} imagem(ns)...")
        
        # Processar primeira imagem com diferentes tipos de movimento
        test_image = image_files[0]
        motion_types = ["zoom_parallax", "pan_left", "pan_right"]
        
        for motion_type in motion_types:
            print(f"\n🎬 Testando movimento: {motion_type}")
            try:
                output_path = animator.process_single_image(test_image, motion_type)
                print(f"✅ Vídeo criado: {Path(output_path).name}")
            except Exception as e:
                print(f"❌ Erro com {motion_type}: {e}")
        
        print(f"\n🎉 Demo concluída!")
        print(f"📁 Vídeos salvos em: ./videos_demo/")
        print("\n💡 Para processar suas próprias imagens:")
        print("   1. Coloque imagens do Gemini na pasta 'gemini_images'")
        print("   2. Execute: python parallax_animator.py")
        
    except ImportError:
        print("❌ Erro: parallax_animator.py não encontrado")
        print("💡 Certifique-se de que o arquivo está no mesmo diretório")
    except Exception as e:
        logger.error(f"Erro na demo: {e}")

if __name__ == "__main__":
    run_demo()