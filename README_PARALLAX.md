# 🎬 Parallax Animator 3D

[![Python](https://img.shields.io/badge/Python-3.8%2B-blue.svg)](https://python.org)
[![OpenCV](https://img.shields.io/badge/OpenCV-4.8%2B-green.svg)](https://opencv.org)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Free](https://img.shields.io/badge/100%25-Free-brightgreen.svg)]()

**Transforme imagens estáticas do Gemini em vídeos parallax 3D profissionais para TikTok/Shorts!**

## ✨ Características

- 🧹 **Remoção automática** de marca d'água do Gemini
- 🗺️ **Depth mapping** com IA (Depth Anything V2)
- 🎬 **Animação parallax 2.5D** realista
- ✨ **Melhorias de qualidade** automáticas
- 🎭 **Efeitos cinematográficos** (vinheta, etc.)
- 📱 **Otimizado para TikTok/Shorts** (1080x1920, 30fps)
- 🆓 **100% gratuito** sem marca d'água
- ⚡ **Processamento em lote** com barra de progresso

## 🚀 Instalação Rápida

```bash
# 1. Clonar/baixar o projeto
git clone https://github.com/seu-usuario/gemini-image-processor.git
cd gemini-image-processor

# 2. Instalar dependências
pip install -r requirements-parallax.txt

# 3. Testar com demo
python parallax_demo.py

# 4. Usar com suas imagens
python parallax_animator.py
```

## 📋 Dependências

### Principais
- `opencv-python` - Processamento de imagens/vídeo
- `numpy` - Computação numérica
- `Pillow` - Manipulação de imagens
- `torch` - Framework de IA
- `transformers` - Modelos Hugging Face
- `tqdm` - Barras de progresso

### Opcionais (para melhor performance)
```bash
# GPU support (recomendado)
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu118

# Aceleração de modelos
pip install accelerate
```

## 🎯 Como Usar

### 1. Uso Básico

```python
from parallax_animator import ParallaxAnimator

# Criar animador
animator = ParallaxAnimator(
    input_folder="./gemini_images",
    output_folder="./videos_animados"
)

# Processar todas as imagens
animator.batch_process()
```

### 2. Processar Imagem Individual

```python
# Processar uma imagem específica
output_path = animator.process_single_image(
    "gemini_images/minha_imagem.png",
    motion_type="zoom_parallax"
)
```

### 3. Diferentes Tipos de Movimento

```python
# Tipos disponíveis
motion_types = [
    "zoom_parallax",  # Zoom com parallax (padrão)
    "pan_left",       # Panorâmica para esquerda
    "pan_right"       # Panorâmica para direita
]

# Processar com múltiplos movimentos
animator.batch_process(motion_types=motion_types)
```

## 🎬 Tipos de Animação

| Tipo | Descrição | Melhor Para |
|------|-----------|-------------|
| `zoom_parallax` | Zoom progressivo com efeito parallax | Paisagens, retratos |
| `pan_left` | Movimento panorâmico para esquerda | Cenas amplas, horizontes |
| `pan_right` | Movimento panorâmico para direita | Cenas amplas, horizontes |

## 📁 Estrutura de Pastas

```
projeto/
├── parallax_animator.py      # Programa principal
├── parallax_demo.py         # Script de demonstração
├── requirements-parallax.txt # Dependências
├── gemini_images/           # Suas imagens do Gemini (entrada)
├── videos_animados/         # Vídeos gerados (saída)
└── videos_demo/            # Vídeos de teste
```

## ⚙️ Configurações Avançadas

### Personalizar Parâmetros

```python
animator = ParallaxAnimator(
    input_folder="./minhas_imagens",
    output_folder="./meus_videos"
)

# Configurações internas (modificar na classe)
animator.fps = 24              # FPS do vídeo
animator.duration = 3.0        # Duração em segundos
animator.target_width = 1080   # Largura alvo
animator.target_height = 1920  # Altura alvo
```

### Qualidade de Vídeo

```python
# Salvar com diferentes qualidades
animator.save_video(frames, "output.mp4", quality="high")   # Melhor qualidade
animator.save_video(frames, "output.mp4", quality="medium") # Balanceado
animator.save_video(frames, "output.mp4", quality="low")    # Menor arquivo
```

## 🔧 Troubleshooting

### Problemas Comuns

#### 1. Erro de Dependências
```bash
# Erro: ModuleNotFoundError
pip install -r requirements-parallax.txt

# Se persistir, instalar individualmente
pip install opencv-python numpy pillow torch transformers tqdm
```

#### 2. Modelo Depth Anything V2 não Carrega
```bash
# Verificar conexão com internet
# O modelo é baixado automaticamente na primeira execução

# Alternativa: usar depth map sintético (fallback automático)
```

#### 3. Vídeo não é Criado
```bash
# Verificar codec de vídeo
# Instalar codecs adicionais no sistema

# Windows: instalar K-Lite Codec Pack
# Linux: sudo apt install ffmpeg
# macOS: brew install ffmpeg
```

#### 4. Performance Lenta
```bash
# Usar GPU (muito mais rápido)
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu118

# Reduzir resolução temporariamente
# Modificar target_width/target_height na classe
```

### Logs e Debug

```python
import logging
logging.basicConfig(level=logging.DEBUG)

# Executar com logs detalhados
animator.process_single_image("test.png")
```

## 📊 Especificações de Saída

| Parâmetro | Valor | Descrição |
|-----------|-------|-----------|
| **Resolução** | 1080x1920 | Formato vertical (9:16) |
| **FPS** | 30 | Frames por segundo |
| **Duração** | 5 segundos | Duração padrão |
| **Formato** | MP4 | Compatível com redes sociais |
| **Codec** | H.264/mp4v | Ampla compatibilidade |
| **Tamanho** | ~5-15MB | Otimizado para upload |

## 🎨 Exemplos de Uso

### Processamento Simples
```bash
# Colocar imagens em gemini_images/
# Executar
python parallax_animator.py
```

### Processamento Personalizado
```python
from parallax_animator import ParallaxAnimator

animator = ParallaxAnimator()

# Processar com zoom parallax
animator.process_single_image("landscape.png", "zoom_parallax")

# Processar com movimento panorâmico
animator.process_single_image("portrait.png", "pan_left")
```

### Lote com Múltiplos Efeitos
```python
# Criar 3 versões de cada imagem
motion_types = ["zoom_parallax", "pan_left", "pan_right"]
animator.batch_process(motion_types=motion_types)
```

## 🧪 Testando

```bash
# Executar demo com imagem de exemplo
python parallax_demo.py

# Verificar dependências
python -c "from parallax_animator import ParallaxAnimator; print('✅ Tudo OK!')"
```

## 🔬 Como Funciona

1. **Detecção de Marca d'Água**: Identifica e remove "AI" do canto inferior direito
2. **Melhoria de Qualidade**: Aplica sharpening, contraste e denoising
3. **Depth Mapping**: Usa IA para gerar mapa de profundidade
4. **Animação Parallax**: Cria movimento baseado na profundidade
5. **Efeitos Cinematográficos**: Adiciona vinheta e outros efeitos
6. **Exportação Otimizada**: Salva em formato ideal para redes sociais

## 🤝 Contribuindo

1. Fork o projeto
2. Crie uma branch (`git checkout -b feature/nova-funcionalidade`)
3. Commit suas mudanças (`git commit -am 'Adiciona nova funcionalidade'`)
4. Push para a branch (`git push origin feature/nova-funcionalidade`)
5. Abra um Pull Request

## 📝 Licença

Este projeto está licenciado sob a Licença MIT - veja o arquivo [LICENSE](LICENSE) para detalhes.

## ⭐ Agradecimentos

- [Depth Anything V2](https://huggingface.co/depth-anything/Depth-Anything-V2-Small-hf) - Modelo de depth estimation
- [OpenCV](https://opencv.org/) - Processamento de imagens
- [Hugging Face Transformers](https://huggingface.co/transformers/) - Framework de IA
- [PyTorch](https://pytorch.org/) - Deep learning

## 🐛 Suporte

- 📧 **Issues**: [GitHub Issues](https://github.com/seu-usuario/gemini-image-processor/issues)
- 💬 **Discussões**: [GitHub Discussions](https://github.com/seu-usuario/gemini-image-processor/discussions)
- 📚 **Wiki**: [Documentação Completa](https://github.com/seu-usuario/gemini-image-processor/wiki)

---

**🎬 Transforme suas imagens do Gemini em vídeos virais para TikTok/Shorts!**