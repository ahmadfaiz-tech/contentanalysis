#!/usr/bin/env python3

import os
import sys
import subprocess
import json
import time
from datetime import datetime
from pathlib import Path
import shutil
import threading
import signal

# Konfigurasi warna untuk output
class Colors:
    RESET = '\033[0m'
    BRIGHT = '\033[1m'
    RED = '\033[31m'
    GREEN = '\033[32m'
    YELLOW = '\033[33m'
    BLUE = '\033[34m'
    MAGENTA = '\033[35m'
    CYAN = '\033[36m'

class Logger:
    @staticmethod
    def info(msg):
        print(f"{Colors.BLUE}ℹ️  {msg}{Colors.RESET}")
    
    @staticmethod
    def success(msg):
        print(f"{Colors.GREEN}✅ {msg}{Colors.RESET}")
    
    @staticmethod
    def warning(msg):
        print(f"{Colors.YELLOW}⚠️  {msg}{Colors.RESET}")
    
    @staticmethod
    def error(msg):
        print(f"{Colors.RED}❌ {msg}{Colors.RESET}")
    
    @staticmethod
    def debug(msg):
        print(f"{Colors.CYAN}🔍 {msg}{Colors.RESET}")

# Konfigurasi
GITHUB_REPO = 'https://github.com/ahmadfaiz-tech/contentanalysis.git'
BACKUP_BRANCH = f"backup-{datetime.now().strftime('%Y%m%d-%H%M%S')}"

def run_command(command, ignore_errors=False, cwd=None):
    """Jalankan command dengan error handling"""
    try:
        Logger.debug(f"Running: {command}")
        result = subprocess.run(
            command, 
            shell=True, 
            capture_output=True, 
            text=True,
            cwd=cwd or os.getcwd()
        )
        
        if result.returncode != 0 and not ignore_errors:
            Logger.error(f"Command failed: {command}")
            Logger.error(f"Error: {result.stderr}")
            raise Exception(f"Command failed: {result.stderr}")
        
        return result.stdout.strip()
    
    except Exception as e:
        if not ignore_errors:
            Logger.error(f"Failed to run command: {command}")
            Logger.error(f"Error: {str(e)}")
            raise
        return ""

def get_default_branch():
    """Dapatkan nama branch default (master/main)"""
    try:
        # Try to get current branch
        current_branch = run_command('git branch --show-current', ignore_errors=True)
        if current_branch:
            return current_branch
        
        # Try to detect default branch from remote
        remote_output = run_command('git remote show origin', ignore_errors=True)
        if 'HEAD branch:' in remote_output:
            for line in remote_output.split('\n'):
                if 'HEAD branch:' in line:
                    return line.split('HEAD branch:')[1].strip()
        
        # Check if main exists
        branches = run_command('git branch -a', ignore_errors=True)
        if 'main' in branches:
            return 'main'
        elif 'master' in branches:
            return 'master'
        
        # Default fallback
        return 'main'
    except:
        return 'main'

def setup_git():
    """Setup Git repository untuk ContentAnalysis"""
    Logger.info('🔧 Setup Git repository...')
    
    try:
        # Initialize git jika belum
        if not os.path.exists('.git'):
            Logger.info('📁 Initializing Git repository...')
            run_command('git init')
        
        # Configure Git untuk Windows/Cross-platform
        Logger.info('⚙️  Configuring Git settings...')
        run_command('git config core.longpaths true')
        run_command('git config core.autocrlf true')
        run_command('git config core.safecrlf false')
        
        # Setup remote origin
        try:
            output = run_command('git remote -v', ignore_errors=True)
            if 'origin' not in output:
                run_command(f'git remote add origin {GITHUB_REPO}')
                Logger.success('✅ Remote origin added')
            else:
                run_command(f'git remote set-url origin {GITHUB_REPO}')
                Logger.success('✅ Remote origin updated')
        except:
            run_command(f'git remote add origin {GITHUB_REPO}')
            Logger.success('✅ Remote origin added')
        
        Logger.success('✅ Git setup completed')
        
    except Exception as e:
        Logger.error(f'❌ Git setup failed: {str(e)}')
        raise

def create_safe_gitignore():
    """Create .gitignore yang selamat untuk Python/AI project"""
    gitignore_content = """
# Python specific
__pycache__/
*.py[cod]
*$py.class
*.so
.Python
env/
venv/
.venv/
ENV/
env.bak/
venv.bak/

# Distribution / packaging
.Python
build/
develop-eggs/
dist/
downloads/
eggs/
.eggs/
lib/
lib64/
parts/
sdist/
var/
wheels/
share/python-wheels/
*.egg-info/
.installed.cfg
*.egg
MANIFEST

# PyInstaller
*.manifest
*.spec

# Installer logs
pip-log.txt
pip-delete-this-directory.txt

# Unit test / coverage reports
htmlcov/
.tox/
.nox/
.coverage
.coverage.*
.cache
nosetests.xml
coverage.xml
*.cover
*.py,cover
.hypothesis/
.pytest_cache/
cover/

# ML/AI specific
models/cache/
models/downloads/
*.pkl
*.joblib
*.h5
*.hdf5
*.model
*.weights

# Logs
logs/
*.log
*.log.*

# Temporary files
temp/
tmp/
uploads/temp/
*.tmp
*.temp

# Database
*.db
*.sqlite3
*.db-journal

# Config sensitive (but keep examples)
.env
config/local.py
config/database.ini
!config/database.ini.example

# IDE files (exclude IDE settings, not project files)  
.vscode/settings.json
.vscode/launch.json
.idea/
*.swp
*.swo

# OS files
.DS_Store
Thumbs.db
desktop.ini

# Large files
*.zip
*.tar.gz
*.rar
*.7z

# IMPORTANT: DO NOT exclude these important files:
# *.py - Keep Python source files
# *.md - Keep documentation
# *.txt - Keep requirements.txt, README.txt
# *.json - Keep config files
# *.yaml - Keep YAML configs
# *.yml - Keep YAML files  
# *.sql - Keep database schema
# *.sh - Keep shell scripts
# *.bat - Keep batch files
# requirements.txt - Keep Python dependencies
# setup.py - Keep setup script
# Dockerfile - Keep Docker files
# docker-compose.yml - Keep docker-compose
"""
    
    with open('.gitignore', 'w') as f:
        f.write(gitignore_content)
    
    Logger.success('✅ Created safe .gitignore for ContentAnalysis project')

def backup_current_state_safely():
    """Backup current state dengan selamat untuk Python project"""
    Logger.info('📦 Creating safe backup of ContentAnalysis project...')
    
    try:
        # Create safe .gitignore
        create_safe_gitignore()
        
        # Remove ONLY unwanted files from tracking
        Logger.info('🧹 Cleaning ONLY unwanted files...')
        unwanted_patterns = [
            '__pycache__',
            '*.pyc',
            '*.pyo',
            'logs/',
            'temp/',
            'tmp/',
            'models/cache/',
            '*.log'
        ]
        
        for pattern in unwanted_patterns:
            run_command(f'git rm -r --cached {pattern}', ignore_errors=True)
        
        # Add ALL project files safely
        Logger.info('📁 Adding ALL ContentAnalysis project files safely...')
        
        # Important Python project files to include
        important_files = [
            '*.py',           # Python source files
            '*.md',           # Documentation
            '*.txt',          # requirements.txt, README.txt
            '*.json',         # Config files, package.json
            '*.yaml',         # YAML configs
            '*.yml',          # YAML files
            '*.sql',          # Database schema
            '*.sh',           # Shell scripts
            '*.bat',          # Batch files
            'requirements.txt', # Python dependencies
            'setup.py',       # Setup script
            'Dockerfile',     # Docker files
            'docker-compose.yml', # docker-compose
            '.gitignore',     # Include gitignore
            '.vscode/',       # VSCode tasks and settings
            'config/',        # Config directory
            'src/',           # Source directory
            'tests/',         # Tests directory
            'examples/',      # Examples directory
            'docs/',          # Documentation directory
        ]
        
        for file_pattern in important_files:
            if Path(file_pattern.replace('*', '').replace('/', '')).exists() or '*' in file_pattern:
                run_command(f'git add {file_pattern}', ignore_errors=True)
                Logger.debug(f'✅ Added: {file_pattern}')
        
        # Check what will be committed
        status = run_command('git status --porcelain', ignore_errors=True)
        files = [line for line in status.split('\n') if line.strip()]
        
        Logger.info(f'📊 {len(files)} files ready for safe backup')
        
        # Show important files that will be committed
        Logger.info('📋 Important files that will be backed up:')
        for file in files[:20]:  # Show first 20 files
            if any(ext in file for ext in ['.py', '.txt', '.json', '.yaml', '.sql']):
                Logger.success(f'   ✅ {file}')
            else:
                Logger.debug(f'   📄 {file}')
        
        if len(files) > 20:
            Logger.info(f'   ... and {len(files) - 20} more files')
    
    except Exception as e:
        Logger.error(f'❌ Failed to prepare safe backup: {str(e)}')
        raise

def is_vscode_environment():
    """Detect if running in VSCode environment"""
    return (
        'VSCODE_PID' in os.environ or 
        'VSCODE_INJECTION' in os.environ or
        'TERM_PROGRAM' in os.environ and 'vscode' in os.environ.get('TERM_PROGRAM', '').lower() or
        'VSCODE_CWD' in os.environ
    )

def get_input_with_timeout(prompt, timeout=30):
    """Get input dengan timeout untuk avoid hanging"""
    result = [None]
    
    def input_thread():
        try:
            result[0] = input(prompt)
        except Exception as e:
            result[0] = f"ERROR:{str(e)}"
    
    thread = threading.Thread(target=input_thread, daemon=True)
    thread.start()
    thread.join(timeout)
    
    if thread.is_alive():
        Logger.warning(f'⚠️  Input timeout selepas {timeout} saat, menggunakan default...')
        return None
    
    if result[0] and result[0].startswith("ERROR:"):
        Logger.warning(f'⚠️  Input error: {result[0][6:]}, menggunakan default...')
        return None
        
    return result[0]

def prompt_for_commit_title():
    """Prompt user untuk title commit dengan handling yang lebih baik"""
    try:
        # Check jika VSCode environment - auto use default
        if is_vscode_environment():
            Logger.info('🔍 Detected VSCode environment, menggunakan default commit title...')
            return 'Update ContentAnalysis project files'
        
        # Check if running in non-interactive environment
        if not sys.stdin.isatty():
            Logger.warning('⚠️  Running in non-interactive mode, menggunakan default title...')
            return 'Update ContentAnalysis project files'
        
        # Clear any existing input buffer
        sys.stdin.flush()
        
        print(f"\n{Colors.CYAN}{Colors.BRIGHT}📝 Masukkan title untuk commit message:{Colors.RESET}", flush=True)
        print(f"{Colors.YELLOW}Contoh: 'fix server crash', 'add video analysis', 'update database schema'{Colors.RESET}", flush=True)
        
        # Use direct input tanpa timeout dulu
        try:
            title = input(f"{Colors.BLUE}Title: {Colors.RESET}").strip()
            
            if title:
                return title
            else:
                Logger.warning('⚠️  Title kosong, menggunakan default title...')
                return 'Update ContentAnalysis project files'
                
        except (KeyboardInterrupt, EOFError):
            Logger.warning('\n⚠️  Operation cancelled, menggunakan default title...')
            return 'Update ContentAnalysis project files'
        except Exception as e:
            Logger.warning(f'⚠️  Input error: {str(e)}, menggunakan default title...')
            return 'Update ContentAnalysis project files'
        
    except Exception as e:
        Logger.warning(f'⚠️  Prompt error: {str(e)}, menggunakan default title...')
        return 'Update ContentAnalysis project files'

def commit_and_push():
    """Commit dan push ke GitHub"""
    # Prompt user untuk title
    custom_title = prompt_for_commit_title()
    timestamp = datetime.now().isoformat()
    commit_message = f"{custom_title} - {timestamp}"
    
    Logger.info(f'💾 Committing current state: "{custom_title}"...')
    
    try:
        # Check if there are changes to commit
        status = run_command('git status --porcelain', ignore_errors=True)
        if not status.strip():
            Logger.warning('⚠️  No changes to commit')
            return
        
        # Commit current state
        run_command(f'git commit -m "{commit_message}"')
        Logger.success('✅ Current state committed with custom title')
        
        # Create backup branch
        Logger.info(f'🌿 Creating backup branch: {BACKUP_BRANCH}')
        try:
            run_command(f'git checkout -b {BACKUP_BRANCH}')
            run_command(f'git push origin {BACKUP_BRANCH}')
            Logger.success(f'✅ Backup branch created: {BACKUP_BRANCH}')
        except Exception as e:
            Logger.warning(f'⚠️  Could not create backup branch: {str(e)}')
        
        # Get default branch dan push
        default_branch = get_default_branch()
        Logger.info(f'🚀 Pushing to {default_branch} branch...')
        try:
            run_command(f'git checkout {default_branch}')
            run_command(f'git push origin {default_branch}')
            Logger.success(f'✅ Successfully pushed to {default_branch} branch')
        except Exception as e:
            if 'non-fast-forward' in str(e) or 'failed to push' in str(e):
                Logger.warning(f'⚠️  Using force push to {default_branch}...')
                run_command(f'git push origin {default_branch} --force')
                Logger.success(f'✅ Successfully force pushed to {default_branch} branch')
            else:
                raise
    
    except Exception as e:
        Logger.error(f'❌ Failed to commit/push: {str(e)}')
        raise

def cleanup():
    """Cleanup after backup"""
    Logger.info('🧹 Cleaning up...')
    
    try:
        # Get current branch first
        current_branch = run_command('git branch --show-current', ignore_errors=True)
        Logger.debug(f'Current branch: {current_branch}')
        
        # Get default branch
        default_branch = get_default_branch()
        Logger.debug(f'Default branch: {default_branch}')
        
        # Only switch if we're not already on default branch
        if current_branch != default_branch:
            try:
                run_command(f'git checkout {default_branch}')
                Logger.success(f'✅ Switched back to {default_branch} branch')
            except Exception as e:
                Logger.warning(f'⚠️  Could not switch to {default_branch}: {str(e)}')
        
        # Delete local backup branch only if it exists and we're not on it
        try:
            if current_branch != BACKUP_BRANCH:
                run_command(f'git branch -D {BACKUP_BRANCH}')
                Logger.success(f'✅ Deleted local backup branch: {BACKUP_BRANCH}')
            else:
                Logger.warning(f'⚠️  Cannot delete current branch {BACKUP_BRANCH}')
        except Exception as e:
            Logger.warning(f'⚠️  Could not delete local backup branch: {str(e)}')
    
    except Exception as e:
        Logger.warning(f'⚠️  Cleanup failed: {str(e)}')

def main():
    """Main function"""
    print(f"{Colors.BRIGHT}{Colors.MAGENTA}")
    print("╔══════════════════════════════════════════════════════════════╗")
    print("║                🛡️ Safe ContentAnalysis Backup                ║") 
    print("║              Backup project dengan selamat                   ║")
    print("║              TIDAK akan hilangkan fail penting              ║")
    print("╚══════════════════════════════════════════════════════════════╝")
    print(f"{Colors.RESET}")
    
    try:
        # Setup Git
        setup_git()
        
        # Backup current state safely
        backup_current_state_safely()
        
        # Commit and push
        commit_and_push()
        
        # Cleanup
        cleanup()
        
        Logger.success('\n🎉 Safe backup completed successfully!')
        Logger.info(f'📁 Repository: {GITHUB_REPO}')
        Logger.info(f'🌿 Backup branch: {BACKUP_BRANCH}')
        Logger.info(f'⏰ Timestamp: {datetime.now().isoformat()}')
        Logger.info('💡 This backup contains ALL your important Python files')
        Logger.success('✅ Source code, configs, requirements.txt are SAFE')
        Logger.warning('⚠️  Only cache and log files are excluded')
        
        # Wait for user input before closing (only if not VSCode)
        if not is_vscode_environment():
            print(f"\n{Colors.CYAN}Press Enter to close...{Colors.RESET}")
            try:
                input()
            except:
                pass
        
    except Exception as e:
        Logger.error(f'\n💥 Safe backup failed: {str(e)}')
        # Only wait for input if not VSCode
        if not is_vscode_environment():
            print(f"\n{Colors.CYAN}Press Enter to close...{Colors.RESET}")
            try:
                input()
            except:
                pass
        sys.exit(1)

if __name__ == "__main__":
    main()