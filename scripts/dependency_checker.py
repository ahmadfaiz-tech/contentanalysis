#!/usr/bin/env python3
"""
Lightweight dependency checker that runs on startup.
Only checks if critical dependencies are installed, doesn't auto-install.
"""

import importlib.util
import sys

class DependencyChecker:
    """Check if required Python packages are installed"""

    CRITICAL_PACKAGES = {
        'torch': 'PyTorch',
        'transformers': 'Transformers',
        'numpy': 'NumPy',
    }

    OPTIONAL_PACKAGES = {
        'cv2': 'OpenCV',
        'PIL': 'Pillow',
        'librosa': 'Librosa',
        'whisper': 'Whisper',
        'easyocr': 'EasyOCR',
        'moviepy': 'MoviePy',
        'nltk': 'NLTK',
        'spacy': 'spaCy',
        'vaderSentiment': 'VADER Sentiment',
    }

    @staticmethod
    def check_module(module_name):
        """Check if a module is installed"""
        try:
            spec = importlib.util.find_spec(module_name)
            return spec is not None
        except (ImportError, ModuleNotFoundError, ValueError):
            return False

    @classmethod
    def check_all(cls):
        """
        Check all dependencies and return status
        Returns: (all_critical_ok, missing_critical, missing_optional)
        """
        missing_critical = []
        missing_optional = []

        # Check critical packages
        for module, name in cls.CRITICAL_PACKAGES.items():
            if not cls.check_module(module):
                missing_critical.append((module, name))

        # Check optional packages
        for module, name in cls.OPTIONAL_PACKAGES.items():
            if not cls.check_module(module):
                missing_optional.append((module, name))

        all_critical_ok = len(missing_critical) == 0

        return all_critical_ok, missing_critical, missing_optional

    @classmethod
    def print_status(cls):
        """Print dependency status to console"""
        all_ok, missing_critical, missing_optional = cls.check_all()

        if not all_ok:
            print("\n" + "="*80)
            print("⚠️  MISSING CRITICAL DEPENDENCIES")
            print("="*80)
            for module, name in missing_critical:
                print(f"  ✗ {name} ({module})")
            print("\nTo install missing dependencies, run:")
            print(f"  {sys.executable} scripts/auto_install_dependencies.py")
            print("="*80 + "\n")
            return False

        if missing_optional:
            print("\n" + "="*80)
            print("ℹ️  Optional packages not installed (some features may be limited)")
            print("="*80)
            for module, name in missing_optional[:5]:  # Show max 5
                print(f"  • {name} ({module})")
            if len(missing_optional) > 5:
                print(f"  ... and {len(missing_optional) - 5} more")
            print("\nTo install all packages, run:")
            print(f"  {sys.executable} scripts/auto_install_dependencies.py")
            print("="*80 + "\n")

        return True

def check_dependencies_quick():
    """Quick check - returns True if all critical dependencies are OK"""
    all_ok, _, _ = DependencyChecker.check_all()
    return all_ok

if __name__ == "__main__":
    # When run directly, print full status and exit with appropriate code
    all_ok = DependencyChecker.print_status()
    sys.exit(0 if all_ok else 1)
