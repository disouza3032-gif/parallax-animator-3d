# 🎨 Gemini Image Processor

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![Flask](https://img.shields.io/badge/Flask-2.3+-green.svg)](https://flask.palletsprojects.com/)

Processador avançado de imagens geradas pelo Gemini AI com funcionalidades de remoção de marca d'água, upscaling e otimização para redes sociais.

## ✨ Funcionalidades

- 🎯 **Remoção de marca d'água**: Remove automaticamente a marca d'água "AI" das imagens do Gemini
- 🔍 **Upscaling inteligente**: Melhora a resolução usando Real-ESRGAN (4x)
- ✂️ **Auto-crop inteligente**: Converte automaticamente para formato 9:16 (TikTok/Shorts)
- 🌐 **Interface Web**: Interface amigável para processamento individual
- ⚡ **Processamento em lote**: Processa múltiplas imagens via linha de comando
- 🎛️ **Controle de marca d'água**: Ajuste fino de sensibilidade e blend
- 📊 **Métricas e monitoramento**: Endpoints para observabilidade

## 🚀 Instalação Rápida

### 1. Clone o repositório
```bash
git clone https://github.com/seu-usuario/gemini-image-processor.git
cd gemini-image-processor
```

### 2. Instale as dependências básicas
```bash
pip install -r requirements.txt
```

### 3. (Opcional) Instale dependências para upscaling avançado
```bash
pip install -r requirements-upscale.txt
```

### 4. Execute o setup inicial
```bash
python setup.py
```

### 5. Inicie a interface web
```bash
python webui/app.py
```

Acesse: http://localhost:8001

## 📋 Modos de Operação

### Auto-crop (Padrão)
- Modo `auto-crop` (ativo): corta de forma inteligente para atingir 9:16 sem distorcer, preenchendo todo o quadro e mantendo o assunto centralizado

### Remoção de Marca d'água
- Detecta automaticamente a marca d'água "AI" do Gemini
- Remove usando técnicas de inpainting avançadas
- Controles ajustáveis de sensibilidade e suavização

## Uso

## Web UI: Auto Crop vs Remoção de Marca d'Água

Foi adicionada uma interface Web que permite escolher entre dois modos de processamento e visualizar o resultado em tempo real:

- Auto Crop automático: remove bordas indesejadas e ajusta o enquadramento para 9:16, preenchendo o quadro sem letterbox/pillarbox.
- Remoção simples de marca d'água: elimina a marca d'água com inpainting e blend suave, sem outras etapas de melhoria.

Como iniciar a Web UI (sem upscaling por padrão):

```bash
python webui/app.py
```

Abra a URL `http://127.0.0.1:8001/` no navegador.

Observação: a Web UI não inicializa o Real-ESRGAN por padrão para reduzir tempo de carregamento e dependências. Para usar upscaling 4x no modo CLI, mantenha os pesos em `weights/RealESRGAN_x4plus.pth` e instale as dependências opcionais com `pip install -r requirements-upscale.txt`. Em seguida, execute pela linha de comando conforme abaixo.

### Funcionalidades
- Seleção via botões de opção (radio) entre os dois modos.
- Pré-visualização em tempo real após selecionar o arquivo e/ou alterar o modo.
- Suporte a JPEG, PNG e WebP na entrada e na saída, com preservação de metadados quando possível.
- Ajuste manual opcional do Auto Crop por meio de offsets X/Y (deslocamento leve do centro do recorte).
- Feedback visual (loader) durante o processamento de preview/aplicação.
- Layout responsivo para diferentes tamanhos de tela.
- Tratamento de erros para arquivos inválidos/corrompidos com mensagens claras.

### Segurança e Privacidade
- Upload limitado a até 10MB por arquivo e formatos permitidos: `JPEG`, `PNG`, `WebP`.
- Nomes de arquivo são sanitizados no salvamento para evitar `path traversal`.
- Por padrão, metadados (`EXIF`/`PNG info`) são preservados; você pode desativar na UI (checkbox "Preservar EXIF") para privacidade.
- O servidor roda em `127.0.0.1` por padrão. Para uso em rede local, ajuste o host com variável `PORT` e rode por trás de um servidor WSGI/Reverse Proxy com TLS.

### Observabilidade e Limites
- Rate limiting por IP:
  - Padrões globais: `200/hour`, `50/minute`.
  - Específicos: `/preview` (`30/minute`), `/apply` (`10/minute`), `/download` (`60/minute`).
  - Em desenvolvimento, usa armazenamento em memória. Em produção, configure storage (Redis/Memcached):
    - Ex.: `FLASK_LIMITER_STORAGE_URI=redis://localhost:6379/0`.

- Métricas Prometheus:
  - Endpoint: `GET /metrics` (formato texto Prometheus).
  - Expostas:
    - `webui_requests_total{endpoint,method,status}`: contagem por rota/método/status.
    - `webui_request_duration_seconds{endpoint,method}`: latência por rota.
  - Integração recomendada com Prometheus/Grafana para dashboards.

- Tratamento de 429 na UI:
  - A UI exibe: “Muitas requisições: aguarde e tente novamente.” ao atingir limites.
  - Ajuste limites conforme carga esperada.

### Segurança e Saúde
- Cabeçalhos de segurança aplicados em todas as respostas:
  - `Content-Security-Policy`: "default-src 'self'; img-src 'self' data: blob:; style-src 'self' 'unsafe-inline'; script-src 'self'; connect-src 'self'; object-src 'none'; base-uri 'self'; form-action 'self'; frame-ancestors 'none'".
  - `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`.
  - Ajuste a `CSP` conforme seu deploy (ex.: permitir `connect-src` para `Prometheus/Grafana` externos, se necessário).

- Healthcheck:
  - Endpoint: `GET /healthz` retorna `{"status":"ok"}`.
  - Útil para verificações de liveness/readiness em orquestradores e monitoramento.

- Limite de upload e erro 413:
  - Configuração: `MAX_CONTENT_MB` (padrão `10`). Ex.: `MAX_CONTENT_MB=5`.
  - Ao exceder o limite, o backend retorna JSON com `code=413` e a UI exibe “Arquivo muito grande para o limite atual.”.
  - Observação: além do limite do app, recomenda-se aplicar limites no servidor WSGI/Reverse Proxy para consistência.

- Erro 429:
  - O backend envia `429` com mensagem orientativa e a UI informa para aguardar e tentar novamente.

### Download
- Após aplicar o processamento pela Web UI, um link de download é exibido. O arquivo é servido apenas do diretório `processed_images_ui` via endpoint dedicado de download.

### Algoritmos utilizados
- Auto Crop (9:16):
  - Cálculo do corte central com base na razão alvo (1080x1920), removendo excessos de largura ou altura.
  - Redimensionamento com `LANCZOS` para manter a nitidez e preservar qualidade.
  - Ajuste opcional de offsets X/Y (até ±25%) para deslocar o centro do crop quando necessário.
- Remoção simples de marca d'água:
  - Detecção de ROI de marca d’água (método existente do `GeminiImageProcessor`).
  - Inpainting do ROI e blend suave (peso padrão 0.7) para minimizar artefatos.
  - Se nenhuma marca d’água for detectada, a imagem original é mantida.
- Preservação de metadados:
  - JPEG/WebP: reaproveitamento de `exif` via Pillow quando disponível.
  - PNG: tentativa de copiar chaves informativas para `pnginfo`.

## 🤝 Contribuindo

1. Fork o projeto
2. Crie uma branch para sua feature (`git checkout -b feature/AmazingFeature`)
3. Commit suas mudanças (`git commit -m 'Add some AmazingFeature'`)
4. Push para a branch (`git push origin feature/AmazingFeature`)
5. Abra um Pull Request

## 📝 Licença

Este projeto está licenciado sob a Licença MIT - veja o arquivo [LICENSE](LICENSE) para detalhes.

## 🐛 Problemas e Suporte

Se você encontrar algum problema ou tiver sugestões:

1. Verifique se o problema já foi reportado nas [Issues](https://github.com/seu-usuario/gemini-image-processor/issues)
2. Se não, crie uma nova issue com:
   - Descrição detalhada do problema
   - Passos para reproduzir
   - Versão do Python e sistema operacional
   - Logs relevantes

## 🧹 Manutenção e Limpeza

### Limpeza de arquivos temporários
```bash
# Remover cache Python
find . -type d -name "__pycache__" -exec rm -rf {} +
find . -name "*.pyc" -delete

# Remover logs
rm -f gemini_processor.log

# Remover arquivos temporários
rm -rf processed_images/.temp
rm -rf processed_images_ui/.temp
```

### Limpeza de imagens processadas
```bash
# Limpar todas as imagens processadas
rm -rf processed_images/*
rm -rf processed_images_ui/*
```

## ⭐ Agradecimentos

- [Real-ESRGAN](https://github.com/xinntao/Real-ESRGAN) - Upscaling de imagens
- [OpenCV](https://opencv.org/) - Processamento de imagens
- [Flask](https://flask.palletsprojects.com/) - Framework web
- [Pillow](https://pillow.readthedocs.io/) - Manipulação de imagens

### Modo Produção (opcional)
- Use WSGI (ex.: `waitress` no Windows) com 2–4 workers.
- Configure rate limiting e TLS no reverse proxy.
- Armazenamento externo (S3/Azure Blob) é recomendável para multiusuário; sirva downloads com links assinados.

### CLI (Auto Crop e Upscaling opcional)
Você pode usar o processamento em lote via CLI, incluindo upscaling quando desejado. Para habilitar upscaling:
- Instale dependências opcionais: `pip install -r requirements-upscale.txt`
- Baixe o peso: `weights/RealESRGAN_x4plus.pth`
- Use `--upscale-factor 4` na CLI

```bash
python gemini_processor.py -i ./gemini_images -o ./processed_images --watermark-blend 0.7
```

### Linha de comando básica

```bash
python gemini_processor.py --input ./pasta_imagens_originais --output ./pasta_imagens_processadas
```

### Opções avançadas

```bash
python gemini_processor.py --input ./pasta_imagens_originais --output ./pasta_imagens_processadas --threads 8 --watermark-method TELEA --sharpness 2.0 --contrast 1.5 --debug
```

## ⚙️ Parâmetros da Linha de Comando

| Parâmetro | Descrição | Padrão |
|-----------|-----------|----------|
| `--input`, `-i` | Pasta com as imagens originais (obrigatório) | - |
| `--output`, `-o` | Pasta para salvar as imagens processadas (obrigatório) | - |
| `--threads`, `-t` | Número de threads para processamento paralelo | `4` |
| `--watermark-method` | Método de inpainting para remoção de marca d'água | `TELEA` |
| `--watermark-radius` | Raio para inpainting da marca d'água | `5` |
| `--watermark-blend` | Fator de mistura do inpainting com o entorno (0.0–1.0) | `0.7` |
| `--upscale-factor` | Fator de upscaling | `4` |
| `--sharpness` | Fator de nitidez | `1.8` |
| `--contrast` | Fator de contraste | `1.3` |
| `--brightness` | Fator de brilho | `1.1` |
| `--saturation` | Fator de saturação | `1.2` |
| `--jpeg-quality` | Qualidade JPEG (0-100) | `95` |
  
- `--debug`: Ativar modo debug
- `--custom-watermark`: Texto para marca d'água personalizada
- `--no-checkpoint`: Desativar sistema de checkpoint

## Exemplos

### Processamento básico
```bash
python gemini_processor.py -i ./gemini_images -o ./processed_images
```

### Processamento com 8 threads e alta nitidez
```bash
python gemini_processor.py -i ./gemini_images -o ./processed_images -t 8 --sharpness 2.5
```

### Adicionar marca d'água personalizada
```bash
python gemini_processor.py -i ./gemini_images -o ./processed_images --custom-watermark "Minha Marca"
```

## Notas

- O processamento pode ser intensivo em recursos, especialmente para imagens grandes
- O upscaling com Real-ESRGAN requer uma GPU para melhor desempenho
- Se o Real-ESRGAN não estiver disponível, o programa usará métodos alternativos de upscaling
### Remoção de marca d'água mais sutil
```bash
python gemini_processor.py -i ./gemini_images -o ./processed_images --watermark-blend 0.7
```

### Remoção de marca d'água avançada (pipeline híbrido)
- Detecção aprimorada multi-canal (HSV/YCrCb/Gray) com threshold adaptativo e contornos hierárquicos.
- Remoção híbrida:
  - Áreas pequenas (<50px): inpainting TELEA (raio=3).
  - Áreas médias (50–200px): preenchimento base + `cv2.seamlessClone` (MIXED_CLONE).
  - Áreas grandes (>200px): fallback estilo PatchMatch (NS com raio adaptativo).
- Pós-processamento: `edgePreservingFilter` (quando disponível) + `bilateralFilter` e blend de gradiente com correção gamma.
- Modo adaptativo: ajusta automaticamente sensibilidade, método e suavização conforme luminosidade e textura locais.

Parâmetros novos:
- `--watermark-sensitivity` (0.1–1.0, padrão: 0.6): controla sensibilidade da detecção (threshold, tolerância a padrões e área mínima).

Notas de desempenho e limpeza:
- Import do Real-ESRGAN agora é feito de forma preguiçosa e apenas quando upscaling é solicitado (via CLI). Isso reduz avisos e acelera a inicialização da Web UI.
- Dependências pesadas (`torch`, `realesrgan`, `basicsr`) foram separadas em `requirements-upscale.txt` e são opcionais.
- A Web UI envia `processing_ms` em `/preview` e `/apply` para monitorar tempo de execução. Ajuste sensibilidade/blend conforme qualidade/tempo desejados.
- `--watermark-blend` (0.5–1.0, padrão: 0.7): controla a intensidade do blend final.