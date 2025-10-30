#!/usr/bin/env python3
"""
Setup script para Gemini Image Processor - Versão GitHub
Automatiza a instalação e configuração inicial do projeto
"""

import os
import sys
import subprocess
import platform
from pathlib import Path

def run_command(command, description=""):
    """Executa um comando e trata erros"""
    print(f"🔄 {description}")
    try:
        result = subprocess.run(command, shell=True, check=True, capture_output=True, text=True)
        print(f"✅ {description} - Concluído")
        return result.stdout
    except subprocess.CalledProcessError as e:
        print(f"❌ Erro em {description}: {e}")
        print(f"Saída do erro: {e.stderr}")
        return None

def check_python_version():
    """Verifica se a versão do Python é compatível"""
    version = sys.version_info
    if version.major < 3 or (version.major == 3 and version.minor < 8):
        print("❌ Python 3.8+ é necessário")
        print(f"Versão atual: {version.major}.{version.minor}.{version.micro}")
        sys.exit(1)
    print(f"✅ Python {version.major}.{version.minor}.{version.micro} - Compatível")

def create_directories():
    """Cria diretórios necessários"""
    directories = [
        "processed_images",
        "processed_images_ui", 
        "weights",
        "gemini_images"
    ]
    
    for directory in directories:
        Path(directory).mkdir(exist_ok=True)
        print(f"📁 Diretório '{directory}' criado/verificado")

def install_dependencies():
    """Instala dependências básicas"""
    print("📦 Instalando dependências básicas...")
    
    # Instalar dependências principais
    result = run_command(
        f"{sys.executable} -m pip install -r requirements.txt",
        "Instalando dependências principais"
    )
    
    if result is None:
        print("❌ Falha na instalação das dependências principais")
        return False
    
    # Perguntar sobre dependências de upscaling
    print("\n🤔 Deseja instalar as dependências para upscaling avançado?")
    print("   Isso inclui Real-ESRGAN, BasicSR e PyTorch (~2GB)")
    choice = input("   Digite 'y' para sim ou 'n' para não [n]: ").lower().strip()
    
    if choice in ['y', 'yes', 's', 'sim']:
        result = run_command(
            f"{sys.executable} -m pip install -r requirements-upscale.txt",
            "Instalando dependências de upscaling"
        )
        if result:
            print("✅ Dependências de upscaling instaladas")
            download_weights()
        else:
            print("⚠️  Falha na instalação das dependências de upscaling")
    else:
        print("ℹ️  Dependências de upscaling não instaladas")
        print("   Você pode instalá-las depois com: pip install -r requirements-upscale.txt")
    
    return True

def download_weights():
    """Baixa os pesos do modelo Real-ESRGAN se necessário"""
    weights_path = Path("weights/RealESRGAN_x4plus.pth")
    
    if weights_path.exists():
        print("✅ Pesos do Real-ESRGAN já existem")
        return
    
    print("📥 Baixando pesos do Real-ESRGAN...")
    print("   Isso pode levar alguns minutos (~67MB)")
    
    # URL do modelo Real-ESRGAN
    url = "https://github.com/xinntao/Real-ESRGAN/releases/download/v0.1.0/RealESRGAN_x4plus.pth"
    
    try:
        import urllib.request
        urllib.request.urlretrieve(url, weights_path)
        print("✅ Pesos do Real-ESRGAN baixados com sucesso")
    except Exception as e:
        print(f"⚠️  Falha no download automático: {e}")
        print(f"   Baixe manualmente de: {url}")
        print(f"   E coloque em: {weights_path}")

def create_env_example():
    """Cria arquivo de exemplo de variáveis de ambiente"""
    env_content = """# Configurações do Gemini Image Processor
# Copie este arquivo para .env e ajuste conforme necessário

# Configurações do servidor
PORT=8002
HOST=127.0.0.1

# Configurações de upload
MAX_CONTENT_MB=10

# Configurações de rate limiting (produção)
# FLASK_LIMITER_STORAGE_URI=redis://localhost:6379/0

# Configurações de logging
LOG_LEVEL=INFO

# Configurações de segurança (produção)
# SECRET_KEY=sua-chave-secreta-aqui
# FLASK_ENV=production
"""
    
    with open(".env.example", "w", encoding="utf-8") as f:
        f.write(env_content)
    print("📄 Arquivo .env.example criado")

def run_tests():
    """Executa testes para verificar a instalação"""
    print("🧪 Executando testes...")
    result = run_command(
        f"{sys.executable} -m pytest tests/ -v",
        "Executando testes"
    )
    
    if result:
        print("✅ Todos os testes passaram")
        return True
    else:
        print("⚠️  Alguns testes falharam - verifique a instalação")
        return False

def main():
    """Função principal do setup"""
    print("🚀 Gemini Image Processor - Setup Automatizado")
    print("=" * 50)
    
    # Verificar versão do Python
    check_python_version()
    
    # Criar diretórios
    create_directories()
    
    # Instalar dependências
    if not install_dependencies():
        print("❌ Setup falhou na instalação de dependências")
        sys.exit(1)
    
    # Criar arquivo de exemplo de ambiente
    create_env_example()
    
    # Executar testes
    tests_passed = run_tests()
    
    print("\n" + "=" * 50)
    print("🎉 Setup concluído!")
    print("\n📋 Próximos passos:")
    print("   1. Configure variáveis de ambiente (copie .env.example para .env)")
    print("   2. Execute o servidor: python -m webui.app")
    print("   3. Acesse: http://127.0.0.1:8002")
    
    if not tests_passed:
        print("\n⚠️  Atenção: Alguns testes falharam")
        print("   Verifique os logs acima e a documentação")
    
    print("\n📚 Documentação completa no README.md")
    print("🐛 Problemas? Abra uma issue no GitHub")

if __name__ == "__main__":
    main()