#!/usr/bin/env python3
"""
Auto-installer for all Python dependencies required by Content Analysis API.
This script automatically installs missing packages without user intervention.
"""

import subprocess
import sys
import os
import platform
import importlib.util

# Color codes for output
class Colors:
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    RED = '\033[91m'
    BLUE = '\033[94m'
    RESET = '\033[0m'
    BOLD = '\033[1m'

def print_colored(message, color=Colors.RESET):
    """Print colored message"""
    print(f"{color}{message}{Colors.RESET}")

def check_module(module_name, import_name=None):
    """Check if a Python module is installed"""
    if import_name is None:
        import_name = module_name

    spec = importlib.util.find_spec(import_name)
    return spec is not None

def run_pip_install(packages, description="packages"):
    """Run pip install command"""
    print_colored(f"\n→ Installing {description}...", Colors.BLUE)

    try:
        # Use pip from current Python environment
        cmd = [sys.executable, "-m", "pip", "install", "--upgrade"] + packages

        print_colored(f"   Command: {' '.join(cmd)}", Colors.YELLOW)

        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=600  # 10 minutes timeout
        )

        if result.returncode == 0:
            print_colored(f"✓ Successfully installed {description}", Colors.GREEN)
            return True
        else:
            print_colored(f"✗ Failed to install {description}", Colors.RED)
            print_colored(f"  Error: {result.stderr}", Colors.RED)
            return False

    except subprocess.TimeoutExpired:
        print_colored(f"✗ Installation timeout for {description}", Colors.RED)
        return False
    except Exception as e:
        print_colored(f"✗ Error installing {description}: {e}", Colors.RED)
        return False

def install_pytorch():
    """Install PyTorch based on platform"""
    print_colored("\n" + "="*80, Colors.BOLD)
    print_colored("Installing PyTorch (CRITICAL)", Colors.BOLD)
    print_colored("="*80, Colors.BOLD)

    # Check if CUDA is available
    is_windows = platform.system() == "Windows"

    if is_windows:
        # Windows: Install CPU version (smaller, faster)
        # For GPU support, users can manually install CUDA version
        pytorch_packages = [
            "torch",
            "torchvision",
            "torchaudio",
            "--index-url",
            "https://download.pytorch.org/whl/cpu"
        ]
    else:
        # Linux/Mac: Install CPU version
        pytorch_packages = [
            "torch",
            "torchvision",
            "torchaudio"
        ]

    return run_pip_install(pytorch_packages, "PyTorch + TorchVision + TorchAudio")

def install_transformers():
    """Install Transformers and related packages"""
    print_colored("\n" + "="*80, Colors.BOLD)
    print_colored("Installing Transformers (CRITICAL)", Colors.BOLD)
    print_colored("="*80, Colors.BOLD)

    packages = [
        "transformers",
        "accelerate",
        "safetensors",
        "sentencepiece",
        "protobuf"
    ]
    return run_pip_install(packages, "Transformers and dependencies")

def install_numpy_scipy():
    """Install NumPy and SciPy"""
    print_colored("\n" + "="*80, Colors.BOLD)
    print_colored("Installing NumPy & SciPy (CRITICAL)", Colors.BOLD)
    print_colored("="*80, Colors.BOLD)

    packages = ["numpy", "scipy"]
    return run_pip_install(packages, "NumPy and SciPy")

def install_cv_packages():
    """Install Computer Vision packages"""
    print_colored("\n" + "="*80, Colors.BOLD)
    print_colored("Installing Computer Vision packages", Colors.BOLD)
    print_colored("="*80, Colors.BOLD)

    packages = [
        "opencv-python",
        "opencv-contrib-python",
        "Pillow",
        "imageio"
    ]
    return run_pip_install(packages, "Computer Vision packages")

def install_audio_packages():
    """Install Audio processing packages"""
    print_colored("\n" + "="*80, Colors.BOLD)
    print_colored("Installing Audio packages", Colors.BOLD)
    print_colored("="*80, Colors.BOLD)

    packages = [
        "librosa",
        "soundfile",
        "pyAudioAnalysis"
    ]
    return run_pip_install(packages, "Audio processing packages")

def install_nlp_packages():
    """Install NLP packages"""
    print_colored("\n" + "="*80, Colors.BOLD)
    print_colored("Installing NLP packages", Colors.BOLD)
    print_colored("="*80, Colors.BOLD)

    packages = [
        "nltk",
        "spacy",
        "textblob",
        "langdetect",
        "vaderSentiment"
    ]
    return run_pip_install(packages, "NLP packages")

def install_ml_frameworks():
    """Install additional ML frameworks"""
    print_colored("\n" + "="*80, Colors.BOLD)
    print_colored("Installing ML Frameworks", Colors.BOLD)
    print_colored("="*80, Colors.BOLD)

    packages = [
        "scikit-learn",
        "xgboost",
        "lightgbm"
    ]
    return run_pip_install(packages, "ML frameworks")

def install_ocr_packages():
    """Install OCR packages"""
    print_colored("\n" + "="*80, Colors.BOLD)
    print_colored("Installing OCR packages", Colors.BOLD)
    print_colored("="*80, Colors.BOLD)

    # PaddlePaddle OCR (skip if Windows and causes issues)
    packages = ["easyocr", "pytesseract"]

    # Try to install PaddlePaddle on non-Windows or if user wants it
    is_windows = platform.system() == "Windows"
    if not is_windows:
        packages.append("paddlepaddle")
        packages.append("paddleocr")

    return run_pip_install(packages, "OCR packages")

def install_video_packages():
    """Install Video processing packages"""
    print_colored("\n" + "="*80, Colors.BOLD)
    print_colored("Installing Video packages", Colors.BOLD)
    print_colored("="*80, Colors.BOLD)

    packages = [
        "moviepy",
        "scenedetect[opencv]"
    ]
    return run_pip_install(packages, "Video processing packages")

def install_database_packages():
    """Install Database packages"""
    print_colored("\n" + "="*80, Colors.BOLD)
    print_colored("Installing Database packages", Colors.BOLD)
    print_colored("="*80, Colors.BOLD)

    packages = [
        "psycopg2-binary",
        "redis",
        "sqlalchemy"
    ]
    return run_pip_install(packages, "Database packages")

def install_ai_models():
    """Install specific AI model packages"""
    print_colored("\n" + "="*80, Colors.BOLD)
    print_colored("Installing AI Model packages", Colors.BOLD)
    print_colored("="*80, Colors.BOLD)

    packages = [
        "openai-clip",
        "openai-whisper",
        "detoxify"
    ]
    return run_pip_install(packages, "AI model packages")

def install_utility_packages():
    """Install utility packages"""
    print_colored("\n" + "="*80, Colors.BOLD)
    print_colored("Installing Utility packages", Colors.BOLD)
    print_colored("="*80, Colors.BOLD)

    packages = [
        "requests",
        "aiohttp",
        "python-dotenv",
        "tqdm",
        "pyyaml"
    ]
    return run_pip_install(packages, "Utility packages")

def main():
    """Main installation function"""
    print_colored("\n" + "="*80, Colors.BOLD)
    print_colored("Content Analysis API - Auto Dependency Installer", Colors.BOLD)
    print_colored("="*80 + "\n", Colors.BOLD)

    print_colored(f"Python: {sys.version}", Colors.YELLOW)
    print_colored(f"Platform: {platform.system()} {platform.release()}", Colors.YELLOW)
    print_colored(f"Python Executable: {sys.executable}\n", Colors.YELLOW)

    # Track installation results
    results = {}

    # Critical packages first
    print_colored("\n📦 INSTALLING CRITICAL PACKAGES", Colors.BOLD)
    print_colored("="*80, Colors.BOLD)

    results['numpy_scipy'] = install_numpy_scipy()
    results['pytorch'] = install_pytorch()
    results['transformers'] = install_transformers()

    # Optional but important packages
    print_colored("\n\n📦 INSTALLING OPTIONAL PACKAGES", Colors.BOLD)
    print_colored("="*80, Colors.BOLD)

    results['cv_packages'] = install_cv_packages()
    results['audio_packages'] = install_audio_packages()
    results['nlp_packages'] = install_nlp_packages()
    results['ml_frameworks'] = install_ml_frameworks()
    results['ocr_packages'] = install_ocr_packages()
    results['video_packages'] = install_video_packages()
    results['database_packages'] = install_database_packages()
    results['ai_models'] = install_ai_models()
    results['utility_packages'] = install_utility_packages()

    # Summary
    print_colored("\n\n" + "="*80, Colors.BOLD)
    print_colored("INSTALLATION SUMMARY", Colors.BOLD)
    print_colored("="*80, Colors.BOLD)

    success_count = sum(1 for v in results.values() if v)
    total_count = len(results)

    for name, success in results.items():
        status = "✓ SUCCESS" if success else "✗ FAILED"
        color = Colors.GREEN if success else Colors.RED
        print_colored(f"{status:12} - {name.replace('_', ' ').title()}", color)

    print_colored("\n" + "="*80, Colors.BOLD)
    print_colored(f"Installation Result: {success_count}/{total_count} package groups installed",
                  Colors.GREEN if success_count == total_count else Colors.YELLOW)
    print_colored("="*80 + "\n", Colors.BOLD)

    if success_count < total_count:
        print_colored("⚠️  Some packages failed to install. The application may have limited functionality.", Colors.YELLOW)
        print_colored("   You can retry installation or install missing packages manually.\n", Colors.YELLOW)
    else:
        print_colored("✅ All packages installed successfully!", Colors.GREEN)
        print_colored("   You can now run the Content Analysis API.\n", Colors.GREEN)

    return success_count == total_count

if __name__ == "__main__":
    try:
        success = main()
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print_colored("\n\n⚠️  Installation interrupted by user.", Colors.YELLOW)
        sys.exit(1)
    except Exception as e:
        print_colored(f"\n\n✗ Unexpected error: {e}", Colors.RED)
        import traceback
        traceback.print_exc()
        sys.exit(1)
