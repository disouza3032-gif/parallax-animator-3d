/**
 * Parallax Animator 3D - Interface JavaScript
 * Gerencia upload, preview, controles e interações da UI
 */

class ParallaxApp {
    constructor() {
        this.sessionId = null;
        this.currentMotionType = 'zoom_parallax';
        this.currentQuality = 'high';
        this.animationFrames = [];
        this.animationPlaying = false;
        this.animationIndex = 0;
        this.animationInterval = null;
        this.canvas = null;
        this.ctx = null;
        
        this.init();
    }

    init() {
        this.setupElements();
        this.setupEventListeners();
        this.setupDragAndDrop();
        this.loadMotionTypes();
    }

    setupElements() {
        // Upload elements
        this.uploadArea = document.getElementById('uploadArea');
        this.fileInput = document.getElementById('fileInput');
        this.uploadProgress = document.getElementById('uploadProgress');
        this.progressFill = document.getElementById('progressFill');
        this.progressText = document.getElementById('progressText');

        // Sections
        this.uploadSection = document.getElementById('uploadSection');
        this.previewSection = document.getElementById('previewSection');
        this.controlsSection = document.getElementById('controlsSection');
        this.animationSection = document.getElementById('animationSection');
        this.processingSection = document.getElementById('processingSection');
        this.resultSection = document.getElementById('resultSection');
        this.errorSection = document.getElementById('errorSection');

        // Preview elements
        this.imagePreview = document.getElementById('imagePreview');
        this.imageDetails = document.getElementById('imageDetails');

        // Control elements
        this.motionTypeSelect = document.getElementById('motionType');
        this.qualitySelect = document.getElementById('qualityLevel');
        this.previewBtn = document.getElementById('previewBtn');
        this.generateBtn = document.getElementById('generateBtn');

        // Animation elements
        this.canvas = document.getElementById('animationCanvas');
        this.ctx = this.canvas?.getContext('2d');
        this.playPauseBtn = document.getElementById('playPauseBtn');
        this.animationInfo = document.getElementById('animationInfo');

        // Processing elements
        this.processingStatus = document.getElementById('processingStatus');
        this.processingSteps = document.querySelectorAll('.step');

        // Result elements
        this.resultInfo = document.getElementById('resultInfo');
        this.downloadBtn = document.getElementById('downloadBtn');
        this.newVideoBtn = document.getElementById('newVideoBtn');

        // Error elements
        this.errorMessage = document.getElementById('errorMessage');
        this.retryBtn = document.getElementById('retryBtn');

        // Utility elements
        this.loadingOverlay = document.getElementById('loadingOverlay');
        this.loadingText = document.getElementById('loadingText');
        this.toast = document.getElementById('toast');
    }

    setupEventListeners() {
        // Upload events
        this.uploadArea?.addEventListener('click', () => this.fileInput?.click());
        this.fileInput?.addEventListener('change', (e) => this.handleFileSelect(e));

        // Control events
        this.motionTypeSelect?.addEventListener('change', (e) => {
            this.currentMotionType = e.target.value;
            this.clearAnimationPreview();
        });

        this.qualitySelect?.addEventListener('change', (e) => {
            this.currentQuality = e.target.value;
        });

        this.previewBtn?.addEventListener('click', () => this.generatePreview());
        this.generateBtn?.addEventListener('click', () => this.generateVideo());

        // Animation events
        this.playPauseBtn?.addEventListener('click', () => this.toggleAnimation());

        // Result events
        this.downloadBtn?.addEventListener('click', () => this.downloadVideo());
        this.newVideoBtn?.addEventListener('click', () => this.resetApp());

        // Error events
        this.retryBtn?.addEventListener('click', () => this.hideError());

        // Keyboard shortcuts
        document.addEventListener('keydown', (e) => this.handleKeyboard(e));
    }

    setupDragAndDrop() {
        if (!this.uploadArea) return;

        ['dragenter', 'dragover', 'dragleave', 'drop'].forEach(eventName => {
            this.uploadArea.addEventListener(eventName, this.preventDefaults, false);
            document.body.addEventListener(eventName, this.preventDefaults, false);
        });

        ['dragenter', 'dragover'].forEach(eventName => {
            this.uploadArea.addEventListener(eventName, () => {
                this.uploadArea.classList.add('dragover');
            }, false);
        });

        ['dragleave', 'drop'].forEach(eventName => {
            this.uploadArea.addEventListener(eventName, () => {
                this.uploadArea.classList.remove('dragover');
            }, false);
        });

        this.uploadArea.addEventListener('drop', (e) => this.handleDrop(e), false);
    }

    preventDefaults(e) {
        e.preventDefault();
        e.stopPropagation();
    }

    handleDrop(e) {
        const dt = e.dataTransfer;
        const files = dt.files;

        if (files.length > 0) {
            this.handleFile(files[0]);
        }
    }

    handleFileSelect(e) {
        const file = e.target.files[0];
        if (file) {
            this.handleFile(file);
        }
    }

    async handleFile(file) {
        // Validate file
        if (!this.validateFile(file)) {
            return;
        }

        this.showUploadProgress();

        try {
            const formData = new FormData();
            formData.append('file', file);

            const response = await this.uploadWithProgress('/upload', formData);
            const result = JSON.parse(response.responseText);

            if (result.success) {
                this.sessionId = result.session_id;
                this.showImagePreview(result);
                this.showToast('✅ Imagem carregada com sucesso!', 'success');
            } else {
                throw new Error(result.error || 'Erro no upload');
            }
        } catch (error) {
            this.showError(`Erro no upload: ${error.message}`);
        } finally {
            this.hideUploadProgress();
        }
    }

    validateFile(file) {
        const maxSize = 20 * 1024 * 1024; // 20MB
        const allowedTypes = ['image/jpeg', 'image/png', 'image/webp', 'image/bmp'];

        if (file.size > maxSize) {
            this.showError('Arquivo muito grande. Máximo: 20MB');
            return false;
        }

        if (!allowedTypes.includes(file.type)) {
            this.showError('Formato não suportado. Use: JPG, PNG, WebP ou BMP');
            return false;
        }

        return true;
    }

    async uploadWithProgress(url, formData) {
        return new Promise((resolve, reject) => {
            const xhr = new XMLHttpRequest();

            xhr.upload.addEventListener('progress', (e) => {
                if (e.lengthComputable) {
                    const percentComplete = (e.loaded / e.total) * 100;
                    this.updateUploadProgress(percentComplete);
                }
            });

            xhr.addEventListener('load', () => {
                if (xhr.status >= 200 && xhr.status < 300) {
                    resolve(xhr);
                } else {
                    reject(new Error(`HTTP ${xhr.status}: ${xhr.statusText}`));
                }
            });

            xhr.addEventListener('error', () => {
                reject(new Error('Erro de rede'));
            });

            xhr.open('POST', url);
            xhr.send(formData);
        });
    }

    showUploadProgress() {
        this.uploadProgress.style.display = 'block';
        this.updateUploadProgress(0);
    }

    updateUploadProgress(percent) {
        this.progressFill.style.width = `${percent}%`;
        this.progressText.textContent = `Enviando... ${Math.round(percent)}%`;
    }

    hideUploadProgress() {
        this.uploadProgress.style.display = 'none';
    }

    showImagePreview(data) {
        // Update image details
        this.imageDetails.innerHTML = `
            <div><strong>Nome:</strong> ${data.filename}</div>
            <div><strong>Dimensões:</strong> ${data.width} × ${data.height}px</div>
            <div><strong>Formato:</strong> ${data.filename.split('.').pop().toUpperCase()}</div>
        `;

        // Show preview image
        this.imagePreview.src = data.preview;

        // Show sections
        this.hideAllSections();
        this.previewSection.style.display = 'block';
        this.controlsSection.style.display = 'block';
    }

    async loadMotionTypes() {
        try {
            const response = await fetch('/motion_types');
            const data = await response.json();
            
            if (data.motion_types) {
                this.populateMotionTypes(data.motion_types);
            }
        } catch (error) {
            console.warn('Não foi possível carregar tipos de movimento:', error);
        }
    }

    populateMotionTypes(motionTypes) {
        if (!this.motionTypeSelect) return;

        this.motionTypeSelect.innerHTML = '';
        motionTypes.forEach(type => {
            const option = document.createElement('option');
            option.value = type.id;
            option.textContent = type.name;
            option.title = type.description;
            this.motionTypeSelect.appendChild(option);
        });
    }

    async generatePreview() {
        if (!this.sessionId) {
            this.showError('Nenhuma imagem carregada');
            return;
        }

        this.showLoading('Gerando preview...');
        this.setButtonState(this.previewBtn, true);

        try {
            const response = await fetch('/preview_animation', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    session_id: this.sessionId,
                    motion_type: this.currentMotionType
                })
            });

            const result = await response.json();

            if (result.success) {
                this.showAnimationPreview(result);
                this.showToast('🎬 Preview gerado com sucesso!', 'success');
            } else {
                throw new Error(result.error || 'Erro na geração do preview');
            }
        } catch (error) {
            this.showError(`Erro no preview: ${error.message}`);
        } finally {
            this.hideLoading();
            this.setButtonState(this.previewBtn, false);
        }
    }

    showAnimationPreview(data) {
        this.animationFrames = data.frames;
        this.animationIndex = 0;
        this.animationPlaying = false;

        // Update animation info
        this.animationInfo.innerHTML = `
            ${data.frame_count} frames • ${data.processing_ms}ms
        `;

        // Setup canvas
        if (this.canvas && this.animationFrames.length > 0) {
            this.loadFrameToCanvas(0);
        }

        // Show animation section
        this.animationSection.style.display = 'block';
        this.updatePlayPauseButton();
    }

    loadFrameToCanvas(index) {
        if (!this.canvas || !this.ctx || !this.animationFrames[index]) return;

        const img = new Image();
        img.onload = () => {
            this.canvas.width = img.width;
            this.canvas.height = img.height;
            this.ctx.clearRect(0, 0, this.canvas.width, this.canvas.height);
            this.ctx.drawImage(img, 0, 0);
        };
        img.src = this.animationFrames[index];
    }

    toggleAnimation() {
        if (this.animationFrames.length === 0) return;

        this.animationPlaying = !this.animationPlaying;
        this.updatePlayPauseButton();

        if (this.animationPlaying) {
            this.startAnimation();
        } else {
            this.stopAnimation();
        }
    }

    startAnimation() {
        if (this.animationInterval) {
            clearInterval(this.animationInterval);
        }

        this.animationInterval = setInterval(() => {
            this.animationIndex = (this.animationIndex + 1) % this.animationFrames.length;
            this.loadFrameToCanvas(this.animationIndex);
        }, 100); // ~10 FPS for preview
    }

    stopAnimation() {
        if (this.animationInterval) {
            clearInterval(this.animationInterval);
            this.animationInterval = null;
        }
    }

    updatePlayPauseButton() {
        if (this.playPauseBtn) {
            this.playPauseBtn.textContent = this.animationPlaying ? '⏸️' : '▶️';
        }
    }

    clearAnimationPreview() {
        this.stopAnimation();
        this.animationFrames = [];
        this.animationSection.style.display = 'none';
    }

    async generateVideo() {
        if (!this.sessionId) {
            this.showError('Nenhuma imagem carregada');
            return;
        }

        this.showProcessing();
        this.setButtonState(this.generateBtn, true);

        try {
            const response = await fetch('/generate_video', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    session_id: this.sessionId,
                    motion_type: this.currentMotionType,
                    quality: this.currentQuality
                })
            });

            const result = await response.json();

            if (result.success) {
                this.showResult(result);
                this.showToast('🎉 Vídeo gerado com sucesso!', 'success');
            } else {
                throw new Error(result.error || 'Erro na geração do vídeo');
            }
        } catch (error) {
            this.showError(`Erro na geração: ${error.message}`);
        } finally {
            this.hideProcessing();
            this.setButtonState(this.generateBtn, false);
        }
    }

    showProcessing() {
        this.hideAllSections();
        this.processingSection.style.display = 'block';
        
        // Simulate processing steps
        this.simulateProcessingSteps();
    }

    simulateProcessingSteps() {
        const steps = [
            { id: 'step1', delay: 1000, text: 'Analisando imagem...' },
            { id: 'step2', delay: 3000, text: 'Gerando mapa de profundidade...' },
            { id: 'step3', delay: 5000, text: 'Criando animação parallax...' },
            { id: 'step4', delay: 7000, text: 'Aplicando efeitos cinematográficos...' },
            { id: 'step5', delay: 9000, text: 'Exportando vídeo...' }
        ];

        steps.forEach((step, index) => {
            setTimeout(() => {
                // Mark previous steps as completed
                for (let i = 0; i < index; i++) {
                    const prevStep = document.getElementById(steps[i].id);
                    if (prevStep) {
                        prevStep.classList.remove('active');
                        prevStep.classList.add('completed');
                    }
                }

                // Mark current step as active
                const currentStep = document.getElementById(step.id);
                if (currentStep) {
                    currentStep.classList.add('active');
                }

                // Update status text
                this.processingStatus.textContent = step.text;
            }, step.delay);
        });
    }

    hideProcessing() {
        this.processingSection.style.display = 'none';
        
        // Reset processing steps
        this.processingSteps.forEach(step => {
            step.classList.remove('active', 'completed');
        });
    }

    showResult(data) {
        this.hideAllSections();
        this.resultSection.style.display = 'block';

        // Update result info
        this.resultInfo.innerHTML = `
            <div><strong>Arquivo:</strong> ${data.filename}</div>
            <div><strong>Tamanho:</strong> ${data.file_size_mb} MB</div>
            <div><strong>Movimento:</strong> ${this.getMotionTypeName(data.motion_type)}</div>
            <div><strong>Qualidade:</strong> ${data.quality}</div>
            <div><strong>Tempo:</strong> ${(data.processing_ms / 1000).toFixed(1)}s</div>
            <div id="downloadStatus" class="download-status">
                <span class="download-icon">⬇️</span>
                <span class="download-text">Preparando download...</span>
            </div>
        `;

        // Store download URL
        this.downloadUrl = data.download_url;
        
        // Start automatic download with status feedback
        this.startAutomaticDownload();
    }

    getMotionTypeName(motionType) {
        const names = {
            'zoom_parallax': 'Zoom Parallax',
            'pan_left': 'Pan Esquerda',
            'pan_right': 'Pan Direita'
        };
        return names[motionType] || motionType;
    }

    startAutomaticDownload() {
        if (!this.downloadUrl) {
            this.updateDownloadStatus('❌', 'Erro: URL de download não encontrada', 'error');
            return;
        }

        // Update status to downloading
        this.updateDownloadStatus('⬇️', 'Verificando arquivo...', 'downloading');

        // Verify file exists before download
        this.verifyFileExists()
            .then(() => {
                this.updateDownloadStatus('⬇️', 'Iniciando download...', 'downloading');
                // Start download after a short delay to show status
                setTimeout(() => {
                    this.performDownload();
                }, 1000);
            })
            .catch((error) => {
                console.error('File verification failed:', error);
                this.updateDownloadStatus('❌', 'Arquivo não encontrado no servidor', 'error');
                this.showToast('❌ Arquivo não encontrado. Tente gerar o vídeo novamente.', 'error');
            });
    }

    async verifyFileExists() {
        try {
            const response = await fetch(this.downloadUrl, { method: 'HEAD' });
            if (!response.ok) {
                throw new Error(`Arquivo não encontrado (${response.status})`);
            }
            return true;
        } catch (error) {
            throw new Error('Não foi possível verificar o arquivo');
        }
    }

    updateDownloadStatus(icon, text, status = '') {
        const downloadStatus = document.getElementById('downloadStatus');
        if (downloadStatus) {
            const iconElement = downloadStatus.querySelector('.download-icon');
            const textElement = downloadStatus.querySelector('.download-text');
            
            if (iconElement) iconElement.textContent = icon;
            if (textElement) textElement.textContent = text;
            
            // Update CSS class for styling
            downloadStatus.className = `download-status ${status}`;
        }
    }

    performDownload() {
        try {
            // Validate download URL
            if (!this.downloadUrl || !this.isValidUrl(this.downloadUrl)) {
                throw new Error('URL de download inválida');
            }

            // Check browser compatibility
            if (!this.isBrowserCompatible()) {
                this.fallbackDownload();
                return;
            }

            // Create download link
            const link = document.createElement('a');
            link.href = this.downloadUrl;
            link.download = '';
            link.style.display = 'none';
            
            // Add event listeners to track download
            let downloadStarted = false;
            
            const handleFocus = () => {
                downloadStarted = true;
                window.removeEventListener('focus', handleFocus);
                this.updateDownloadStatus('✅', 'Download iniciado com sucesso!', 'success');
                this.showToast('📥 Download iniciado! Verifique sua pasta de downloads.', 'success');
                
                setTimeout(() => {
                    this.updateDownloadStatus('💾', 'Clique no botão para baixar novamente', 'ready');
                }, 3000);
            };

            // Listen for window focus (indicates user returned from download dialog)
            window.addEventListener('focus', handleFocus);
            
            // Fallback timeout
            setTimeout(() => {
                if (!downloadStarted) {
                    window.removeEventListener('focus', handleFocus);
                    this.updateDownloadStatus('✅', 'Download iniciado!', 'success');
                    this.showToast('📥 Download iniciado! Se não funcionou, tente o botão de download.', 'success');
                    
                    setTimeout(() => {
                        this.updateDownloadStatus('💾', 'Clique no botão para baixar novamente', 'ready');
                    }, 3000);
                }
            }, 2000);
            
            // Add to DOM, click, and remove
            document.body.appendChild(link);
            link.click();
            document.body.removeChild(link);
            
        } catch (error) {
            console.error('Download error:', error);
            this.updateDownloadStatus('❌', `Erro: ${error.message}`, 'error');
            this.showToast('❌ Erro no download. Tente usar o botão de download manual.', 'error');
        }
    }

    isValidUrl(url) {
        try {
            new URL(url, window.location.origin);
            return true;
        } catch {
            return false;
        }
    }

    isBrowserCompatible() {
        // Check if browser supports download attribute
        const a = document.createElement('a');
        return 'download' in a;
    }

    fallbackDownload() {
        // Fallback for older browsers
        this.updateDownloadStatus('🔗', 'Abrindo link de download...', 'downloading');
        
        try {
            window.open(this.downloadUrl, '_blank');
            this.updateDownloadStatus('✅', 'Link aberto em nova aba', 'success');
            this.showToast('🔗 Link de download aberto em nova aba', 'success');
        } catch (error) {
            this.updateDownloadStatus('❌', 'Erro ao abrir link', 'error');
            this.showToast('❌ Erro ao abrir link. Copie a URL manualmente.', 'error');
        }
        
        setTimeout(() => {
            this.updateDownloadStatus('💾', 'Clique no botão para tentar novamente', 'ready');
        }, 3000);
    }

    downloadVideo() {
        if (this.downloadUrl) {
            this.updateDownloadStatus('⬇️', 'Baixando arquivo...', 'downloading');
            this.performDownload();
        } else {
            this.showError('URL de download não disponível');
        }
    }

    resetApp() {
        // Cleanup session
        if (this.sessionId) {
            fetch(`/cleanup/${this.sessionId}`, { method: 'POST' })
                .catch(error => console.warn('Cleanup error:', error));
        }

        // Reset state
        this.sessionId = null;
        this.animationFrames = [];
        this.downloadUrl = null;
        this.stopAnimation();

        // Reset UI
        this.hideAllSections();
        this.uploadSection.style.display = 'block';
        this.fileInput.value = '';
        
        // Reset form values
        this.motionTypeSelect.value = 'zoom_parallax';
        this.qualitySelect.value = 'high';
        this.currentMotionType = 'zoom_parallax';
        this.currentQuality = 'high';
    }

    showError(message) {
        this.hideAllSections();
        this.errorSection.style.display = 'block';
        this.errorMessage.textContent = message;
        this.showToast(`❌ ${message}`, 'error');
    }

    hideError() {
        this.errorSection.style.display = 'none';
        this.uploadSection.style.display = 'block';
    }

    hideAllSections() {
        [
            this.previewSection,
            this.controlsSection,
            this.animationSection,
            this.processingSection,
            this.resultSection,
            this.errorSection
        ].forEach(section => {
            if (section) section.style.display = 'none';
        });
    }

    showLoading(text = 'Carregando...') {
        this.loadingOverlay.style.display = 'flex';
        this.loadingText.textContent = text;
    }

    hideLoading() {
        this.loadingOverlay.style.display = 'none';
    }

    setButtonState(button, disabled) {
        if (button) {
            button.disabled = disabled;
        }
    }

    showToast(message, type = 'info') {
        const icons = {
            success: '✅',
            error: '❌',
            warning: '⚠️',
            info: 'ℹ️'
        };

        document.getElementById('toastIcon').textContent = icons[type] || icons.info;
        document.getElementById('toastMessage').textContent = message;
        
        this.toast.className = `toast ${type}`;
        this.toast.style.display = 'block';

        // Auto hide after 5 seconds
        setTimeout(() => {
            this.toast.style.display = 'none';
        }, 5000);
    }

    handleKeyboard(e) {
        // Keyboard shortcuts
        if (e.ctrlKey || e.metaKey) {
            switch (e.key) {
                case 'o':
                    e.preventDefault();
                    this.fileInput?.click();
                    break;
                case 'Enter':
                    e.preventDefault();
                    if (this.previewSection.style.display !== 'none') {
                        this.generateVideo();
                    }
                    break;
            }
        }

        // Escape key
        if (e.key === 'Escape') {
            this.closeModals();
        }

        // Space for play/pause
        if (e.key === ' ' && this.animationSection.style.display !== 'none') {
            e.preventDefault();
            this.toggleAnimation();
        }
    }

    closeModals() {
        document.querySelectorAll('.modal').forEach(modal => {
            modal.style.display = 'none';
        });
    }
}

// Modal functions (global scope for onclick handlers)
function showAbout() {
    document.getElementById('aboutModal').style.display = 'flex';
}

function showHelp() {
    document.getElementById('helpModal').style.display = 'flex';
}

function closeModal(modalId) {
    document.getElementById(modalId).style.display = 'none';
}

// Initialize app when DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
    window.parallaxApp = new ParallaxApp();
});

// Handle page visibility changes
document.addEventListener('visibilitychange', () => {
    if (document.hidden && window.parallaxApp) {
        window.parallaxApp.stopAnimation();
    }
});

// Handle beforeunload for cleanup
window.addEventListener('beforeunload', () => {
    if (window.parallaxApp && window.parallaxApp.sessionId) {
        navigator.sendBeacon(`/cleanup/${window.parallaxApp.sessionId}`, '{}');
    }
});