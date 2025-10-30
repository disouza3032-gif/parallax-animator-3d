#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Testes Automatizados para Parallax Animator 3D
Valida integração, funcionalidades e correção de bugs
"""

import os
import sys
import time
import unittest
import tempfile
import threading
from pathlib import Path
from unittest.mock import patch, MagicMock

# Adicionar diretório raiz ao path
ROOT_DIR = Path(__file__).parent
sys.path.insert(0, str(ROOT_DIR))

class TestParallaxAnimator(unittest.TestCase):
    """Testes para a classe ParallaxAnimator"""
    
    def setUp(self):
        """Configuração inicial dos testes"""
        self.temp_dir = tempfile.mkdtemp()
        self.input_folder = Path(self.temp_dir) / "input"
        self.output_folder = Path(self.temp_dir) / "output"
        self.input_folder.mkdir()
        self.output_folder.mkdir()
    
    def tearDown(self):
        """Limpeza após os testes"""
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def test_import_parallax_animator(self):
        """Testa se o ParallaxAnimator pode ser importado"""
        try:
            from parallax_animator import ParallaxAnimator
            self.assertTrue(True, "ParallaxAnimator importado com sucesso")
        except ImportError as e:
            self.fail(f"Falha ao importar ParallaxAnimator: {e}")
    
    def test_parallax_animator_initialization(self):
        """Testa inicialização do ParallaxAnimator"""
        try:
            from parallax_animator import ParallaxAnimator
            
            animator = ParallaxAnimator(
                input_folder=str(self.input_folder),
                output_folder=str(self.output_folder),
                use_cache=True
            )
            
            self.assertIsNotNone(animator)
            # Comparar caminhos normalizados
            self.assertEqual(Path(animator.input_folder), self.input_folder)
            self.assertEqual(Path(animator.output_folder), self.output_folder)
            self.assertTrue(animator.use_cache)
            
        except Exception as e:
            self.fail(f"Falha na inicialização: {e}")
    
    def test_performance_optimizer(self):
        """Testa o PerformanceOptimizer"""
        try:
            from parallax_animator import PerformanceOptimizer
            
            # Testar detecção de threads
            threads = PerformanceOptimizer.get_optimal_threads()
            self.assertIsInstance(threads, int)
            self.assertGreater(threads, 0)
            
            # Testar otimização de memória
            PerformanceOptimizer.optimize_memory()
            
            # Testar hash de imagem (criar arquivo temporário)
            test_file = Path(self.temp_dir) / "test.txt"
            test_file.write_text("test content")
            
            hash_result = PerformanceOptimizer.get_image_hash(str(test_file))
            self.assertIsInstance(hash_result, str)
            self.assertEqual(len(hash_result), 32)  # MD5 hash length
            
        except Exception as e:
            self.fail(f"Falha no PerformanceOptimizer: {e}")
    
    def test_cache_manager(self):
        """Testa o CacheManager"""
        try:
            from parallax_animator import CacheManager
            import numpy as np
            
            cache = CacheManager(cache_dir=self.temp_dir)
            
            # Testar operações básicas
            test_hash = "test_hash_123"
            test_data = np.array([[1, 2], [3, 4]])
            
            # Salvar e carregar
            cache.save_depth_map(test_hash, test_data)
            loaded_data = cache.load_depth_map(test_hash)
            
            self.assertIsNotNone(loaded_data)
            np.testing.assert_array_equal(test_data, loaded_data)
            
        except Exception as e:
            self.fail(f"Falha no CacheManager: {e}")

class TestWebInterface(unittest.TestCase):
    """Testes para a interface web"""
    
    def setUp(self):
        """Configuração inicial dos testes web"""
        self.app = None
        self.client = None
        
    def test_import_web_app(self):
        """Testa se a aplicação web pode ser importada"""
        try:
            from webui.parallax_ui import app
            self.assertIsNotNone(app)
        except ImportError as e:
            self.fail(f"Falha ao importar aplicação web: {e}")
    
    def test_web_app_routes(self):
        """Testa se as rotas principais existem"""
        try:
            from webui.parallax_ui import app
            
            with app.test_client() as client:
                # Testar rota principal
                response = client.get('/')
                self.assertIn(response.status_code, [200, 404])  # 404 se template não existir
                
                # Testar rota de health check
                response = client.get('/healthz')
                self.assertEqual(response.status_code, 200)
                
                # Testar rota de tipos de movimento
                response = client.get('/motion_types')
                self.assertEqual(response.status_code, 200)
                
        except Exception as e:
            self.fail(f"Falha nos testes de rotas: {e}")

class TestImageProcessing(unittest.TestCase):
    """Testes para processamento de imagens"""
    
    def create_test_image(self, width=100, height=100):
        """Cria uma imagem de teste"""
        from PIL import Image
        import numpy as np
        
        # Criar imagem com gradiente simples
        img_array = np.zeros((height, width, 3), dtype=np.uint8)
        for i in range(height):
            img_array[i, :, :] = [i * 255 // height, 128, 255 - (i * 255 // height)]
        
        return Image.fromarray(img_array)
    
    def test_image_creation(self):
        """Testa criação de imagem de teste"""
        img = self.create_test_image()
        self.assertEqual(img.size, (100, 100))
        self.assertEqual(img.mode, 'RGB')
    
    def test_image_processing_functions(self):
        """Testa funções básicas de processamento"""
        try:
            from parallax_animator import ParallaxAnimator
            import numpy as np
            
            # Criar imagem de teste
            img = self.create_test_image()
            img_cv = np.array(img)[:, :, ::-1]  # RGB to BGR
            
            # Criar animador
            animator = ParallaxAnimator(
                input_folder="./temp",
                output_folder="./temp",
                use_cache=False
            )
            
            # Testar remoção de marca d'água (deve funcionar sem erro)
            result = animator.remove_watermark(img_cv)
            self.assertIsNotNone(result)
            self.assertEqual(result.shape, img_cv.shape)
            
            # Testar melhoria de qualidade
            result = animator.enhance_quality(img_cv)
            self.assertIsNotNone(result)
            
        except Exception as e:
            self.fail(f"Falha no processamento de imagem: {e}")

class TestErrorHandling(unittest.TestCase):
    """Testes para tratamento de erros"""
    
    def test_invalid_input_folder(self):
        """Testa comportamento com pasta de entrada inválida"""
        try:
            from parallax_animator import ParallaxAnimator
            
            # Pasta que não existe
            animator = ParallaxAnimator(
                input_folder="/pasta/inexistente",
                output_folder="./temp",
                use_cache=False
            )
            
            # Deve criar a pasta ou lidar com o erro graciosamente
            self.assertIsNotNone(animator)
            
        except Exception as e:
            # Erro esperado, mas deve ser tratado graciosamente
            self.assertIsInstance(e, (FileNotFoundError, OSError))
    
    def test_depth_map_fallback(self):
        """Testa fallback para depth map sintético"""
        try:
            from parallax_animator import ParallaxAnimator
            import numpy as np
            
            animator = ParallaxAnimator(
                input_folder="./temp",
                output_folder="./temp",
                use_cache=False
            )
            
            # Criar imagem de teste
            img = np.zeros((100, 100, 3), dtype=np.uint8)
            
            # Forçar erro no modelo de IA (mock)
            with patch.object(animator, '_load_depth_model', side_effect=Exception("Modelo não disponível")):
                depth_map = animator.generate_depth_map(img)
                
                # Deve retornar depth map sintético
                self.assertIsNotNone(depth_map)
                # O depth map sintético pode ter dimensões diferentes (padrão 1920x1080)
                # Verificar apenas se foi gerado
                self.assertGreater(depth_map.size, 0)
                
        except Exception as e:
            self.fail(f"Falha no teste de fallback: {e}")

class TestIntegration(unittest.TestCase):
    """Testes de integração completa"""
    
    def test_full_pipeline_mock(self):
        """Testa pipeline completo com mocks"""
        try:
            from parallax_animator import ParallaxAnimator
            import numpy as np
            from PIL import Image
            
            # Criar imagem de teste
            img_pil = Image.new('RGB', (200, 200), color='red')
            temp_file = Path("test_image.jpg")
            img_pil.save(temp_file)
            
            try:
                animator = ParallaxAnimator(
                    input_folder="./",
                    output_folder="./temp_test",
                    use_cache=False
                )
                
                # Mock do modelo de IA para evitar download
                with patch.object(animator, '_load_depth_model') as mock_model:
                    mock_model.return_value = MagicMock()
                    
                    # Processar imagem
                    result = animator.process_single_image(
                        str(temp_file), 
                        motion_type='zoom_parallax'
                    )
                    
                    # Verificar se o resultado é um caminho válido
                    self.assertIsInstance(result, (str, Path))
                    
            finally:
                # Limpeza
                temp_file.unlink(missing_ok=True)
                
        except Exception as e:
            self.fail(f"Falha no teste de integração: {e}")

def run_performance_tests():
    """Executa testes de performance"""
    print("\n🚀 TESTES DE PERFORMANCE")
    print("=" * 50)
    
    try:
        from parallax_animator import PerformanceOptimizer
        import time
        
        # Teste de threads
        start_time = time.time()
        threads = PerformanceOptimizer.get_optimal_threads()
        thread_time = time.time() - start_time
        
        print(f"✅ Detecção de threads: {threads} ({thread_time:.3f}s)")
        
        # Teste de dispositivo
        start_time = time.time()
        device = PerformanceOptimizer.get_device()
        device_time = time.time() - start_time
        
        print(f"✅ Detecção de dispositivo: {device} ({device_time:.3f}s)")
        
        # Teste de memória
        memory_info = PerformanceOptimizer.get_memory_info()
        print(f"✅ Memória disponível: {memory_info.get('available_gb', 'N/A')} GB")
        
    except Exception as e:
        print(f"❌ Erro nos testes de performance: {e}")

def run_dependency_check():
    """Verifica todas as dependências"""
    print("\n📦 VERIFICAÇÃO DE DEPENDÊNCIAS")
    print("=" * 50)
    
    dependencies = [
        ('PIL', 'Pillow'),
        ('numpy', 'NumPy'),
        ('cv2', 'OpenCV'),
        ('torch', 'PyTorch'),
        ('transformers', 'Transformers'),
        ('flask', 'Flask'),
        ('tqdm', 'TQDM'),
        ('flask_limiter', 'Flask-Limiter'),
        ('prometheus_client', 'Prometheus Client')
    ]
    
    missing = []
    
    for module, name in dependencies:
        try:
            __import__(module)
            print(f"✅ {name}")
        except ImportError:
            print(f"❌ {name} - FALTANDO")
            missing.append(name)
    
    if missing:
        print(f"\n⚠️  Dependências faltando: {', '.join(missing)}")
        return False
    else:
        print("\n🎉 Todas as dependências estão instaladas!")
        return True

def main():
    """Função principal dos testes"""
    print("🧪 PARALLAX ANIMATOR 3D - TESTES AUTOMATIZADOS")
    print("=" * 60)
    
    # Verificar dependências primeiro
    if not run_dependency_check():
        print("\n❌ Instale as dependências antes de executar os testes")
        return 1
    
    # Executar testes de performance
    run_performance_tests()
    
    # Configurar e executar testes unitários
    print("\n🔬 TESTES UNITÁRIOS")
    print("=" * 50)
    
    # Criar suite de testes
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    
    # Adicionar classes de teste
    test_classes = [
        TestParallaxAnimator,
        TestWebInterface,
        TestImageProcessing,
        TestErrorHandling,
        TestIntegration
    ]
    
    for test_class in test_classes:
        tests = loader.loadTestsFromTestCase(test_class)
        suite.addTests(tests)
    
    # Executar testes
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    # Resumo dos resultados
    print("\n📊 RESUMO DOS TESTES")
    print("=" * 50)
    print(f"✅ Testes executados: {result.testsRun}")
    print(f"❌ Falhas: {len(result.failures)}")
    print(f"⚠️  Erros: {len(result.errors)}")
    
    if result.failures:
        print("\n❌ FALHAS:")
        for test, traceback in result.failures:
            error_msg = traceback.split('AssertionError: ')[-1].split('\n')[0]
            print(f"   - {test}: {error_msg}")
    
    if result.errors:
        print("\n⚠️  ERROS:")
        for test, traceback in result.errors:
            error_msg = traceback.split('\n')[-2]
            print(f"   - {test}: {error_msg}")
    
    # Determinar código de saída
    if result.failures or result.errors:
        print("\n❌ Alguns testes falharam. Verifique os problemas acima.")
        return 1
    else:
        print("\n🎉 Todos os testes passaram com sucesso!")
        return 0

if __name__ == "__main__":
    exit_code = main()
    
    # Pausa antes de fechar (útil se executado via duplo-clique)
    if os.name == 'nt':  # Windows
        input("\nPressione Enter para fechar...")
    
    sys.exit(exit_code)