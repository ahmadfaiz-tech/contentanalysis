#!/usr/bin/env python3
"""
Rust Backend Test Client
========================
Interactive test client untuk Rust Content Analysis API
dengan arrow key navigation dan clean interface.

Target: Rust backend on port 8089
Author: Content Analysis Team  
Date: 2025
"""

import requests
import json
import os
import sys
import time
from pathlib import Path
from typing import Dict, Any, Optional, List, Tuple

# Configuration
API_BASE_URL = "http://localhost:8089"
ENDPOINTS = {
    "image": f"{API_BASE_URL}/api/v1/analyze/image",
    "video": f"{API_BASE_URL}/api/v1/analyze/video", 
    "audio": f"{API_BASE_URL}/api/v1/analyze/audio"
}

def clear_screen():
    """Clear screen cross-platform"""
    os.system('cls' if os.name == 'nt' else 'clear')

def get_key():
    """Get single keypress - cross platform"""
    try:
        if os.name == 'nt':  # Windows
            import msvcrt
            key = msvcrt.getch()
            if key == b'\xe0':  # Arrow key prefix on Windows
                key = msvcrt.getch()
                if key == b'H':  # Up arrow
                    return 'up'
                elif key == b'P':  # Down arrow
                    return 'down'
            elif key == b'\r':  # Enter
                return 'enter'
            elif key in [b'q', b'Q', b'\x1b']:  # Q or Escape
                return 'quit'
            return key.decode('utf-8', errors='ignore')
        else:
            # Linux/Mac
            import termios, tty
            fd = sys.stdin.fileno()
            old_settings = termios.tcgetattr(fd)
            try:
                tty.cbreak(fd)
                key = sys.stdin.read(1)
                if key == '\x1b':  # Escape sequence
                    key += sys.stdin.read(2)
                    if key == '\x1b[A':  # Up arrow
                        return 'up'
                    elif key == '\x1b[B':  # Down arrow
                        return 'down'
                elif key == '\n' or key == '\r':  # Enter
                    return 'enter'
                elif key in ['q', 'Q']:  # Quit
                    return 'quit'
                return key
            finally:
                termios.tcsetattr(fd, termios.TCSADRAIN, old_settings)
    except:
        # Ultimate fallback
        return input().strip()

def discover_sample_files() -> List[Tuple[Path, str]]:
    """
    Discover sample files dalam tests/samples directory
    Returns: List of (file_path, file_type) tuples
    """
    files = []
    
    # Try multiple path candidates untuk find samples directory
    path_candidates = [
        "tests/samples",                                         # From project root
        "../tests/samples",                                      # One level up
        "./tests/samples",                                       # Current relative
        "D:/Projects/contentanalysis/tests/samples",            # Absolute Windows
        "/mnt/d/Projects/contentanalysis/tests/samples",        # Absolute WSL
    ]
    
    samples_base = None
    for candidate in path_candidates:
        path = Path(candidate)
        if path.exists() and path.is_dir():
            samples_base = path
            break
    
    if not samples_base:
        return files
    
    # Supported extensions untuk each file type
    image_extensions = [".jpg", ".jpeg", ".png", ".gif", ".bmp", ".webp", ".tiff", ".tif"]
    video_extensions = [".mp4", ".avi", ".mov", ".mkv", ".webm", ".flv"]
    audio_extensions = [".mp3", ".wav", ".m4a", ".flac", ".aac", ".ogg", ".wma"]
    
    # Scan images folder
    images_dir = samples_base / "images"
    if images_dir.exists():
        for file in images_dir.iterdir():
            if file.is_file() and file.suffix.lower() in image_extensions:
                files.append((file, "image"))
    
    # Scan videos folder
    videos_dir = samples_base / "videos"
    if videos_dir.exists():
        for file in videos_dir.iterdir():
            if file.is_file() and file.suffix.lower() in video_extensions:
                files.append((file, "video"))
    
    # Scan audio folder
    audio_dir = samples_base / "audio"
    if audio_dir.exists():
        for file in audio_dir.iterdir():
            if file.is_file() and file.suffix.lower() in audio_extensions:
                files.append((file, "audio"))
    
    # Sort by filename untuk consistent ordering
    files.sort(key=lambda x: x[0].name.lower())
    
    return files

def format_file_size(size_bytes: int) -> str:
    """Format file size untuk display"""
    if size_bytes < 1024 * 1024:
        return f"{size_bytes / 1024:.1f}KB"
    else:
        return f"{size_bytes / (1024 * 1024):.1f}MB"

def display_file_list(files: List[Tuple[Path, str]], selected_index: int):
    """Display file list dengan highlighting untuk selected item"""
    clear_screen()
    
    print("🚀 Content Analysis Client")
    print("🔗 Testing Rust API on port 8089")  
    print("═" * 50)
    print()
    print(f"📁 AVAILABLE SAMPLE FILES ({len(files)} files)")
    print("═" * 50)
    print()
    
    if not files:
        print("❌ No sample files found!")
        print("📌 Please add files to:")
        print("   📸 tests/samples/images/")
        print("   🎬 tests/samples/videos/") 
        print("   🎵 tests/samples/audio/")
        return
    
    # Display files dengan highlighting
    for i, (file_path, file_type) in enumerate(files):
        # Get file info
        try:
            size = file_path.stat().st_size
            size_str = format_file_size(size)
        except:
            size_str = "???"
        
        # Icon untuk file type
        icon = {"video": "🎬", "audio": "🎵", "image": "📸"}.get(file_type, "📄")
        
        # Highlighting untuk selected item
        prefix = "►" if i == selected_index else " "
        suffix = " ◄ SELECTED" if i == selected_index else ""
        
        print(f"{prefix} [{i+1:2d}] {icon} {file_path.name} ({size_str}){suffix}")
    
    print()
    print("═" * 50)
    print("🎮 Controls: ↑/↓ Navigate • ENTER Select • Q Quit")
    
    # Show current selection info
    if files and selected_index < len(files):
        current_file, current_type = files[selected_index]
        print(f"✨ Current: {current_file.name} ({current_type.upper()})")

def interactive_file_selector(files: List[Tuple[Path, str]]) -> Optional[Tuple[Path, str]]:
    """Interactive file selector dengan arrow key navigation"""
    if not files:
        display_file_list(files, 0)
        input("\nPress Enter to continue...")
        return None
    
    selected_index = 0
    
    while True:
        display_file_list(files, selected_index)
        
        key = get_key()
        
        if key == 'up':
            selected_index = max(0, selected_index - 1)
        elif key == 'down':
            selected_index = min(len(files) - 1, selected_index + 1)
        elif key == 'enter':
            selected = files[selected_index]
            clear_screen()
            print(f"✅ Selected: {selected[0].name} ({selected[1].upper()})")
            return selected
        elif key == 'quit':
            clear_screen()
            print("❌ Selection cancelled")
            return None
        elif key.isdigit():
            # Number shortcut
            num = int(key) - 1
            if 0 <= num < len(files):
                selected_index = num

def analyze_file(file_path: Path, file_type: str) -> Dict[str, Any]:
    """
    Send file to Rust backend untuk analysis
    Returns: Analysis result atau error info
    """
    endpoint = ENDPOINTS.get(file_type)
    if not endpoint:
        return {"error": f"Unsupported file type: {file_type}"}
    
    print(f"\n🔄 ANALYZING FILE")
    print("═" * 50)
    print(f"📁 File: {file_path.name}")
    print(f"📂 Type: {file_type.upper()}")  
    print(f"🌐 Endpoint: {endpoint}")
    print(f"⏳ Uploading and analyzing...")
    
    try:
        # Prepare multipart form data
        with open(file_path, 'rb') as f:
            files = {'file': (file_path.name, f, f'*/*')}
            
            start_time = time.time()
            response = requests.post(endpoint, files=files, timeout=300)  # 5 min timeout
            processing_time = time.time() - start_time
        
        print(f"⏱️  Processing time: {processing_time:.2f} seconds")
        
        if response.status_code == 200:
            print("✅ Analysis completed successfully!")
            return response.json()
        else:
            print(f"❌ Error: HTTP {response.status_code}")
            print(f"Response: {response.text}")
            return {"error": f"HTTP {response.status_code}: {response.text}"}
            
    except requests.exceptions.ConnectionError:
        print("❌ Connection failed!")
        print("💡 Make sure Rust backend is running on port 8089")
        return {"error": "Connection failed"}
    except Exception as e:
        print(f"❌ Error: {str(e)}")
        return {"error": str(e)}

def format_json(data: Dict[str, Any]) -> str:
    """Format JSON supaya senang baca"""
    return json.dumps(data, indent=2, ensure_ascii=False)

def display_raw_response(result: Dict[str, Any]):
    """Display raw JSON response"""
    print(f"\n📄 FULL API RESPONSE")
    print("═" * 60)
    print("\nRaw JSON response:")
    print(format_json(result))

def display_analysis_results(result: Dict[str, Any]):
    """Display analysis results dalam format lengkap seperti test_upload_video.py"""
    print(f"\n📊 PENJELASAN RESPONSE")
    print("═" * 60)
    
    if result.get("error"):
        print(f"❌ Analysis GAGAL: {result['error']}")
        return
    
    # Check success status
    success = result.get('success', False)
    if success:
        print("✅ Analysis BERJAYA!\n")
    else:
        print("❌ Analysis tidak berjaya (success = False)\n")
    
    print("🔍 Field-field dalam response:\n")
    
    # 1. Success status
    print(f"1️⃣  success: {result.get('success', False)}")
    print("   → Status sama ada analysis berjaya atau tidak")
    
    # 2. Content ID
    print(f"\n2️⃣  content_id: {result.get('content_id', 'N/A')}")
    print("   → ID unik untuk content ini dalam database")
    print("   → Guna ID ini untuk query hasil analysis kemudian")
    
    # 3. Labels
    labels = result.get('labels', {})
    print(f"\n3️⃣  labels: {len(labels)} labels detected")
    print("   → Label/tag yang dikesan dalam content")
    if labels:
        top_labels = sorted(labels.items(), key=lambda x: x[1], reverse=True)[:5]
        print("   Top 5 labels:")
        for label, score in top_labels:
            print(f"      • {label}: {score:.2%}")
    
    # 4. Confidence scores
    confidence = result.get('confidence_scores', {})
    print(f"\n4️⃣  confidence_scores: {len(confidence)} scores")
    print("   → Tahap keyakinan untuk setiap detection")
    if confidence:
        avg_confidence = sum(confidence.values()) / len(confidence)
        print(f"   → Purata confidence: {avg_confidence:.2%}")
    
    # 5. Category
    print(f"\n5️⃣  category: {result.get('category', 'unknown')}")
    print("   → Kategori utama content (animals, nature, technology, dll)")
    
    # 6. Processing time
    print(f"\n6️⃣  processing_time: {result.get('processing_time', 0):.2f} saat")
    print("   → Masa yang diambil untuk analyze content")
    
    # 7. Metadata
    metadata = result.get('metadata', {})
    print(f"\n7️⃣  metadata:")
    if metadata:
        print("   📸 Image info:")
        if 'width' in metadata and 'height' in metadata:
            print(f"     • Resolution: {metadata.get('width', 0)}x{metadata.get('height', 0)}")
        if 'format' in metadata:
            print(f"     • Format: {metadata.get('format', 'Unknown')}")
        if 'file_size' in metadata:
            size_kb = metadata.get('file_size', 0) / 1024
            print(f"     • Size: {size_kb:.1f} KB")
        if 'channels' in metadata:
            print(f"     • Channels: {metadata.get('channels', 'Unknown')}")
        
        # Show aspect ratio if width and height available
        if 'width' in metadata and 'height' in metadata:
            width = metadata.get('width', 1)
            height = metadata.get('height', 1)
            aspect_ratio = width / height if height != 0 else 1
            print(f"     • Aspect ratio: {aspect_ratio:.2f}")
    else:
        print("   → No metadata available")
    
    # 8. Caption/Description
    if result.get('caption'):
        print(f"\n8️⃣  caption:")
        print(f"   📝 Generated caption: {result['caption']}")
    
    # 9. Extracted texts (OCR)
    extracted_texts = result.get('extracted_texts', [])
    if extracted_texts:
        print(f"\n9️⃣  extracted_texts: {len(extracted_texts)} text regions")
        print("   📋 Text extracted from image (OCR):")
        for i, text in enumerate(extracted_texts[:5], 1):
            print(f"      {i}. {text}")
        if len(extracted_texts) > 5:
            print(f"      ... ({len(extracted_texts) - 5} more texts)")
    
    # 10. Malay Summary
    if result.get('malay_summary'):
        print(f"\n🔟 🤖 AI SUMMARY (Bahasa Melayu):")
        print("   " + "═" * 60)
        summary = result['malay_summary']
        # Format summary untuk better readability
        for line in summary.split('\n'):
            if line.strip():
                print(f"   {line.strip()}")
        print("   " + "═" * 60)
    
    print("\n" + "═" * 60)

def main():
    """Main function - run interactive test client"""
    clear_screen()
    print("🚀 Content Analysis Client")
    print("🔗 Testing Rust API on port 8089")
    print("═" * 50)
    print()
    print("Starting interactive file selector...")
    time.sleep(1)
    
    # Discover available files
    files = discover_sample_files()
    
    # Interactive file selection
    selected = interactive_file_selector(files)
    
    if not selected:
        print("\n👋 Goodbye!")
        return
    
    file_path, file_type = selected
    
    # Analyze selected file
    result = analyze_file(file_path, file_type)
    
    # Display full raw response first
    display_raw_response(result)
    
    # Then display detailed analysis
    display_analysis_results(result)
    
    # Summary
    print(f"\n✅ TEST COMPLETED")
    print("═" * 60)
    print("\n📊 Summary:")
    if not result.get("error"):
        print(f"   • File: {file_path.name}")
        print(f"   • Type: {file_type.title()}")
        print(f"   • Analysis Status: {'SUCCESS' if result.get('success') else 'FAILED'}")
        if result.get('content_id'):
            print(f"   • Content ID: {result['content_id']}")
            print(f"   • Category: {result.get('category', 'unknown')}")
            print(f"   • Processing Time: {result.get('processing_time', 0):.2f}s")
    else:
        print(f"   • Error: {result['error']}")
    
    print("\n💡 Next steps:")
    print("   1. Run script lagi untuk pilih file lain")
    print("   2. Try different file types (images/videos)")
    print("   3. Check database untuk lihat stored results")
    print("   4. Guna content_id untuk API endpoints lain")
    
    input("\nPress Enter to exit...")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n❌ Test cancelled by user")
        sys.exit(0)
    except Exception as e:
        print(f"\n\n💥 Unexpected error: {e}")
        sys.exit(1)