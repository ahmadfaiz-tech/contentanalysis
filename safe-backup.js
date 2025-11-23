#!/usr/bin/env node

const { exec, execSync } = require('child_process');
const fs = require('fs');
const path = require('path');
const readline = require('readline');

// Konfigurasi warna untuk output
const colors = {
    reset: '\x1b[0m',
    bright: '\x1b[1m',
    red: '\x1b[31m',
    green: '\x1b[32m',
    yellow: '\x1b[33m',
    blue: '\x1b[34m',
    magenta: '\x1b[35m',
    cyan: '\x1b[36m'
};

const log = {
    info: (msg) => console.log(`${colors.blue}ℹ️  ${msg}${colors.reset}`),
    success: (msg) => console.log(`${colors.green}✅ ${msg}${colors.reset}`),
    warning: (msg) => console.log(`${colors.yellow}⚠️  ${msg}${colors.reset}`),
    error: (msg) => console.log(`${colors.red}❌ ${msg}${colors.reset}`),
    debug: (msg) => console.log(`${colors.cyan}🔍 ${msg}${colors.reset}`)
};

// Konfigurasi
const GITHUB_REPO = 'https://github.com/ahmadfaiz-tech/contentanalysis.git';
const BACKUP_BRANCH = 'backup-' + new Date().toISOString().slice(0, 19).replace(/[-:]/g, '').replace('T', '-');

// Fungsi untuk menjalankan command
function runCommand(command, options = {}) {
    return new Promise((resolve, reject) => {
        // Handle Windows stderr redirect
        const isWindows = process.platform === 'win32';
        let finalCommand = command;

        // Replace 2>nul with proper Windows/Unix redirect
        if (isWindows) {
            finalCommand = command.replace(/2>nul/g, '2>NUL');
        } else {
            finalCommand = command.replace(/2>nul/g, '2>/dev/null');
        }

        exec(finalCommand, {
            ...options,
            shell: isWindows ? 'cmd.exe' : '/bin/sh',
            windowsHide: true
        }, (error, stdout, stderr) => {
            if (error && !options.ignoreErrors) {
                reject({ error, stderr });
            } else {
                resolve(stdout || '');
            }
        });
    });
}

// Fungsi untuk detect Git ownership issue
async function detectOwnershipIssue() {
    try {
        // Try to run a simple git command
        await runCommand('git status');
        return false; // No ownership issue
    } catch (error) {
        const errorMsg = error.stderr || error.error?.message || '';
        if (errorMsg.includes('dubious ownership') || errorMsg.includes('detected dubious ownership')) {
            return true; // Ownership issue detected
        }
        return false;
    }
}

// Fungsi untuk auto-fix Git ownership issue
async function fixOwnershipIssue() {
    log.info('🔧 Fixing Git ownership issue...');

    try {
        const currentDir = process.cwd().replace(/\\/g, '/');

        // Add safe directory to global Git config
        await runCommand(`git config --global --add safe.directory "${currentDir}"`);
        log.success('✅ Git ownership issue fixed');

        // Verify fix worked
        await runCommand('git status');
        log.success('✅ Git is now working correctly');
        return true;
    } catch (error) {
        log.warning('⚠️  Auto-fix failed, will try clean restart');
        return false;
    }
}

// Fungsi untuk clean restart Git repository
async function cleanRestartGit() {
    log.warning('🔄 Performing clean Git restart...');

    try {
        // Remove old .git folder
        const gitPath = path.join(process.cwd(), '.git');
        if (fs.existsSync(gitPath)) {
            log.info('🗑️  Removing old .git folder...');
            fs.rmSync(gitPath, { recursive: true, force: true });
            log.success('✅ Old .git folder removed');
        }

        // Initialize fresh Git repository
        log.info('📁 Initializing fresh Git repository...');
        await runCommand('git init');
        log.success('✅ Fresh Git repository created');

        return true;
    } catch (error) {
        log.error(`❌ Clean restart failed: ${error.stderr || error.error.message}`);
        throw error;
    }
}

// Fungsi untuk setup Git repository
async function setupGit() {
    log.info('🔧 Setup Git repository...');

    try {
        // Check if .git exists
        const gitExists = fs.existsSync('.git');

        if (gitExists) {
            // Check for ownership issues
            log.info('🔍 Checking Git ownership...');
            const hasOwnershipIssue = await detectOwnershipIssue();

            if (hasOwnershipIssue) {
                log.warning('⚠️  Git ownership issue detected (common after laptop format)');

                // Try to auto-fix
                const fixed = await fixOwnershipIssue();

                if (!fixed) {
                    // Auto-fix failed, do clean restart
                    log.warning('⚠️  Auto-fix failed, performing clean restart...');
                    await cleanRestartGit();
                }
            } else {
                log.success('✅ Git ownership is OK');
            }
        } else {
            // Initialize fresh Git repository
            log.info('📁 Initializing Git repository...');
            await runCommand('git init');
            log.success('✅ Git repository initialized');
        }

        // Configure Git untuk Windows
        log.info('⚙️  Configuring Git settings...');
        await runCommand('git config core.longpaths true');
        await runCommand('git config core.autocrlf true');
        await runCommand('git config core.safecrlf false');

        // Setup remote origin
        try {
            const output = await runCommand('git remote -v');
            if (!output.includes('origin')) {
                await runCommand(`git remote add origin ${GITHUB_REPO}`);
                log.success('✅ Remote origin added');
            } else {
                await runCommand(`git remote set-url origin ${GITHUB_REPO}`);
                log.success('✅ Remote origin updated');
            }
        } catch (error) {
            await runCommand(`git remote add origin ${GITHUB_REPO}`);
            log.success('✅ Remote origin added');
        }

        log.success('✅ Git setup completed');
    } catch (error) {
        log.error(`❌ Git setup failed: ${error.stderr || error.error.message}`);
        throw error;
    }
}

// Fungsi untuk create .gitignore yang selamat untuk Python/AI project
function createSafeGitignore() {
    const gitignoreContent = `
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
models/temp/
models/*.pkl
models/*.joblib
models/*.h5
models/*.hdf5
models/*.model
models/*.weights
models/*.bin
models/*.pt
models/*.pth
# Keep model config files
!models/*.json
!models/*.yaml
!models/*.yml
!models/*.txt
!models/*.md

# Rust specific
rust-api/target/
rust-api/Cargo.lock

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
`;

    fs.writeFileSync('.gitignore', gitignoreContent);
    log.success('✅ Created safe .gitignore for ContentAnalysis project');
}

// Fungsi untuk backup current state dengan selamat untuk Python project
async function backupCurrentStateSafely() {
    log.info('📦 Creating safe backup of ContentAnalysis project...');
    
    try {
        // Create safe .gitignore
        createSafeGitignore();

        // Remove ONLY unwanted files from tracking
        log.info('🧹 Cleaning ONLY unwanted files...');
        const unwantedPatterns = [
            '__pycache__',
            '*.pyc',
            '*.pyo',
            'logs/',
            'temp/',
            'tmp/',
            'models/cache/',
            '*.log'
        ];
        
        for (const pattern of unwantedPatterns) {
            try {
                await runCommand(`git rm -r --cached "${pattern}" 2>nul || echo "Pattern not found"`, { ignoreErrors: true });
            } catch (error) {
                // Ignore errors for non-existent patterns
            }
        }

        // Add ALL project files safely
        log.info('📁 Adding ALL ContentAnalysis project files safely...');
        
        // Important Python project files to include
        const importantFiles = [
            '*.py',           // Python source files
            '*.md',           // Documentation
            '*.txt',          // requirements.txt, README.txt
            '*.json',         // Config files, package.json
            '*.yaml',         // YAML configs
            '*.yml',          // YAML files
            '*.sql',          // Database schema
            '*.sh',           // Shell scripts
            '*.bat',          // Batch files
            '*.js',           // JavaScript files (backup scripts)
            'requirements.txt', // Python dependencies
            'setup.py',       // Setup script
            'Dockerfile',     // Docker files
            'docker-compose.yml', // docker-compose
            '.gitignore',     // Include gitignore
        ];

        // Important directories to include (with size check)
        const importantDirs = [
            '.vscode/',       // VSCode tasks and settings (exclude large settings)
            'config/',        // Config directory
            'src/',           // Source directory
            'tests/',         // Tests directory
            'examples/',      // Examples directory
            'docs/',          // Documentation directory
            'rust-api/src/',  // Rust source code
            'rust-api/Cargo.toml', // Rust manifest
            'rust-api/scripts/', // Rust scripts
        ];

        // Add file patterns first
        for (const filePattern of importantFiles) {
            try {
                if (fs.existsSync(filePattern.replace('*', '').replace('/', '')) || filePattern.includes('*')) {
                    await runCommand(`git add "${filePattern}"`, { ignoreErrors: true });
                    log.debug(`✅ Added: ${filePattern}`);
                }
            } catch (error) {
                log.warning(`⚠️  Could not add ${filePattern}: ${error.stderr || error.error.message}`);
            }
        }

        // Add directories with size check
        for (const dirPattern of importantDirs) {
            try {
                const dirPath = dirPattern.replace('/', '');
                if (fs.existsSync(dirPath)) {
                    // Check if directory is too large (more than 1000 files)
                    try {
                        const fileCount = await runCommand(`find "${dirPath}" -type f | wc -l`, { ignoreErrors: true });
                        const count = parseInt(fileCount.trim()) || 0;
                        
                        if (count > 1000) {
                            log.warning(`⚠️  Skipping large directory ${dirPattern} (${count} files)`);
                            continue;
                        }
                        
                        await runCommand(`git add "${dirPattern}"`, { ignoreErrors: true });
                        log.debug(`✅ Added directory: ${dirPattern} (${count} files)`);
                    } catch (error) {
                        // If file count check fails, try to add anyway
                        await runCommand(`git add "${dirPattern}"`, { ignoreErrors: true });
                        log.debug(`✅ Added: ${dirPattern}`);
                    }
                }
            } catch (error) {
                log.warning(`⚠️  Could not add ${dirPattern}: ${error.stderr || error.error.message}`);
            }
        }

        // Check what will be committed
        const status = await runCommand('git status --porcelain');
        const files = status.split('\n').filter(line => line.trim());
        
        log.info(`📊 ${files.length} files ready for safe backup`);

        // Show important files that will be committed
        log.info('📋 Important files that will be backed up:');
        files.slice(0, 20).forEach(file => {
            if (file.includes('.py') || file.includes('.txt') || file.includes('.json') || file.includes('.yaml') || file.includes('.sql')) {
                log.success(`   ✅ ${file}`);
            } else {
                log.debug(`   📄 ${file}`);
            }
        });
        
        if (files.length > 20) {
            log.info(`   ... and ${files.length - 20} more files`);
        }

    } catch (error) {
        log.error(`❌ Failed to prepare safe backup: ${error.stderr || error.error.message}`);
        throw error;
    }
}

// Fungsi untuk dapatkan title dari command line arguments atau prompt
function getCommitTitle() {
    // Check jika title diberikan sebagai command line argument
    const args = process.argv.slice(2);
    if (args.length > 0) {
        const title = args.join(' ').trim();
        if (title) {
            log.success(`📝 Using command line title: "${title}"`);
            return Promise.resolve(title);
        }
    }
    
    // Always prompt for title if no command line argument
    return promptForTitle();
}

// Fungsi untuk prompt user untuk title
function promptForTitle() {
    return new Promise((resolve) => {
        const rl = readline.createInterface({
            input: process.stdin,
            output: process.stdout
        });

        console.log(`\n${colors.cyan}${colors.bright}📝 Masukkan title untuk commit message:${colors.reset}`);
        console.log(`${colors.yellow}Contoh: 'fix server crash', 'add video analysis', 'update database schema'${colors.reset}`);
        console.log(`${colors.blue}Title: ${colors.reset}`);
        
        rl.question('', (title) => {
            rl.close();
            if (title.trim()) {
                resolve(title.trim());
            } else {
                console.log(`${colors.yellow}⚠️  Title kosong, menggunakan default title...${colors.reset}`);
                resolve('Update ContentAnalysis project files');
            }
        });
    });
}

// Fungsi untuk commit dan push
async function commitAndPush() {
    // Get title dari command line atau prompt
    const customTitle = await getCommitTitle();
    const timestamp = new Date().toISOString();
    const commitMessage = `${customTitle} - ${timestamp}`;
    
    log.info(`💾 Committing current state dengan title: "${customTitle}"...`);
    
    try {
        // Check if there are changes to commit
        const status = await runCommand('git status --porcelain');
        if (!status || status.trim() === '') {
            log.warning('⚠️  No changes to commit');
            return;
        }
        
        // Commit current state
        await runCommand(`git commit -m "${commitMessage}"`);
        log.success('✅ Current state committed dengan title custom');

        // Create backup branch
        log.info(`🌿 Creating backup branch: ${BACKUP_BRANCH}`);
        try {
            await runCommand(`git checkout -b ${BACKUP_BRANCH}`);
            await runCommand(`git push origin ${BACKUP_BRANCH}`);
            log.success(`✅ Backup branch created: ${BACKUP_BRANCH}`);
        } catch (error) {
            log.warning(`⚠️  Could not create backup branch: ${error.stderr || error.error.message}`);
        }

        // Get default branch and push
        const defaultBranch = await getDefaultBranch();
        log.info(`🚀 Pushing to ${defaultBranch} branch...`);
        try {
            await runCommand(`git checkout ${defaultBranch}`);
            await runCommand(`git push origin ${defaultBranch}`);
            log.success(`✅ Successfully pushed to ${defaultBranch} branch`);
        } catch (error) {
            if (error.stderr && error.stderr.includes('non-fast-forward')) {
                log.warning(`⚠️  Using force push to ${defaultBranch}...`);
                await runCommand(`git push origin ${defaultBranch} --force`);
                log.success(`✅ Successfully force pushed to ${defaultBranch} branch`);
            } else {
                throw error;
            }
        }

    } catch (error) {
        log.error(`❌ Failed to commit/push: ${error.stderr || error.error.message}`);
        throw error;
    }
}

// Fungsi untuk dapatkan default branch
async function getDefaultBranch() {
    try {
        // Try to get current branch
        const currentBranch = await runCommand('git branch --show-current', { ignoreErrors: true });
        if (currentBranch.trim()) {
            return currentBranch.trim();
        }
        
        // Try to detect default branch from remote
        const remoteOutput = await runCommand('git remote show origin', { ignoreErrors: true });
        if (remoteOutput.includes('HEAD branch:')) {
            const lines = remoteOutput.split('\n');
            for (const line of lines) {
                if (line.includes('HEAD branch:')) {
                    return line.split('HEAD branch:')[1].trim();
                }
            }
        }
        
        // Check if main exists
        const branches = await runCommand('git branch -a', { ignoreErrors: true });
        if (branches.includes('main')) {
            return 'main';
        } else if (branches.includes('master')) {
            return 'master';
        }
        
        // Default fallback
        return 'main';
    } catch {
        return 'main';
    }
}

// Fungsi untuk cleanup
async function cleanup() {
    log.info('🧹 Cleaning up...');
    
    try {
        // Get current and default branch
        const currentBranch = await runCommand('git branch --show-current', { ignoreErrors: true });
        const defaultBranch = await getDefaultBranch();
        
        // Only switch if we're not already on default branch
        if (currentBranch.trim() !== defaultBranch) {
            try {
                await runCommand(`git checkout ${defaultBranch}`);
                log.success(`✅ Switched back to ${defaultBranch} branch`);
            } catch (error) {
                log.warning(`⚠️  Could not switch to ${defaultBranch}: ${error.stderr || error.error.message}`);
            }
        }
        
        // Delete local backup branch only if it exists and we're not on it
        try {
            if (currentBranch.trim() !== BACKUP_BRANCH) {
                await runCommand(`git branch -D ${BACKUP_BRANCH}`);
                log.success(`✅ Deleted local backup branch: ${BACKUP_BRANCH}`);
            } else {
                log.warning(`⚠️  Cannot delete current branch ${BACKUP_BRANCH}`);
            }
        } catch (error) {
            log.warning(`⚠️  Could not delete local backup branch: ${error.stderr || error.error.message}`);
        }
        
    } catch (error) {
        log.warning(`⚠️  Cleanup failed: ${error.stderr || error.error.message}`);
    }
}

// Fungsi utama
async function main() {
    console.log(`${colors.bright}${colors.magenta}
╔══════════════════════════════════════════════════════════════╗
║                🛡️ Safe ContentAnalysis Backup                ║
║              Backup project dengan selamat                   ║
║              TIDAK akan hilangkan fail penting              ║
╚══════════════════════════════════════════════════════════════╝
${colors.reset}`);

    // Show usage info if --help
    const args = process.argv.slice(2);
    if (args.includes('--help') || args.includes('-h')) {
        console.log(`\n${colors.cyan}📖 Usage:${colors.reset}`);
        console.log(`  ${colors.white}node safe-backup.js${colors.reset}                    - Use default title`);
        console.log(`  ${colors.white}node safe-backup.js "custom title"${colors.reset}     - Use custom title`);
        console.log(`  ${colors.white}node safe-backup.js --help${colors.reset}             - Show this help`);
        console.log(`\n${colors.yellow}💡 Tip: Untuk VSCode tasks, guna command line argument untuk avoid input issues.${colors.reset}`);
        return;
    }

    try {
        // Setup Git
        await setupGit();
        
        // Backup current state safely
        await backupCurrentStateSafely();
        
        // Commit and push
        await commitAndPush();
        
        // Cleanup
        await cleanup();
        
        log.success('\n🎉 Safe backup completed successfully!');
        log.info(`📁 Repository: ${GITHUB_REPO}`);
        log.info(`🌿 Backup branch: ${BACKUP_BRANCH}`);
        log.info(`⏰ Timestamp: ${new Date().toISOString()}`);
        log.info('💡 This backup contains ALL your important Python files');
        log.success('✅ Source code, configs, requirements.txt are SAFE');
        log.warning('⚠️  Only cache and log files are excluded');
        
    } catch (error) {
        log.error(`\n💥 Safe backup failed: ${error.stderr || error.error.message}`);
        process.exit(1);
    }
}

// Jalankan program
if (require.main === module) {
    main().catch(error => {
        log.error(`Program error: ${error.message}`);
        process.exit(1);
    });
}

module.exports = {
    setupGit,
    backupCurrentStateSafely,
    commitAndPush,
    cleanup
};