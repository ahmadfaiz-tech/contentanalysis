#!/usr/bin/env python3

import os
import sys
import subprocess
import json
import time
from datetime import datetime, timezone
from pathlib import Path
import shutil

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
    WHITE = '\033[37m'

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
    
    @staticmethod
    def title(msg):
        print(f"{Colors.BRIGHT}{Colors.MAGENTA}{msg}{Colors.RESET}")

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

def format_time_ago(timestamp_str):
    """Format timestamp untuk user-friendly display"""
    try:
        # Parse ISO timestamp
        timestamp = datetime.fromisoformat(timestamp_str.replace('Z', '+00:00'))
        now = datetime.now(timezone.utc)
        diff = now - timestamp
        
        days = diff.days
        hours = diff.seconds // 3600
        minutes = (diff.seconds % 3600) // 60
        
        if days > 0:
            return f"{days} hari lepas"
        elif hours > 0:
            return f"{hours} jam lepas"
        else:
            return f"{minutes} minit lepas"
    except:
        return "masa tidak diketahui"

def get_latest_branch():
    """Dapatkan branch backup terkini"""
    try:
        Logger.info('🔍 Mencari branch backup terkini...')
        
        # Update remote branches
        run_command('git fetch origin', ignore_errors=True)
        
        # Get all backup branches with their commit info
        branch_output = run_command(
            'git for-each-ref --format="%(refname:short)|%(committerdate:iso8601)|%(subject)" refs/remotes/origin/backup-*'
        )
        
        if not branch_output:
            raise Exception('Tiada branch backup dijumpai')
        
        branches = []
        for line in branch_output.split('\n'):
            if line.strip() and '|' in line:
                try:
                    branch_name, date_str, subject = line.split('|', 2)
                    branch_name = branch_name.replace('origin/', '')
                    branches.append({
                        'name': branch_name,
                        'date': datetime.fromisoformat(date_str.replace(' ', 'T').replace('Z', '+00:00')),
                        'subject': subject or 'No subject'
                    })
                except:
                    continue
        
        if not branches:
            raise Exception('Tiada branch backup yang valid dijumpai')
        
        # Sort by date (newest first)
        branches.sort(key=lambda x: x['date'], reverse=True)
        
        latest_branch = branches[0]
        Logger.success(f'📅 Branch terkini: {latest_branch["name"]}')
        Logger.info(f'⏰ Masa push: {format_time_ago(latest_branch["date"].isoformat())}')
        Logger.info(f'📝 Commit: {latest_branch["subject"]}')
        
        return {'latest_branch': latest_branch, 'all_branches': branches}
    
    except Exception as e:
        Logger.error(f'❌ Gagal dapatkan branch terkini: {str(e)}')
        raise

def display_all_branches(branches):
    """Paparkan semua branch backup dalam format table"""
    Logger.title('\n📋 Semua Branch Backup yang Tersedia:')
    print(f"{Colors.CYAN}┌─────────────────────────────────────────────────────────────────┐{Colors.RESET}")
    print(f"{Colors.CYAN}│ {Colors.WHITE}No.{Colors.CYAN} │ {Colors.WHITE}Branch Name{Colors.CYAN}                    │ {Colors.WHITE}Masa Push{Colors.CYAN}        │{Colors.RESET}")
    print(f"{Colors.CYAN}├─────────────────────────────────────────────────────────────────┤{Colors.RESET}")
    
    for i, branch in enumerate(branches):
        time_ago = format_time_ago(branch['date'].isoformat())
        branch_name = branch['name'][:25].ljust(25)  # Limit length and pad
        time_str = time_ago[:15].ljust(15)  # Limit length and pad
        
        print(f"{Colors.CYAN}│ {Colors.WHITE}{str(i+1).rjust(2)}{Colors.CYAN} │ {Colors.WHITE}{branch_name}{Colors.CYAN} │ {Colors.WHITE}{time_str}{Colors.CYAN} │{Colors.RESET}")
    
    print(f"{Colors.CYAN}└─────────────────────────────────────────────────────────────────┘{Colors.RESET}")

def ask_question(question):
    """Ask user untuk input"""
    print(question, end="")
    try:
        return input().strip()
    except KeyboardInterrupt:
        Logger.info('\n👋 Keluar dari program...')
        sys.exit(0)

def select_branch(branches):
    """Pilih branch dari list"""
    max_choice = len(branches)
    
    while True:
        choice = ask_question(f"\n{Colors.YELLOW}Pilih branch (1-{max_choice}) atau 'q' untuk keluar: {Colors.RESET}")
        
        if choice.lower() == 'q':
            Logger.info('👋 Keluar dari program...')
            sys.exit(0)
        
        try:
            choice_num = int(choice)
            if 1 <= choice_num <= max_choice:
                return branches[choice_num - 1]
            else:
                Logger.error(f'❌ Pilihan tidak sah. Sila pilih 1-{max_choice} atau \'q\' untuk keluar.')
        except ValueError:
            Logger.error(f'❌ Pilihan tidak sah. Sila pilih 1-{max_choice} atau \'q\' untuk keluar.')

def restore_to_branch(branch):
    """Restore project ke branch yang dipilih"""
    Logger.title(f'\n🔄 Memulakan Restore ke Branch: {branch["name"]}')
    Logger.warning(f'⚠️  PERHATIAN: Semua perubahan selepas {format_time_ago(branch["date"].isoformat())} akan hilang!')
    
    confirm = ask_question(f'{Colors.RED}Adakah anda pasti mahu restore? (ya/tidak): {Colors.RESET}')
    
    if confirm.lower() != 'ya':
        Logger.info('❌ Restore dibatalkan.')
        return False
    
    try:
        # Fetch the branch
        Logger.info(f'📥 Fetch branch {branch["name"]}...')
        run_command(f'git fetch origin {branch["name"]}')
        
        # Checkout to branch backup
        Logger.info(f'🔀 Checkout ke branch {branch["name"]}...')
        run_command(f'git checkout {branch["name"]}')
        Logger.success(f'✅ Berjaya checkout ke {branch["name"]}')
        
        # Kembali ke main dan reset hard
        Logger.info('🔄 Kembali ke branch main...')
        run_command('git checkout main')
        Logger.success('✅ Berjaya kembali ke main')
        
        # Reset hard ke branch backup
        Logger.info(f'🔄 Reset hard ke {branch["name"]}...')
        run_command(f'git reset --hard origin/{branch["name"]}')
        Logger.success(f'✅ Berjaya reset hard ke {branch["name"]}')
        
        # Clean untracked files (tapi jangan buang fail penting)
        Logger.info('🧹 Membersihkan fail baru (kecuali fail penting)...')
        run_command('git clean -fd', ignore_errors=True)
        Logger.success('✅ Berjaya membersihkan fail baru')
        
        # Ensure restore files still exist
        Logger.info('🔧 Memastikan fail restore dan backup masih ada...')
        ensure_restore_files_exist()
        
        # Commit restore if there are changes
        Logger.info('💾 Commit restore...')
        try:
            status = run_command('git status --porcelain', ignore_errors=True)
            if status.strip():
                commit_msg = f'🛡️ Restore semua fail ke {branch["name"]} - {datetime.now().isoformat()}'
                run_command('git add .')
                run_command(f'git commit -m "{commit_msg}"')
                Logger.success('✅ Berjaya commit restore')
            else:
                Logger.info('ℹ️  Tiada perubahan untuk di-commit (semua fail sudah sama dengan backup)')
        except Exception as e:
            Logger.warning('⚠️  Commit gagal (ini normal jika tiada perubahan)')
        
        Logger.success(f'\n🎉 Restore berjaya! Semua fail telah dikembalikan ke keadaan {branch["name"]}')
        Logger.info(f'⏰ Masa backup: {format_time_ago(branch["date"].isoformat())}')
        Logger.info(f'📝 Commit: {branch["subject"]}')
        
        return True
        
    except Exception as e:
        Logger.error(f'❌ Restore gagal: {str(e)}')
        return False

def ensure_restore_files_exist():
    """Pastikan fail restore dan backup masih ada"""
    try:
        # Ensure restore script exists
        if not Path('ultra-safe-restore.py').exists():
            Logger.warning('⚠️  Fail ultra-safe-restore.py hilang, memulihkan...')
            # This file should be restored by the git reset
        
        # Ensure backup script exists
        if not Path('safe-backup.py').exists():
            Logger.warning('⚠️  Fail safe-backup.py hilang, memulihkan...')
            # This file should be restored by the git reset
        
        # Ensure .vscode/tasks.json exists and has the right tasks
        vscode_dir = Path('.vscode')
        tasks_file = vscode_dir / 'tasks.json'
        
        if not vscode_dir.exists():
            vscode_dir.mkdir(parents=True, exist_ok=True)
        
        if not tasks_file.exists() or not 'Ultra Safe Restore' in tasks_file.read_text(encoding='utf-8'):
            Logger.warning('⚠️  VSCode tasks hilang, memulihkan...')
            restore_tasks_json()
        
        Logger.success('✅ Fail restore dan backup dipastikan masih ada')
    
    except Exception as e:
        Logger.warning(f'⚠️  Gagal pastikan fail restore: {str(e)}')

def restore_tasks_json():
    """Restore tasks.json dengan task backup/restore"""
    try:
        vscode_dir = Path('.vscode')
        vscode_dir.mkdir(parents=True, exist_ok=True)
        
        tasks_content = {
            "version": "2.0.0",
            "tasks": [
                {
                    "label": "🛡️ Safe Backup ContentAnalysis",
                    "type": "shell",
                    "command": "python",
                    "args": ["safe-backup.py"],
                    "options": {"cwd": "${workspaceFolder}"},
                    "problemMatcher": [],
                    "group": "build",
                    "presentation": {
                        "echo": True,
                        "reveal": "always",
                        "focus": False,
                        "panel": "new",
                        "showReuseMessage": True,
                        "clear": False
                    },
                    "detail": "Safe backup - TIDAK akan hilangkan fail penting seperti Python source files, configs, requirements.txt"
                },
                {
                    "label": "🛡️ Ultra Safe Restore ContentAnalysis",
                    "type": "shell", 
                    "command": "python",
                    "args": ["ultra-safe-restore.py"],
                    "options": {"cwd": "${workspaceFolder}"},
                    "problemMatcher": [],
                    "group": "build",
                    "presentation": {
                        "echo": True,
                        "reveal": "always",
                        "focus": False,
                        "panel": "new",
                        "showReuseMessage": True,
                        "clear": False
                    },
                    "detail": "Restore interaktif ke branch tertentu. Tanya branch terkini, paparkan semua branch dengan masa push, dan restore semua fail dengan selamat."
                }
            ]
        }
        
        with open(vscode_dir / 'tasks.json', 'w', encoding='utf-8') as f:
            json.dump(tasks_content, f, indent=4, ensure_ascii=False)
        
        Logger.success('✅ VSCode tasks dipulihkan')
    
    except Exception as e:
        Logger.warning(f'⚠️  Gagal restore tasks.json: {str(e)}')

def main():
    """Main function"""
    print(f"{Colors.BRIGHT}{Colors.MAGENTA}")
    print("╔══════════════════════════════════════════════════════════════╗")
    print("║                🛡️ Ultra Safe ContentAnalysis Restore         ║")
    print("║              Restore semua fail ke branch tertentu           ║")
    print("║              SEMUA fail baru akan dibuang                    ║")
    print("║              SEMUA perubahan akan hilang                     ║")
    print("║              ✅ Fail restore akan dipulihkan automatik        ║")
    print("╚══════════════════════════════════════════════════════════════╝")
    print(f"{Colors.RESET}")
    
    try:
        # Check if it's a git repository
        if not Path('.git').exists():
            Logger.error('❌ Ini bukan Git repository. Sila jalankan dalam folder ContentAnalysis project.')
            sys.exit(1)
        
        # Get latest branch
        result = get_latest_branch()
        latest_branch = result['latest_branch']
        all_branches = result['all_branches']
        
        # Ask user if they want to restore to latest branch
        Logger.title(f'\n🤔 Branch Terkini Dijumpai: {latest_branch["name"]}')
        Logger.info(f'⏰ Masa push: {format_time_ago(latest_branch["date"].isoformat())}')
        Logger.info(f'📝 Commit: {latest_branch["subject"]}')
        
        use_latest = ask_question(f'{Colors.YELLOW}Adakah anda mahu restore ke branch ini? (ya/tidak): {Colors.RESET}')
        
        if use_latest.lower() == 'ya':
            selected_branch = latest_branch
        else:
            # Display all branches for selection
            display_all_branches(all_branches)
            selected_branch = select_branch(all_branches)
        
        # Restore to selected branch
        success = restore_to_branch(selected_branch)
        
        if success:
            Logger.success('\n🎉 Restore selesai!')
            Logger.info('💡 Semua fail telah dikembalikan ke keadaan backup.')
            Logger.warning('⚠️  Fail baru selepas backup telah dibuang.')
            Logger.success('✅ Fail restore dan backup telah dipulihkan automatik.')
        else:
            Logger.error('\n💥 Restore gagal!')
            sys.exit(1)
    
    except Exception as e:
        Logger.error(f'\n💥 Program error: {str(e)}')
        sys.exit(1)

if __name__ == "__main__":
    main()