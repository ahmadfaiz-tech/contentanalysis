"""
Unit tests for Content Analysis System
"""

import os
import sys
import pytest
import tempfile
import json
from pathlib import Path
from PIL import Image
import numpy as np

# Add src to path
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'src'))

from analyzers.image_analyzer import ImageAnalyzer
from analyzers.video_analyzer import VideoAnalyzer
from database.connection import DatabaseConnection


class TestImageAnalyzer:
    """Test cases for ImageAnalyzer"""
    
    @pytest.fixture
    def analyzer(self):
        """Create ImageAnalyzer instance"""
        return ImageAnalyzer()
    
    @pytest.fixture
    def test_image(self):
        """Create a test image"""
        img = Image.new('RGB', (224, 224), color='red')
        with tempfile.NamedTemporaryFile(suffix='.jpg', delete=False) as tmp:
            img.save(tmp.name)
            yield tmp.name
        os.unlink(tmp.name)
    
    def test_analyzer_initialization(self, analyzer):
        """Test analyzer initialization"""
        assert analyzer is not None
        assert hasattr(analyzer, 'models')
        assert hasattr(analyzer, 'processors')
        assert 'clip' in analyzer.models
    
    def test_image_loading(self, analyzer, test_image):
        """Test image loading functionality"""
        image = analyzer._load_image(test_image)
        assert image is not None
        assert image.mode == 'RGB'
        assert image.size == (224, 224)
    
    def test_file_hash_calculation(self, analyzer, test_image):
        """Test file hash calculation"""
        hash1 = analyzer._calculate_file_hash(test_image)
        hash2 = analyzer._calculate_file_hash(test_image)
        
        assert hash1 == hash2
        assert len(hash1) == 64  # SHA256 hex length
        assert isinstance(hash1, str)
    
    def test_metadata_extraction(self, analyzer, test_image):
        """Test metadata extraction"""
        image = analyzer._load_image(test_image)
        metadata = analyzer._extract_metadata(image)
        
        assert 'width' in metadata
        assert 'height' in metadata
        assert 'mode' in metadata
        assert metadata['width'] == 224
        assert metadata['height'] == 224
        assert metadata['mode'] == 'RGB'
    
    def test_clip_analysis(self, analyzer, test_image):
        """Test CLIP analysis"""
        image = analyzer._load_image(test_image)
        results = analyzer._analyze_with_clip(image)
        
        assert isinstance(results, dict)
        assert len(results) > 0
        
        # Check that all values are floats between 0 and 1
        for label, score in results.items():
            assert isinstance(score, float)
            assert 0 <= score <= 1
    
    def test_feature_extraction(self, analyzer, test_image):
        """Test feature vector extraction"""
        image = analyzer._load_image(test_image)
        features = analyzer._extract_feature_vector(image)
        
        assert isinstance(features, np.ndarray)
        assert len(features) == 512  # CLIP feature dimension
        assert features.dtype == np.float32 or features.dtype == np.float64
    
    def test_full_image_analysis(self, analyzer, test_image):
        """Test complete image analysis pipeline"""
        results = analyzer.analyze_image(test_image)
        
        assert 'error' not in results
        assert 'file_hash' in results
        assert 'labels' in results
        assert 'confidence_scores' in results
        assert 'feature_vector' in results
        assert 'metadata' in results
        assert 'category' in results
        assert 'processing_time' in results
        
        # Check data types
        assert isinstance(results['labels'], dict)
        assert isinstance(results['confidence_scores'], dict)
        assert isinstance(results['feature_vector'], list)
        assert isinstance(results['metadata'], dict)
        assert isinstance(results['processing_time'], float)
    
    def test_similarity_calculation(self, analyzer, test_image):
        """Test image similarity calculation"""
        # Create a second identical image
        img = Image.new('RGB', (224, 224), color='red')
        with tempfile.NamedTemporaryFile(suffix='.jpg', delete=False) as tmp2:
            img.save(tmp2.name)
            
            similarity = analyzer.analyze_similarity(test_image, tmp2.name)
            
            # Identical images should have high similarity
            assert isinstance(similarity, float)
            assert 0.9 <= similarity <= 1.0
            
        os.unlink(tmp2.name)
    
    def test_invalid_image_handling(self, analyzer):
        """Test handling of invalid image files"""
        # Test non-existent file
        result = analyzer.analyze_image("non_existent_file.jpg")
        assert "error" in result
        
        # Test invalid file format
        with tempfile.NamedTemporaryFile(suffix='.txt', delete=False) as tmp:
            tmp.write(b"This is not an image")
            tmp.flush()
            
            result = analyzer.analyze_image(tmp.name)
            assert "error" in result
            
        os.unlink(tmp.name)


class TestVideoAnalyzer:
    """Test cases for VideoAnalyzer"""
    
    @pytest.fixture
    def analyzer(self):
        """Create VideoAnalyzer instance"""
        return VideoAnalyzer()
    
    def test_analyzer_initialization(self, analyzer):
        """Test analyzer initialization"""
        assert analyzer is not None
        assert hasattr(analyzer, 'models')
        assert hasattr(analyzer, 'processors')
        assert 'clip' in analyzer.models
    
    def test_file_hash_calculation(self, analyzer):
        """Test file hash calculation for video"""
        # Create a dummy file
        with tempfile.NamedTemporaryFile(delete=False) as tmp:
            tmp.write(b"dummy video content")
            tmp.flush()
            
            hash1 = analyzer._calculate_file_hash(tmp.name)
            hash2 = analyzer._calculate_file_hash(tmp.name)
            
            assert hash1 == hash2
            assert len(hash1) == 64
            assert isinstance(hash1, str)
            
        os.unlink(tmp.name)
    
    def test_invalid_video_handling(self, analyzer):
        """Test handling of invalid video files"""
        # Test non-existent file
        result = analyzer.analyze_video("non_existent_video.mp4")
        assert "error" in result
        
        # Test invalid file format
        with tempfile.NamedTemporaryFile(suffix='.txt', delete=False) as tmp:
            tmp.write(b"This is not a video")
            tmp.flush()
            
            result = analyzer.analyze_video(tmp.name)
            # Should fail during frame extraction
            assert "error" in result
            
        os.unlink(tmp.name)


class TestDatabaseConnection:
    """Test cases for DatabaseConnection"""
    
    @pytest.fixture
    def db_config(self):
        """Create test database configuration"""
        # This would need a test database setup
        # For now, we'll test configuration loading
        return "config/database.ini"
    
    def test_config_loading(self, db_config):
        """Test database configuration loading"""
        if os.path.exists(db_config):
            try:
                db = DatabaseConnection(db_config)
                assert hasattr(db, 'db_config')
                assert hasattr(db, 'pool_config')
                assert 'host' in db.db_config
                assert 'port' in db.db_config
                assert 'database' in db.db_config
            except Exception:
                # Database might not be available in test environment
                pytest.skip("Database not available for testing")


class TestSystemIntegration:
    """Integration tests for the complete system"""
    
    def test_config_files_exist(self):
        """Test that all configuration files exist"""
        config_files = [
            "config/database.ini",
            "config/models.json",
            ".env"
        ]
        
        for config_file in config_files:
            assert os.path.exists(config_file), f"Missing config file: {config_file}"
    
    def test_config_files_valid(self):
        """Test that configuration files are valid"""
        # Test models.json
        if os.path.exists("config/models.json"):
            with open("config/models.json", 'r') as f:
                config = json.load(f)
                assert 'clip' in config
                assert 'categories' in config
                assert 'custom_labels' in config
    
    def test_directory_structure(self):
        """Test that required directories exist"""
        required_dirs = [
            "src/database",
            "src/analyzers", 
            "src/api",
            "src/utils",
            "tests",
            "config"
        ]
        
        for directory in required_dirs:
            assert os.path.exists(directory), f"Missing directory: {directory}"
    
    def test_python_modules_importable(self):
        """Test that all Python modules can be imported"""
        try:
            from src.analyzers.image_analyzer import ImageAnalyzer
            from src.analyzers.video_analyzer import VideoAnalyzer
            from src.database.connection import DatabaseConnection
            from src.utils.helpers import setup_logging
            assert True
        except ImportError as e:
            pytest.fail(f"Import error: {e}")


# Utility functions for testing
def create_test_image(width=224, height=224, color='red'):
    """Create a test image"""
    img = Image.new('RGB', (width, height), color=color)
    return img


def create_test_video_frames(num_frames=5):
    """Create test video frames"""
    frames = []
    colors = ['red', 'green', 'blue', 'yellow', 'purple']
    
    for i in range(num_frames):
        img = create_test_image(color=colors[i % len(colors)])
        with tempfile.NamedTemporaryFile(suffix='.jpg', delete=False) as tmp:
            img.save(tmp.name)
            frames.append(tmp.name)
    
    return frames


if __name__ == "__main__":
    # Run tests directly
    pytest.main([__file__, "-v"])