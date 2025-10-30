#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
Script de instalação e configuração do Gemini Image Processor
"""

import os
import sys
import subprocess
import urllib.request
from pathlib import Path

# URLs dos modelos
MODEL_URLS = {
    "RealESRGAN_x4plus.pth": "https://github.com/xinntao/Real-ESRGAN/releases/download/v0.1.0/RealESRGAN_x4plus.pth"
}

def print_header(text):
    """Imprime um cabeçalho formatado"""
    print("\n" + "=" * 60)
    print(f" {text}")
    print("=" * 60)

def install_requirements():
    """Instala as dependências do requirements.txt"""
    print_header("Instalando dependências")
    
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])
        print("✓ Dependências instaladas com sucesso!")
        return True
    except subprocess.CalledProcessError as e:
        print(f"✗ Erro ao instalar dependências: {e}")
        return False

def download_models():
    """Baixa os modelos necessários"""
    print_header("Baixando modelos")
    
    # Criar pasta weights se não existir
    weights_dir = Path("weights")
    weights_dir.mkdir(exist_ok=True)
    
    for model_name, url in MODEL_URLS.items():
        model_path = weights_dir / model_name
        
        # Verificar se o modelo já existe
        if model_path.exists():
            print(f"✓ Modelo {model_name} já existe.")
            continue
        
        print(f"Baixando {model_name}...")
        try:
            # Baixar o modelo
            urllib.request.urlretrieve(url, model_path)
            print(f"✓ Modelo {model_name} baixado com sucesso!")
        except Exception as e:
            print(f"✗ Erro ao baixar {model_name}: {e}")
            print(f"  Por favor, baixe manualmente de {url} e coloque em {weights_dir}/")
            return False
    
    return True

def create_example_image():
    """Cria uma imagem de exemplo para teste"""
    print_header("Criando imagem de exemplo")
    
    # Criar pasta de imagens de exemplo se não existir
    example_dir = Path("gemini_images")
    example_dir.mkdir(exist_ok=True)
    
    # Verificar se já existe alguma imagem na pasta
    image_files = list(example_dir.glob("*.jpg")) + list(example_dir.glob("*.png"))
    if image_files:
        print(f"✓ Já existem {len(image_files)} imagens na pasta de exemplos.")
        return True
    
    # Criar um arquivo de texto com instruções
    with open(example_dir / "COLOQUE_SUAS_IMAGENS_AQUI.txt", "w", encoding="utf-8") as f:
        f.write("Coloque suas imagens geradas pelo Gemini AI nesta pasta para processamento.\n")
        f.write("Formatos suportados: JPG, PNG, WEBP, BMP\n")
    
    print("✓ Pasta de exemplo criada. Por favor, adicione suas imagens do Gemini na pasta 'gemini_images'.")
    return True

def main():
    """Função principal"""
    print_header("Configuração do Gemini Image Processor")
    
    # Verificar se estamos no diretório correto (onde está o gemini_processor.py)
    if not os.path.exists("gemini_processor.py"):
        print("✗ Erro: Este script deve ser executado no mesmo diretório que o gemini_processor.py")
        return False
    
    # Instalar dependências
    if not install_requirements():
        print("\n⚠️  Aviso: Falha ao instalar dependências. Continuando com a configuração...")
    
    # Baixar modelos
    if not download_models():
        print("\n⚠️  Aviso: Falha ao baixar modelos. Você precisará baixá-los manualmente.")
    
    # Criar imagem de exemplo
    create_example_image()
    
    print_header("Configuração concluída")
    print("""
Para usar o Gemini Image Processor:

1. Coloque suas imagens na pasta 'gemini_images'
2. Execute o processador:
   python gemini_processor.py --input gemini_images --output processed_images

Para mais opções, consulte o README.md ou execute:
   python gemini_processor.py --help
""")
    
    return True

if __name__ == "__main__":
    try:
        success = main()
        if not success:
            sys.exit(1)
    except KeyboardInterrupt:
        print("\nConfiguração interrompida pelo usuário.")
        sys.exit(1)
    except Exception as e:
        print(f"\n✗ Erro inesperado: {e}")
        sys.exit(1)