#!/usr/bin/env python3
"""
Test Upload Video ke Content Analysis API
==========================================
Skrip mudah untuk test upload video dan faham response structure.

Pastikan server sudah jalan:
    start_server.bat

Author: Content Analysis Team
Date: 2025
"""

import requests
import json
import time
import os
import hashlib
from pathlib import Path
from typing import Dict, Any, Optional, List

# Configuration
API_BASE_URL = "http://localhost:8088"
API_ENDPOINT = f"{API_BASE_URL}/api/v1/analyze/video"

def print_header(title: str):
    """Print header cantik untuk section"""
    print("\n" + "="*60)
    print(f"  {title}")
    print("="*60)

def format_json(data: Dict[str, Any]) -> str:
    """Format JSON supaya senang baca"""
    return json.dumps(data, indent=2, ensure_ascii=False)

def calculate_file_hash(file_path: str) -> str:
    """
    Calculate SHA256 hash of file untuk duplicate detection
    
    Args:
        file_path: Path ke file
        
    Returns:
        SHA256 hash as hex string
    """
    sha256_hash = hashlib.sha256()
    with open(file_path, "rb") as f:
        # Read file dalam chunks untuk handle large files
        for byte_block in iter(lambda: f.read(4096), b""):
            sha256_hash.update(byte_block)
    return sha256_hash.hexdigest()

def check_server_status():
    """
    Check sama ada server dah running
    Return: True kalau server OK, False kalau tak
    """
    try:
        response = requests.get(f"{API_BASE_URL}/docs")
        if response.status_code == 200:
            print("✅ Server berjaya dikesan pada " + API_BASE_URL)
            return True
    except:
        pass
    
    print("❌ ERROR: Server tidak dijumpai!")
    print("📌 Pastikan anda dah run: start_server.bat")
    return False

def check_existing_analysis(file_path: str) -> Optional[Dict[str, Any]]:
    """
    Check kalau file sudah pernah di-analyze
    
    Args:
        file_path: Path ke file
        
    Returns:
        Existing analysis data atau None kalau tidak ada
    """
    try:
        # Calculate file hash
        file_hash = calculate_file_hash(file_path)
        
        # Query API to check existing analysis by hash
        # Since we don't have direct hash endpoint, we'll try to get recent content
        # and check if hash matches any existing files
        response = requests.get(f"{API_BASE_URL}/api/v1/content/recent", params={"limit": 50})
        
        if response.status_code == 200:
            recent_content = response.json()
            
            # Check kalau ada matching hash
            for content in recent_content:
                if content.get('file_hash') == file_hash:
                    return content
        
        return None
        
    except Exception as e:
        print(f"⚠️ Warning: Could not check for existing analysis: {e}")
        return None

def show_duplicate_options(existing_content: Dict[str, Any], file_name: str) -> str:
    """
    Show user options when duplicate file is detected
    
    Args:
        existing_content: Existing analysis data
        file_name: Name of the file being uploaded
        
    Returns:
        User choice: 'show', 'skip', or 'continue'
    """
    print("\n" + "="*60)
    print("  📋 DUPLICATE FILE DETECTED!")
    print("="*60)
    
    print(f"\n✨ File: {file_name}")
    
    # Show existing analysis info
    created_at = existing_content.get('created_at', 'Unknown date')
    content_id = existing_content.get('content_id', existing_content.get('id', 'Unknown'))
    category = existing_content.get('category', 'unknown')
    
    print(f"   Previously analyzed: {created_at}")
    print(f"   Content ID: {content_id}")  
    print(f"   Category: {category}")
    
    # Show metadata if available
    metadata = existing_content.get('metadata', {})
    if metadata:
        if 'duration' in metadata:  # Video
            print(f"   Type: Video ({metadata.get('duration', 0):.1f}s)")
        else:  # Image
            width = metadata.get('width', 0)
            height = metadata.get('height', 0)
            print(f"   Type: Image ({width}x{height})")
    
    print(f"\n🤔 What would you like to do?")
    print(f"   [1] Show existing analysis results")
    print(f"   [2] Skip this file")
    print(f"   [3] Continue anyway (may cause database error)")
    
    while True:
        try:
            choice = input(f"\nChoice (1-3): ").strip()
            if choice == '1':
                return 'show'
            elif choice == '2':
                return 'skip'
            elif choice == '3':
                return 'continue'
            else:
                print("⚠️ Please enter 1, 2, or 3")
        except KeyboardInterrupt:
            print("\n❌ Operation cancelled")
            return 'skip'

def smart_upload_with_duplicate_check(file_path: str, file_type: str, check_duplicates: bool = False) -> Dict[str, Any]:
    """
    Upload file with optional duplicate handling - defaults to allow infinite re-analysis
    
    Args:
        file_path: Path to file
        file_type: 'video' or 'image'  
        check_duplicates: Whether to check for duplicates (default: False for infinite re-analysis)
        
    Returns:
        Analysis response or existing analysis data
    """
    file_name = Path(file_path).name
    
    # Only check duplicates if explicitly requested
    if check_duplicates:
        existing_content = check_existing_analysis(file_path)
        
        if existing_content:
            # File already analyzed - show options
            choice = show_duplicate_options(existing_content, file_name)
            
            if choice == 'show':
                print("\n✅ Showing existing analysis results...\n")
                return existing_content
            elif choice == 'skip':
                print(f"\n⏭️ Skipping {file_name}")
                return {"error": "File skipped by user", "skipped": True}
            # choice == 'continue' - proceed with upload despite duplicate
    
    # Proceed with direct upload (constraint bypassed dengan unique filenames)
    if file_type == "video":
        return upload_video_direct(file_path)
    elif file_type == "audio":
        # Use video endpoint for audio processing
        return upload_audio_direct(file_path)
    else:
        return upload_image_direct(file_path)

def upload_video(video_path: str) -> Dict[str, Any]:
    """
    Smart video upload with duplicate detection
    
    Parameters:
        video_path: Path ke video file
        
    Returns:
        Response dari API atau existing analysis data
    """
    return smart_upload_with_duplicate_check(video_path, "video")

def upload_image(image_path: str) -> Dict[str, Any]:
    """
    Smart image upload with duplicate detection
    
    Parameters:
        image_path: Path ke image file
        
    Returns:
        Response dari API atau existing analysis data
    """
    return smart_upload_with_duplicate_check(image_path, "image")

def upload_audio(audio_path: str) -> Dict[str, Any]:
    """
    Upload audio file for analysis (speech-to-text, music classification)
    Uses dedicated audio endpoint
    
    Parameters:
        audio_path: Path ke audio file
        
    Returns:
        Response dari API dengan audio analysis data
    """
    print(f"\n🎵 Processing audio file: {audio_path}")
    print(f"   Type: Audio (speech/music detection + transcription)")
    
    # Use dedicated audio endpoint
    return smart_upload_with_duplicate_check(audio_path, "audio")

def upload_video_direct(video_path: str) -> Dict[str, Any]:
    """
    Upload video ke API untuk analysis dengan force reanalysis support
    
    Parameters:
        video_path: Path ke video file
        
    Returns:
        Response dari API dalam bentuk dictionary
    """
    print(f"\n📤 Sedang upload video: {video_path}")
    print(f"   Saiz file: {os.path.getsize(video_path) / (1024*1024):.2f} MB")
    
    # Buka file video
    with open(video_path, 'rb') as f:
        files = {'file': (Path(video_path).name, f, 'video/mp4')}
        
        # Start timer
        start_time = time.time()
        
        try:
            # Hantar request ke API
            print("   ⏳ Sedang upload dan analyze...")
            response = requests.post(API_ENDPOINT, files=files)
            
            # Calculate masa processing
            processing_time = time.time() - start_time
            print(f"   ⏱️  Masa processing: {processing_time:.2f} saat")
            
            # Check response status
            if response.status_code == 200:
                print("   ✅ Upload dan analysis BERJAYA!")
                return response.json()
            else:
                print(f"   ❌ ERROR: Status code {response.status_code}")
                print(f"   Message: {response.text}")
                return {"error": response.text}
                
        except requests.exceptions.ConnectionError:
            print("   ❌ ERROR: Tak dapat connect ke server")
            print("   📌 Pastikan server dah running (start_server.bat)")
            return {"error": "Connection failed"}
        except Exception as e:
            print(f"   ❌ ERROR: {str(e)}")
            return {"error": str(e)}

def format_malay_summary(summary: str) -> List[str]:
    """
    Smart formatting for Malay AI summaries with proper line breaks and structure
    
    Args:
        summary: Raw AI summary text
        
    Returns:
        List of formatted lines for better readability
    """
    if not summary:
        return ["Tiada summary tersedia"]
    
    formatted_lines = []
    
    # First, split by actual newlines if they exist (from AI response)
    lines = summary.split('\n')
    
    for line in lines:
        line = line.strip()
        if not line:
            # Keep empty lines as separators
            if formatted_lines and formatted_lines[-1] != "":
                formatted_lines.append("")
            continue
        
        # Check if this is a numbered section header (1. TOPIK UTAMA, 2. FAKTA, etc.)
        if line.startswith(tuple(f"{i}." for i in range(1, 10))):
            # Add empty line before new section (except first one)
            if formatted_lines and formatted_lines[-1] != "":
                formatted_lines.append("")
            formatted_lines.append(line)
            continue
        
        # Check if this line starts with a bullet point
        if line.startswith('- '):
            formatted_lines.append(line)
            continue
        
        # For regular text, check if it's too long and needs wrapping
        if len(line) > 70:
            import textwrap
            wrapped = textwrap.wrap(line, width=65)
            formatted_lines.extend(wrapped)
        else:
            formatted_lines.append(line)
    
    # Remove consecutive empty lines (keep only one)
    cleaned_lines = []
    prev_empty = False
    for line in formatted_lines:
        if line == "":
            if not prev_empty:
                cleaned_lines.append(line)
                prev_empty = True
        else:
            cleaned_lines.append(line)
            prev_empty = False
    
    return cleaned_lines

def explain_response(response: Dict[str, Any]):
    """
    Terangkan maksud setiap field dalam response
    """
    print_header("📊 PENJELASAN RESPONSE")
    
    # Check for skipped files
    if response.get("skipped"):
        print("⏭️ FILE SKIPPED:")
        print(f"   Reason: {response.get('error', 'User skipped duplicate file')}")
        return
        
    # Check kalau ada actual error (not just null)
    if response.get("error"):
        print("❌ Analysis GAGAL:")
        print(f"   Error: {response['error']}")
        return
    
    # Check if this is existing analysis data (has content_id or id but no success field)
    if 'content_id' in response or 'id' in response:
        if 'success' not in response:
            print("📋 EXISTING ANALYSIS RESULTS:\n")
            print("   (This file was previously analyzed)\n")
        else:
            # Show success status for new analysis
            success = response.get('success', False)
            if success:
                print("✅ Analysis BERJAYA!\n")
            else:
                print("❌ Analysis tidak berjaya (success = False)\n")
    else:
        print("❌ No analysis data available\n")
    
    print("🔍 Field-field dalam response:\n")
    
    # Success status
    print(f"1️⃣  success: {response.get('success', False)}")
    print("   → Status sama ada analysis berjaya atau tidak")
    
    # Content ID
    print(f"\n2️⃣  content_id: {response.get('content_id', 'N/A')}")
    print("   → ID unik untuk content ini dalam database")
    print("   → Guna ID ini untuk query hasil analysis kemudian")
    
    # Labels
    labels = response.get('labels', {})
    print(f"\n3️⃣  labels: {len(labels)} labels detected")
    print("   → Label/tag yang dikesan dalam content")
    if labels:
        top_labels = sorted(labels.items(), key=lambda x: x[1], reverse=True)[:5]
        print("   Top 5 labels:")
        for label, score in top_labels:
            print(f"      • {label}: {score:.2%}")
    
    # Confidence scores
    confidence = response.get('confidence_scores', {})
    print(f"\n4️⃣  confidence_scores: {len(confidence)} scores")
    print("   → Tahap keyakinan untuk setiap detection")
    if confidence:
        avg_confidence = sum(confidence.values()) / len(confidence)
        print(f"   → Purata confidence: {avg_confidence:.2%}")
    
    # Category
    print(f"\n5️⃣  category: {response.get('category', 'unknown')}")
    print("   → Kategori utama content (animals, nature, technology, dll)")
    
    # Processing time
    print(f"\n6️⃣  processing_time: {response.get('processing_time', 0):.2f} saat")
    print("   → Masa yang diambil untuk analyze content")
    
    # Metadata
    metadata = response.get('metadata', {})
    print(f"\n7️⃣  metadata:")
    if metadata:
        # Check if it's video or image metadata
        if 'duration' in metadata:  # Video metadata
            print("   📹 Video info:")
            print(f"     • Duration: {metadata.get('duration', 0):.2f} saat")
            print(f"     • FPS: {metadata.get('fps', 0)}")
            print(f"     • Resolution: {metadata.get('width', 0)}x{metadata.get('height', 0)}")
            print(f"     • Frames analyzed: {metadata.get('frames_analyzed', 0)}")
            print(f"     • Scenes detected: {metadata.get('scene_count', 0)}")
        else:  # Image metadata
            print("   📸 Image info:")
            print(f"     • Resolution: {metadata.get('width', 0)}x{metadata.get('height', 0)}")
            print(f"     • Format: {metadata.get('format', 'Unknown')}")
            print(f"     • Mode: {metadata.get('mode', 'Unknown')}")
            print(f"     • Size: {metadata.get('size_bytes', 0) / 1024:.1f} KB")
            print(f"     • Aspect ratio: {metadata.get('aspect_ratio', 0):.2f}")
    else:
        print("   → No metadata available")
    
    # Video Summary (if available)
    summary = response.get('summary', {})
    if summary and isinstance(summary, dict):
        print(f"\n8️⃣  video_summary:")
        
        # Show paragraph description
        if 'description' in summary:
            print(f"   📝 Description:")
            print(f"      {summary['description']}")
        
        # Show mood and themes
        if 'video_mood' in summary:
            print(f"   🎭 Mood: {summary['video_mood']}")
        
        if 'themes' in summary and summary['themes']:
            themes_text = ", ".join(summary['themes'])
            print(f"   🎯 Themes: {themes_text}")
    
    # Audio Analysis Results (for audio files or videos with audio)
    if response.get('is_audio_file') or response.get('audio_analysis'):
        print(f"\n9️⃣  audio_analysis:")
        print("   🎵 Audio Content Detected")
        
        # Check for audio type (speech vs music)
        audio_data = response.get('audio_analysis', {})
        if not audio_data and 'metadata' in response:
            # Sometimes audio info is in metadata
            audio_data = response.get('metadata', {})
        
        # Audio type classification
        if audio_data.get('audio_type'):
            audio_type = audio_data.get('audio_type', 'unknown')
            confidence = audio_data.get('audio_confidence', 0.0)
            print(f"   🎯 Audio Type: {audio_type} (confidence: {confidence:.2%})")
        
        # Speech transcription (if available)
        if audio_data.get('transcript') or audio_data.get('speech_text'):
            transcript = audio_data.get('transcript') or audio_data.get('speech_text', '')
            if transcript:
                print(f"\n   📝 Speech Transcript:")
                # Split long transcripts into readable lines
                words = transcript.split()
                lines = []
                current_line = []
                for word in words:
                    current_line.append(word)
                    if len(' '.join(current_line)) > 60:
                        lines.append(' '.join(current_line))
                        current_line = []
                if current_line:
                    lines.append(' '.join(current_line))
                
                for line in lines[:10]:  # Show first 10 lines
                    print(f"      {line}")
                if len(lines) > 10:
                    print(f"      ... ({len(lines) - 10} more lines)")
        
        # Music metadata (if detected as music)
        if audio_data.get('audio_type') == 'music':
            if audio_data.get('tempo'):
                print(f"   🎼 Tempo: {audio_data.get('tempo')} BPM")
            if audio_data.get('key'):
                print(f"   🎹 Key: {audio_data.get('key')}")
    
    # Extracted texts (from video OCR)
    extracted_texts = response.get('extracted_texts', [])
    if extracted_texts:
        print(f"\n🔟 extracted_texts: {len(extracted_texts)} text regions")
        print("   📋 Text extracted from video frames (OCR):")
        for i, text in enumerate(extracted_texts[:5], 1):
            print(f"      {i}. {text}")
        if len(extracted_texts) > 5:
            print(f"      ... ({len(extracted_texts) - 5} more texts)")
    
    # AI Summary (Malay) - Display at the bottom as requested
    malay_summary = response.get('malay_summary', '')
    if malay_summary:
        print(f"\n🤖 AI SUMMARY (Bahasa Melayu):")
        print("   " + "="*60)
        
        # Use smart formatting for better readability
        formatted_lines = format_malay_summary(malay_summary)
        for line in formatted_lines:
            print(f"   {line}")
        
        print("   " + "="*60)
        
        # Check if AI refused to analyze
        refusal_indicators = [
            "tidak dapat membantu",
            "cannot assist",
            "tidak sesuai",
            "inappropriate"
        ]
        
        if any(indicator in malay_summary.lower() for indicator in refusal_indicators):
            print("\n   ⚠️ Note: AI model refused to analyze content.")
            print("   💡 Tip: Video may contain academic/linguistic content that was")
            print("         misinterpreted. Try running analysis again.")

def upload_audio_direct(audio_path: str) -> Dict[str, Any]:
    """
    Upload audio file to API untuk analysis (using dedicated audio endpoint)
    
    Parameters:
        audio_path: Path ke audio file
        
    Returns:
        Response dari API dengan audio transcription dan classification
    """
    print(f"\n🎵 Sedang upload audio: {audio_path}")
    print(f"   Saiz file: {os.path.getsize(audio_path) / (1024*1024):.2f} MB")
    print(f"   📝 Audio akan dianalisis untuk:")
    print(f"      • Speech transcription (jika ada percakapan)")
    print(f"      • Music/speech classification")
    print(f"      • Audio features extraction")
    
    # Use dedicated audio endpoint
    with open(audio_path, 'rb') as f:
        # Determine MIME type based on extension
        ext = Path(audio_path).suffix.lower()
        mime_types = {
            '.mp3': 'audio/mpeg',
            '.wav': 'audio/wav',
            '.m4a': 'audio/mp4',
            '.mp4': 'video/mp4',  # MP4 container can be audio-only
            '.flac': 'audio/flac',
            '.aac': 'audio/aac',
            '.ogg': 'audio/ogg',
            '.wma': 'audio/x-ms-wma'
        }
        mime_type = mime_types.get(ext, 'audio/mpeg')
        
        files = {'file': (Path(audio_path).name, f, mime_type)}
        
        # Start timer
        start_time = time.time()
        
        try:
            # Send to dedicated audio endpoint
            print("   ⏳ Sedang upload dan analyze audio...")
            audio_endpoint = API_ENDPOINT.replace('/video', '/audio')
            response = requests.post(audio_endpoint, files=files)
            
            # Calculate processing time
            processing_time = time.time() - start_time
            print(f"   ⏱️  Masa processing: {processing_time:.2f} saat")
            
            # Check response status
            if response.status_code == 200:
                print("   ✅ Upload dan audio analysis BERJAYA!")
                result = response.json()
                
                # Add audio flag for better display
                result['is_audio_file'] = True
                return result
            else:
                print(f"   ❌ ERROR: Status code {response.status_code}")
                print(f"   Message: {response.text}")
                return {"error": response.text}
                
        except requests.exceptions.ConnectionError:
            print("   ❌ ERROR: Tak dapat connect ke server")
            print("   📌 Pastikan server dah running (start_server.bat)")
            return {"error": "Connection failed"}
        except Exception as e:
            print(f"   ❌ ERROR: {str(e)}")
            return {"error": str(e)}

def upload_image_direct(image_path: str) -> Dict[str, Any]:
    """
    Upload image ke API untuk analysis dengan force reanalysis support
    
    Parameters:
        image_path: Path ke image file
        
    Returns:
        Response dari API dalam bentuk dictionary
    """
    print(f"\n📸 Sedang upload image: {image_path}")
    print(f"   Saiz file: {os.path.getsize(image_path) / 1024:.2f} KB")
    
    # Buka file image
    with open(image_path, 'rb') as f:
        files = {'file': (Path(image_path).name, f, 'image/jpeg')}
        
        # Start timer
        start_time = time.time()
        
        try:
            # Hantar request ke API
            print("   ⏳ Sedang upload dan analyze...")
            url = f"{API_BASE_URL}/api/v1/analyze/image"
            response = requests.post(url, files=files)
            
            # Calculate masa processing
            processing_time = time.time() - start_time
            print(f"   ⏱️  Masa processing: {processing_time:.2f} saat")
            
            # Check response status
            if response.status_code == 200:
                print("   ✅ Upload dan analysis BERJAYA!")
                return response.json()
            else:
                print(f"   ❌ ERROR: Status code {response.status_code}")
                print(f"   Message: {response.text}")
                return {"error": response.text}
                
        except requests.exceptions.ConnectionError:
            print("   ❌ ERROR: Tak dapat connect ke server")
            print("   📌 Pastikan server dah running (start_server.bat)")
            return {"error": "Connection failed"}
        except Exception as e:
            print(f"   ❌ ERROR: {str(e)}")
            return {"error": str(e)}

# Recommendations function removed as requested

# Cross-platform keyboard input handling
def get_key():
    """Get single keypress - cross platform"""
    try:
        import msvcrt  # Windows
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
    except ImportError:
        # Linux/Mac fallback
        try:
            import termios, tty, sys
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

def interactive_file_selector():
    """
    Interactive file selector dengan arrow key navigation
    Returns: selected file path atau None kalau cancel
    """
    # Scan images, videos, and audio folders
    base_samples_dir = Path(__file__).parent.parent / "tests" / "samples"
    
    files = []
    
    # Scan images folder
    images_dir = base_samples_dir / "images"
    if images_dir.exists():
        for ext in ['.jpg', '.jpeg', '.png', '.gif', '.bmp', '.webp']:
            files.extend([(f, 'image') for f in images_dir.glob(f"*{ext}")])
    
    # Scan videos folder  
    videos_dir = base_samples_dir / "videos"
    if videos_dir.exists():
        for ext in ['.mp4', '.avi', '.mov', '.mkv', '.webm', '.flv']:
            files.extend([(f, 'video') for f in videos_dir.glob(f"*{ext}")])
    
    # Scan audio folder
    audio_dir = base_samples_dir / "audio"
    if audio_dir.exists():
        # Include various audio formats
        for ext in ['.mp3', '.wav', '.m4a', '.flac', '.aac', '.ogg', '.wma', '.mp4']:
            audio_files = list(audio_dir.glob(f"*{ext}"))
            # Check if .mp4 files are audio-only (for speech extracts)
            for f in audio_files:
                if f.suffix.lower() == '.mp4':
                    # MP4 could be video or audio - mark as audio for now
                    files.append((f, 'audio'))
                else:
                    files.append((f, 'audio'))
    
    if not files:
        print(f"\n❌ Tiada files dalam samples folder!")
        print(f"📌 Sila letakkan files dalam:")
        print(f"   📸 Images: {images_dir}")
        print(f"   🎬 Videos: {videos_dir}")
        print(f"   🎵 Audio: {audio_dir}")
        return None
    
    # Sort files by name
    files.sort(key=lambda x: x[0].name.lower())
    
    current_index = 0
    
    def display_files():
        """Display file list dengan highlight"""
        os.system('cls' if os.name == 'nt' else 'clear')  # Clear screen
        
        print("=" * 70)
        print("  📁 INTERACTIVE FILE SELECTOR")
        print("=" * 70)
        print(f"\nFound {len(files)} files dalam samples folder:")
        print(f"📂 Location: {base_samples_dir}\n")
        
        # Show files dengan pagination kalau terlalu banyak
        start = max(0, current_index - 10)
        end = min(len(files), start + 20)
        
        for i in range(start, end):
            file_path, file_type = files[i]
            
            # Get file info
            try:
                size = file_path.stat().st_size
                size_str = f"{size/1024:.1f}KB" if size < 1024*1024 else f"{size/(1024*1024):.1f}MB"
                mod_time = file_path.stat().st_mtime
                date_str = time.strftime("%Y-%m-%d %H:%M", time.localtime(mod_time))
            except:
                size_str = "???"
                date_str = "Unknown"
            
            # Icon dan selection indicator
            if file_type == 'video':
                icon = "🎬"
            elif file_type == 'audio':
                icon = "🎵"
            else:
                icon = "📸"
            prefix = "►" if i == current_index else " "
            suffix = " ◄ SELECTED" if i == current_index else ""
            
            # Color coding for selected item (simplified)
            file_display = f"{prefix} [{i+1:2d}] {icon} {file_path.name}"
            info_display = f"({size_str}) - {file_type.title()}{suffix}"
            
            print(f"{file_display:<50} {info_display}")
        
        if len(files) > 20:
            print(f"\n... showing {end-start} of {len(files)} files ...")
        
        print("\n" + "=" * 70)
        print("🎮 Controls:")
        print("   ↑/↓ arrows: Navigate")
        print("   ENTER: Select file")  
        print("   Q/ESC: Quit")
        
        # Show current selection info
        current_file, current_type = files[current_index]
        print(f"\n✨ Selected: {current_file.name} ({current_type})")
    
    # Main selection loop
    while True:
        display_files()
        
        print(f"\nPilih file atau gunakan arrow keys...")
        
        # Try to get arrow key input, fallback to number input
        try:
            key = get_key()
            
            if key == 'up' and current_index > 0:
                current_index -= 1
            elif key == 'down' and current_index < len(files) - 1:
                current_index += 1
            elif key == 'enter':
                selected_file, file_type = files[current_index]
                print(f"\n✅ File selected: {selected_file.name}")
                return str(selected_file)
            elif key == 'quit':
                print("\n❌ Selection cancelled")
                return None
            else:
                # Fallback: check if it's a number
                try:
                    if key.isdigit():
                        num = int(key) - 1
                        if 0 <= num < len(files):
                            current_index = num
                except:
                    continue
        
        except KeyboardInterrupt:
            print("\n❌ Selection cancelled")
            return None
        except:
            # Fallback for systems without arrow key support
            try:
                choice = input(f"\nMasukkan number (1-{len(files)}) atau Q untuk quit: ").strip()
                if choice.lower() in ['q', 'quit', 'exit']:
                    return None
                elif choice.isdigit():
                    num = int(choice) - 1
                    if 0 <= num < len(files):
                        selected_file, file_type = files[num]
                        print(f"✅ File selected: {selected_file.name}")
                        return str(selected_file)
            except KeyboardInterrupt:
                return None

def main():
    """
    Main function - jalankan semua test
    """
    print_header("🎬 VIDEO ANALYSIS TEST SCRIPT")
    print("\nSkrip ini akan:")
    print("1. Check server status")
    print("2. Upload sample video")
    print("3. Analyze response")
    print("4. Get recommendations")
    
    # Step 1: Check server
    if not check_server_status():
        return
    
    # Step 2: Interactive file selector
    print_header("📁 PILIH FILE UNTUK ANALYZE")
    
    selected_file = interactive_file_selector()
    
    if not selected_file:
        print("❌ Tiada file dipilih. Exiting...")
        return
    
    file_path = selected_file
    
    # Step 3: Upload dan analyze file
    # Determine file type based on extension
    file_ext = file_path.lower()
    if file_ext.endswith(('.mp4', '.avi', '.mov', '.mkv', '.webm', '.flv')):
        # Check if MP4 is from audio folder
        if '/audio/' in file_path.replace('\\', '/') and file_ext.endswith('.mp4'):
            file_type = "audio"  # MP4 from audio folder is treated as audio
        else:
            file_type = "video"
    elif file_ext.endswith(('.mp3', '.wav', '.m4a', '.flac', '.aac', '.ogg', '.wma')):
        file_type = "audio"
    else:
        file_type = "image"
    
    print_header(f"🔄 UPLOADING & ANALYZING {file_type.upper()}")
    
    if file_type == "video":
        response = upload_video(file_path)
    elif file_type == "audio":
        # Use video endpoint for audio files (video analyzer handles audio extraction)
        response = upload_audio(file_path)
    else:
        response = upload_image(file_path)
    
    # Step 4: Show full response
    print_header("📄 FULL API RESPONSE")
    print("\nRaw JSON response:")
    print(format_json(response))
    
    # Step 5: Explain response
    explain_response(response)
    
    # No more recommendations section - removed as requested
    
    # Summary
    print_header("✅ TEST COMPLETED")
    print("\n📊 Summary:")
    print(f"   • File: {Path(file_path).name}")
    print(f"   • Type: {file_type.title()}")
    print(f"   • Analysis Status: {'SUCCESS' if response.get('success') else 'FAILED'}")
    if response.get('content_id'):
        print(f"   • Content ID: {response['content_id']}")
        print(f"   • Category: {response.get('category', 'unknown')}")
        print(f"   • Processing Time: {response.get('processing_time', 0):.2f}s")
        
        # Audio-specific summary
        if file_type == "audio" or response.get('is_audio_file'):
            audio_data = response.get('audio_analysis', {}) or response.get('metadata', {})
            if audio_data.get('audio_type'):
                print(f"   • Audio Type: {audio_data.get('audio_type')}")
            if audio_data.get('transcript') or audio_data.get('speech_text'):
                transcript = audio_data.get('transcript') or audio_data.get('speech_text', '')
                if transcript:
                    print(f"   • Transcript: {len(transcript)} characters")
    
    print("\n💡 Next steps:")
    print("   1. Run script lagi untuk pilih file lain")
    print("   2. Try different file types (images/videos)")
    print("   3. Check database untuk lihat stored results")
    print("   4. Guna content_id untuk API endpoints lain")

if __name__ == "__main__":
    main()