#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Servidor de Desenvolvimento - Parallax Animator 3D
Inicia automaticamente o preview do projeto em ambiente local
"""

import os
import sys
import time
import webbrowser
import threading
import subprocess
from pathlib import Path
from flask import Flask

def print_banner():
    """Exibe banner do projeto"""
    banner = """
╔══════════════════════════════════════════════════════════════════════════════╗
║                        🎬 PARALLAX ANIMATOR 3D 🎬                           ║
║                     Transforme Imagens em Vídeos Parallax                   ║
╠══════════════════════════════════════════════════════════════════════════════╣
║  🚀 Servidor de Desenvolvimento Iniciado                                    ║
║  🌐 Interface Web Moderna com Preview em Tempo Real                         ║
║  🎯 Otimizado para TikTok/Shorts (1080x1920, 30fps)                        ║
║  🆓 100% Gratuito - Sem Limitações                                          ║
╚══════════════════════════════════════════════════════════════════════════════╝
    """
    print(banner)

def check_dependencies():
    """Verifica se todas as dependências estão instaladas"""
    print("🔍 Verificando dependências...")
    
    required_packages = [
        ('flask', 'Flask'),
        ('PIL', 'Pillow'),
        ('cv2', 'OpenCV'),
        ('numpy', 'NumPy'),
        ('torch', 'PyTorch'),
        ('transformers', 'Transformers'),
        ('tqdm', 'TQDM')
    ]
    
    missing = []
    
    for module, name in required_packages:
        try:
            __import__(module)
            print(f"  ✅ {name}")
        except ImportError:
            print(f"  ❌ {name} - FALTANDO")
            missing.append(name)
    
    if missing:
        print(f"\n⚠️  Dependências faltando: {', '.join(missing)}")
        print("📦 Instale com: pip install -r requirements-parallax.txt")
        return False
    
    print("🎉 Todas as dependências estão instaladas!")
    return True

def setup_directories():
    """Cria diretórios necessários"""
    print("📁 Configurando diretórios...")
    
    directories = [
        "./gemini_images",
        "./videos_animados", 
        "./temp_uploads",
        "./cache",
        "./webui/static/uploads",
        "./webui/static/videos"
    ]
    
    for directory in directories:
        Path(directory).mkdir(parents=True, exist_ok=True)
        print(f"  ✅ {directory}")
    
    # Criar arquivo de instruções se não existir
    instructions_file = Path("./gemini_images/COLOQUE_SUAS_IMAGENS_AQUI.txt")
    if not instructions_file.exists():
        instructions_file.write_text(
            "📸 COLOQUE SUAS IMAGENS DO GEMINI AQUI\n\n"
            "Formatos suportados: JPG, JPEG, PNG, WEBP\n"
            "Resolução recomendada: 1024x1024 ou superior\n"
            "Tamanho máximo: 10MB por imagem\n\n"
            "🎬 O Parallax Animator criará vídeos 3D incríveis!\n"
            "📱 Otimizado para TikTok/Shorts (1080x1920, 30fps)\n"
            "🆓 100% Gratuito - Sem marca d'água"
        )

def check_parallax_animator():
    """Verifica se o ParallaxAnimator está funcionando"""
    print("🧪 Testando ParallaxAnimator...")
    
    try:
        from parallax_animator import ParallaxAnimator
        
        # Teste básico de inicialização
        animator = ParallaxAnimator(
            input_folder="./gemini_images",
            output_folder="./videos_animados",
            use_cache=True
        )
        
        print("  ✅ ParallaxAnimator inicializado com sucesso")
        return True
        
    except Exception as e:
        print(f"  ❌ Erro no ParallaxAnimator: {e}")
        return False

def open_browser_delayed(url, delay=3):
    """Abre o navegador após um delay"""
    def open_browser():
        time.sleep(delay)
        print(f"\n🌐 Abrindo navegador: {url}")
        try:
            webbrowser.open(url)
        except Exception as e:
            print(f"⚠️  Erro ao abrir navegador: {e}")
            print(f"📱 Acesse manualmente: {url}")
    
    thread = threading.Thread(target=open_browser, daemon=True)
    thread.start()

def start_parallax_server():
    """Inicia o servidor do Parallax Animator"""
    print("🚀 Iniciando servidor Parallax Animator...")
    
    try:
        # Importar e configurar a aplicação
        from webui.parallax_ui import app
        
        # Configurações do servidor
        host = '127.0.0.1'
        port = 5001
        debug = True
        
        # URL do servidor
        server_url = f"http://{host}:{port}"
        
        print(f"🌐 Servidor rodando em: {server_url}")
        print("🎯 Interface: Parallax Animator 3D")
        print("📱 Funcionalidades:")
        print("   • Upload drag-and-drop")
        print("   • Preview em tempo real")
        print("   • 3 tipos de animação (zoom, pan left/right)")
        print("   • Qualidade ajustável (low/medium/high)")
        print("   • Download direto dos vídeos")
        
        # Abrir navegador automaticamente
        open_browser_delayed(server_url, delay=2)
        
        # Iniciar servidor
        app.run(
            host=host,
            port=port,
            debug=debug,
            use_reloader=False,  # Evitar reinicialização dupla
            threaded=True
        )
        
    except Exception as e:
        print(f"❌ Erro ao iniciar servidor Parallax: {e}")
        return False

def start_main_server():
    """Inicia o servidor principal (se existir)"""
    print("🚀 Iniciando servidor principal...")
    
    try:
        # Verificar se existe webui/app.py
        main_app_path = Path("webui/app.py")
        if main_app_path.exists():
            from webui.app import app as main_app
            
            # Configurações do servidor principal
            host = '127.0.0.1'
            port = 5000
            
            server_url = f"http://{host}:{port}"
            
            print(f"🌐 Servidor principal: {server_url}")
            print("🎯 Interface: Principal (Upscale/Crop)")
            
            # Iniciar em thread separada
            def run_main_server():
                main_app.run(
                    host=host,
                    port=port,
                    debug=False,
                    use_reloader=False,
                    threaded=True
                )
            
            thread = threading.Thread(target=run_main_server, daemon=True)
            thread.start()
            
            return True
            
    except Exception as e:
        print(f"⚠️  Servidor principal não disponível: {e}")
        return False

def show_usage_info():
    """Mostra informações de uso"""
    print("\n" + "="*80)
    print("📖 COMO USAR O PARALLAX ANIMATOR 3D")
    print("="*80)
    print("1. 📸 Coloque suas imagens do Gemini na pasta 'gemini_images/'")
    print("2. 🌐 Acesse a interface web no navegador")
    print("3. 🖱️  Faça upload da imagem (drag-and-drop)")
    print("4. ⚙️  Escolha o tipo de animação:")
    print("   • zoom_parallax: Efeito zoom com profundidade")
    print("   • pan_left: Movimento panorâmico para esquerda")
    print("   • pan_right: Movimento panorâmico para direita")
    print("5. 🎚️  Selecione a qualidade:")
    print("   • Low: 24fps, 3s (rápido)")
    print("   • Medium: 30fps, 5s (balanceado)")
    print("   • High: 60fps, 8s (melhor qualidade)")
    print("6. 🎬 Clique em 'Gerar Vídeo' e aguarde")
    print("7. 📱 Baixe o vídeo pronto para TikTok/Shorts!")
    print("\n💡 DICAS:")
    print("• Use imagens com boa resolução (1024x1024+)")
    print("• Imagens com objetos em primeiro plano ficam melhores")
    print("• O processamento pode levar alguns minutos")
    print("• Todos os vídeos são salvos em 'videos_animados/'")
    print("="*80)

def main():
    """Função principal"""
    print_banner()
    
    # Verificações iniciais
    if not check_dependencies():
        print("\n❌ Instale as dependências antes de continuar")
        input("Pressione Enter para sair...")
        return 1
    
    setup_directories()
    
    if not check_parallax_animator():
        print("\n❌ ParallaxAnimator não está funcionando corretamente")
        input("Pressione Enter para sair...")
        return 1
    
    show_usage_info()
    
    print("\n🚀 INICIANDO SERVIDORES...")
    print("="*80)
    
    # Tentar iniciar servidor principal em background
    start_main_server()
    
    # Aguardar um pouco
    time.sleep(1)
    
    # Iniciar servidor Parallax (principal)
    try:
        start_parallax_server()
    except KeyboardInterrupt:
        print("\n\n🛑 Servidor interrompido pelo usuário")
        print("👋 Obrigado por usar o Parallax Animator 3D!")
        return 0
    except Exception as e:
        print(f"\n❌ Erro fatal: {e}")
        return 1

if __name__ == "__main__":
    exit_code = main()
    
    # Pausa antes de fechar (útil se executado via duplo-clique)
    if os.name == 'nt':  # Windows
        input("\nPressione Enter para fechar...")
    
    sys.exit(exit_code)