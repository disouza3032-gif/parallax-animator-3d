#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Servidor Principal do Parallax Animator 3D
Executa a interface web moderna com todas as funcionalidades integradas
"""

import os
import sys
import time
import threading
import subprocess
import webbrowser
from pathlib import Path

# Adicionar diretório raiz ao path
ROOT_DIR = Path(__file__).parent
sys.path.insert(0, str(ROOT_DIR))

def check_dependencies():
    """Verifica se as dependências estão instaladas"""
    required_packages = [
        'flask', 'PIL', 'numpy', 'torch', 'transformers', 
        'cv2', 'tqdm', 'flask_limiter', 'prometheus_client'
    ]
    
    missing_packages = []
    
    for package in required_packages:
        try:
            if package == 'PIL':
                import PIL
            elif package == 'cv2':
                import cv2
            else:
                __import__(package)
        except ImportError:
            missing_packages.append(package)
    
    if missing_packages:
        print("❌ Dependências faltando:")
        for pkg in missing_packages:
            print(f"   - {pkg}")
        print("\n📦 Para instalar as dependências:")
        print("   pip install -r webui/requirements-parallax.txt")
        return False
    
    return True

def create_directories():
    """Cria diretórios necessários"""
    directories = [
        "temp_uploads",
        "temp_videos", 
        "gemini_images",
        "videos_demo",
        "webui/static",
        "webui/templates"
    ]
    
    for directory in directories:
        Path(directory).mkdir(exist_ok=True)
        
    # Criar arquivo de instruções se não existir
    instructions_file = Path("gemini_images/COLOQUE_SUAS_IMAGENS_AQUI.txt")
    if not instructions_file.exists():
        instructions_file.write_text(
            "📁 PASTA PARA SUAS IMAGENS\n\n"
            "Coloque aqui as imagens que você quer transformar em vídeos parallax 3D.\n\n"
            "Formatos suportados:\n"
            "• JPG/JPEG\n"
            "• PNG\n"
            "• WebP\n"
            "• BMP\n\n"
            "Dicas:\n"
            "• Use imagens com boa resolução\n"
            "• Imagens com objetos em diferentes profundidades funcionam melhor\n"
            "• Evite imagens muito escuras ou com pouco contraste\n\n"
            "🎬 Acesse a interface web em: http://127.0.0.1:8002\n"
        )

def check_parallax_animator():
    """Verifica se o ParallaxAnimator está disponível"""
    try:
        from parallax_animator import ParallaxAnimator
        print("✅ ParallaxAnimator carregado com sucesso")
        return True
    except ImportError as e:
        print(f"❌ Erro ao carregar ParallaxAnimator: {e}")
        return False

def start_server():
    """Inicia o servidor do Parallax Animator"""
    try:
        # Importar e executar a aplicação web
        from webui.parallax_ui import app, create_temp_dirs
        
        # Criar diretórios temporários
        create_temp_dirs()
        
        # Configurações do servidor
        port = int(os.environ.get('PARALLAX_PORT', '8002'))
        host = os.environ.get('PARALLAX_HOST', '127.0.0.1')
        debug = os.environ.get('PARALLAX_DEBUG', 'False').lower() == 'true'
        
        print(f"🎬 Iniciando Parallax Animator Web UI...")
        print(f"📍 URL: http://{host}:{port}")
        print(f"🔧 Debug: {debug}")
        print(f"📁 Diretório: {ROOT_DIR}")
        
        # Abrir navegador automaticamente após 2 segundos
        def open_browser():
            time.sleep(2)
            try:
                webbrowser.open(f'http://{host}:{port}')
                print(f"🌐 Navegador aberto automaticamente")
            except Exception as e:
                print(f"⚠️  Não foi possível abrir o navegador: {e}")
                print(f"   Acesse manualmente: http://{host}:{port}")
        
        browser_thread = threading.Thread(target=open_browser, daemon=True)
        browser_thread.start()
        
        # Iniciar servidor Flask
        app.run(
            host=host,
            port=port,
            debug=debug,
            use_reloader=False,  # Evitar problemas com threading
            threaded=True
        )
        
    except KeyboardInterrupt:
        print("\n🛑 Servidor interrompido pelo usuário")
    except Exception as e:
        print(f"❌ Erro ao iniciar servidor: {e}")
        return False
    
    return True

def show_banner():
    """Exibe banner de inicialização"""
    banner = """
╔══════════════════════════════════════════════════════════════╗
║                    🎬 PARALLAX ANIMATOR 3D 🎬                ║
║                                                              ║
║  Transforme imagens estáticas em vídeos parallax 3D         ║
║  impressionantes para TikTok, Instagram e YouTube Shorts    ║
║                                                              ║
║  ✨ Características:                                         ║
║  • 🧠 IA para estimativa de profundidade (Depth Anything V2) ║
║  • 🎬 Múltiplos tipos de animação parallax                   ║
║  • 📱 Otimizado para redes sociais (9:16)                   ║
║  • 🚀 Interface web moderna com drag-and-drop               ║
║  • ⚡ Processamento otimizado e cache inteligente           ║
║                                                              ║
╚══════════════════════════════════════════════════════════════╝
"""
    print(banner)

def show_usage_info():
    """Exibe informações de uso"""
    print("\n📋 COMO USAR:")
    print("1. 📁 Acesse a interface web que será aberta automaticamente")
    print("2. 🖼️  Arraste uma imagem ou clique para selecionar")
    print("3. ⚙️  Escolha o tipo de movimento e qualidade")
    print("4. 👁️  Visualize o preview da animação")
    print("5. 🎬 Gere o vídeo completo")
    print("6. ⬇️  Baixe seu vídeo parallax 3D")
    
    print("\n🎯 DICAS:")
    print("• Use imagens com boa definição e contraste")
    print("• Imagens com objetos em diferentes profundidades funcionam melhor")
    print("• Qualidade 'Média' é mais rápida para testes")
    print("• Vídeos são otimizados para formato vertical (9:16)")
    
    print("\n🔧 CONTROLES:")
    print("• Ctrl+O: Abrir arquivo")
    print("• Ctrl+Enter: Gerar vídeo")
    print("• Espaço: Play/Pause no preview")
    print("• Esc: Fechar modais")

def main():
    """Função principal"""
    show_banner()
    
    print("🔍 Verificando sistema...")
    
    # Verificar dependências
    if not check_dependencies():
        print("\n❌ Instale as dependências antes de continuar.")
        return 1
    
    # Verificar ParallaxAnimator
    if not check_parallax_animator():
        print("\n❌ ParallaxAnimator não está disponível.")
        return 1
    
    # Criar diretórios
    print("📁 Criando diretórios...")
    create_directories()
    
    # Mostrar informações de uso
    show_usage_info()
    
    print("\n🚀 Tudo pronto! Iniciando servidor...")
    print("   (Pressione Ctrl+C para parar)")
    
    # Iniciar servidor
    success = start_server()
    
    if success:
        print("\n✅ Servidor finalizado com sucesso")
        return 0
    else:
        print("\n❌ Erro ao executar servidor")
        return 1

if __name__ == "__main__":
    exit_code = main()
    
    # Pausa antes de fechar (útil se executado via duplo-clique)
    if os.name == 'nt':  # Windows
        input("\nPressione Enter para fechar...")
    
    sys.exit(exit_code)