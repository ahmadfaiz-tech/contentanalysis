#!/usr/bin/env python3
"""
Test Batch Video Analysis
==========================
Skrip untuk test upload dan analyze multiple videos sekaligus.
Berguna untuk test performance dan compare hasil analysis.

Pastikan server sudah running:
    start_server.bat

Author: Content Analysis Team
Date: 2025
"""

import os
import time
import json
import asyncio
import aiohttp
from pathlib import Path
from typing import List, Dict, Any
from datetime import datetime
import pandas as pd

# Configuration
API_BASE_URL = "http://localhost:8088"
API_ENDPOINT = f"{API_BASE_URL}/api/v1/analyze/video"

# Sample video URLs untuk download (kalau takda local files)
SAMPLE_VIDEO_URLS = [
    # Add URLs untuk sample videos kalau perlu
    # "https://example.com/sample1.mp4",
    # "https://example.com/sample2.mp4",
]

class BatchVideoAnalyzer:
    """Class untuk handle batch video analysis"""
    
    def __init__(self, base_url: str = API_BASE_URL):
        self.base_url = base_url
        self.results = []
        self.errors = []
        
    def print_header(self, title: str):
        """Print formatted header"""
        print("\n" + "="*70)
        print(f"  {title}")
        print("="*70)
    
    def find_video_files(self, directory: str = ".", extensions: List[str] = None) -> List[str]:
        """
        Cari semua video files dalam directory
        
        Args:
            directory: Path ke directory
            extensions: List of video extensions to search
            
        Returns:
            List of video file paths
        """
        if extensions is None:
            extensions = ['.mp4', '.avi', '.mov', '.mkv', '.webm']
        
        video_files = []
        path = Path(directory)
        
        print(f"\n🔍 Searching for videos in: {path.absolute()}")
        
        for ext in extensions:
            files = list(path.glob(f"*{ext}"))
            files.extend(list(path.glob(f"**/*{ext}")))  # Include subdirectories
            video_files.extend(files)
        
        # Remove duplicates dan sort
        video_files = sorted(list(set(video_files)))
        
        print(f"✅ Found {len(video_files)} video files")
        for i, f in enumerate(video_files[:5], 1):  # Show first 5
            size_mb = f.stat().st_size / (1024 * 1024)
            print(f"   {i}. {f.name} ({size_mb:.2f} MB)")
        
        if len(video_files) > 5:
            print(f"   ... and {len(video_files) - 5} more")
        
        return [str(f) for f in video_files]
    
    async def upload_video_async(self, session: aiohttp.ClientSession, video_path: str) -> Dict[str, Any]:
        """
        Upload single video secara async
        
        Args:
            session: aiohttp session
            video_path: Path to video file
            
        Returns:
            API response as dict
        """
        filename = Path(video_path).name
        file_size = os.path.getsize(video_path) / (1024 * 1024)  # MB
        
        print(f"   📤 Uploading: {filename} ({file_size:.2f} MB)")
        
        start_time = time.time()
        
        try:
            # Prepare multipart form data
            data = aiohttp.FormData()
            data.add_field('file',
                          open(video_path, 'rb'),
                          filename=filename,
                          content_type='video/mp4')
            
            # Send request
            async with session.post(f"{self.base_url}/api/v1/analyze/video", data=data) as response:
                result = await response.json()
                
                processing_time = time.time() - start_time
                
                # Add extra info
                result['_file_name'] = filename
                result['_file_size_mb'] = file_size
                result['_upload_time'] = processing_time
                
                if response.status == 200:
                    print(f"   ✅ {filename}: Success in {processing_time:.2f}s")
                else:
                    print(f"   ❌ {filename}: Failed - {response.status}")
                    self.errors.append({
                        'file': filename,
                        'error': result.get('detail', 'Unknown error'),
                        'status': response.status
                    })
                
                return result
                
        except asyncio.TimeoutError:
            print(f"   ⏱️ {filename}: Timeout")
            self.errors.append({
                'file': filename,
                'error': 'Timeout during upload'
            })
            return {'error': 'Timeout', '_file_name': filename}
            
        except Exception as e:
            print(f"   ❌ {filename}: Error - {str(e)}")
            self.errors.append({
                'file': filename,
                'error': str(e)
            })
            return {'error': str(e), '_file_name': filename}
    
    async def analyze_batch(self, video_paths: List[str], max_concurrent: int = 3) -> List[Dict]:
        """
        Analyze multiple videos dengan concurrent uploads
        
        Args:
            video_paths: List of video file paths
            max_concurrent: Maximum concurrent uploads
            
        Returns:
            List of analysis results
        """
        self.print_header(f"🎬 BATCH ANALYSIS - {len(video_paths)} VIDEOS")
        
        # Create semaphore untuk limit concurrent uploads
        semaphore = asyncio.Semaphore(max_concurrent)
        
        async def upload_with_limit(session, path):
            async with semaphore:
                return await self.upload_video_async(session, path)
        
        # Create session dengan timeout
        timeout = aiohttp.ClientTimeout(total=300)  # 5 minit total timeout
        
        async with aiohttp.ClientSession(timeout=timeout) as session:
            # Check server status first
            try:
                async with session.get(f"{self.base_url}/docs") as response:
                    if response.status != 200:
                        print("❌ Server not responding!")
                        return []
            except:
                print("❌ Cannot connect to server!")
                print("📌 Please run: start_server.bat")
                return []
            
            print(f"\n⚙️ Settings:")
            print(f"   • Max concurrent uploads: {max_concurrent}")
            print(f"   • Timeout: 5 minutes per video")
            print(f"\n🚀 Starting batch upload...\n")
            
            # Create tasks untuk semua videos
            tasks = [upload_with_limit(session, path) for path in video_paths]
            
            # Execute all tasks
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            # Process results
            valid_results = []
            for result in results:
                if isinstance(result, Exception):
                    print(f"   ❌ Exception: {result}")
                elif isinstance(result, dict) and 'error' not in result:
                    valid_results.append(result)
            
            self.results = valid_results
            return valid_results
    
    def analyze_results(self, results: List[Dict]):
        """
        Analyze dan display batch results
        
        Args:
            results: List of analysis results
        """
        self.print_header("📊 ANALYSIS SUMMARY")
        
        if not results:
            print("\n❌ No successful analyses to summarize")
            return
        
        # Basic stats
        print(f"\n📈 Overall Statistics:")
        print(f"   • Total videos processed: {len(results)}")
        print(f"   • Successful: {len([r for r in results if r.get('success')])}")
        print(f"   • Failed: {len([r for r in results if not r.get('success')])}")
        
        # Processing time stats
        processing_times = [r.get('processing_time', 0) for r in results if r.get('processing_time')]
        if processing_times:
            print(f"\n⏱️ Processing Time:")
            print(f"   • Average: {sum(processing_times)/len(processing_times):.2f}s")
            print(f"   • Min: {min(processing_times):.2f}s")
            print(f"   • Max: {max(processing_times):.2f}s")
            print(f"   • Total: {sum(processing_times):.2f}s")
        
        # Category distribution
        categories = {}
        for r in results:
            cat = r.get('category', 'unknown')
            categories[cat] = categories.get(cat, 0) + 1
        
        print(f"\n📂 Categories Detected:")
        for cat, count in sorted(categories.items(), key=lambda x: x[1], reverse=True):
            percentage = (count / len(results)) * 100
            print(f"   • {cat}: {count} videos ({percentage:.1f}%)")
        
        # Top labels across all videos
        all_labels = {}
        for r in results:
            labels = r.get('labels', {})
            for label, score in labels.items():
                if label not in all_labels:
                    all_labels[label] = []
                all_labels[label].append(score)
        
        # Calculate average scores for each label
        label_averages = {}
        for label, scores in all_labels.items():
            label_averages[label] = sum(scores) / len(scores)
        
        print(f"\n🏷️ Top Labels Detected (by average confidence):")
        top_labels = sorted(label_averages.items(), key=lambda x: x[1], reverse=True)[:10]
        for label, avg_score in top_labels:
            count = len(all_labels[label])
            print(f"   • {label}: {avg_score:.2%} (dalam {count} videos)")
        
        # Video metadata summary
        print(f"\n📹 Video Metadata Summary:")
        durations = [r.get('metadata', {}).get('duration', 0) for r in results if r.get('metadata')]
        if durations:
            print(f"   • Total duration: {sum(durations):.1f}s ({sum(durations)/60:.1f} minutes)")
            print(f"   • Average duration: {sum(durations)/len(durations):.1f}s")
        
        resolutions = {}
        for r in results:
            meta = r.get('metadata', {})
            if 'width' in meta and 'height' in meta:
                res = f"{meta['width']}x{meta['height']}"
                resolutions[res] = resolutions.get(res, 0) + 1
        
        if resolutions:
            print(f"   • Resolutions:")
            for res, count in sorted(resolutions.items(), key=lambda x: x[1], reverse=True):
                print(f"     - {res}: {count} videos")
    
    def save_results(self, results: List[Dict], output_dir: str = "batch_results"):
        """
        Save results ke files untuk analysis kemudian
        
        Args:
            results: List of analysis results
            output_dir: Directory untuk save results
        """
        self.print_header("💾 SAVING RESULTS")
        
        # Create output directory
        output_path = Path(output_dir)
        output_path.mkdir(exist_ok=True)
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # Save sebagai JSON
        json_file = output_path / f"batch_analysis_{timestamp}.json"
        with open(json_file, 'w', encoding='utf-8') as f:
            json.dump(results, f, indent=2, ensure_ascii=False)
        print(f"   ✅ JSON saved: {json_file}")
        
        # Save sebagai CSV untuk easy analysis
        if results:
            # Flatten results untuk CSV
            csv_data = []
            for r in results:
                row = {
                    'file_name': r.get('_file_name', 'unknown'),
                    'content_id': r.get('content_id'),
                    'category': r.get('category'),
                    'processing_time': r.get('processing_time'),
                    'success': r.get('success'),
                    'file_size_mb': r.get('_file_size_mb'),
                    'upload_time': r.get('_upload_time')
                }
                
                # Add top 3 labels
                labels = r.get('labels', {})
                top_3 = sorted(labels.items(), key=lambda x: x[1], reverse=True)[:3]
                for i, (label, score) in enumerate(top_3, 1):
                    row[f'label_{i}'] = label
                    row[f'score_{i}'] = score
                
                csv_data.append(row)
            
            # Create DataFrame dan save
            df = pd.DataFrame(csv_data)
            csv_file = output_path / f"batch_analysis_{timestamp}.csv"
            df.to_csv(csv_file, index=False)
            print(f"   ✅ CSV saved: {csv_file}")
        
        # Save error log kalau ada
        if self.errors:
            error_file = output_path / f"batch_errors_{timestamp}.json"
            with open(error_file, 'w', encoding='utf-8') as f:
                json.dump(self.errors, f, indent=2, ensure_ascii=False)
            print(f"   ⚠️ Error log saved: {error_file}")
    
    def compare_videos(self, results: List[Dict]):
        """
        Compare similarity antara videos yang di-analyze
        
        Args:
            results: List of analysis results
        """
        self.print_header("🔄 VIDEO SIMILARITY COMPARISON")
        
        if len(results) < 2:
            print("\n❌ Need at least 2 videos untuk comparison")
            return
        
        print(f"\nComparing {len(results)} videos untuk similarity...")
        
        # Get recommendations untuk setiap video
        for i, result in enumerate(results[:5]):  # Limit to first 5
            if not result.get('content_id'):
                continue
            
            filename = result.get('_file_name', f"Video {i+1}")
            print(f"\n📹 {filename} (ID: {result['content_id']}):")
            
            # Get recommendations
            import requests
            try:
                response = requests.get(
                    f"{self.base_url}/api/v1/recommendations",
                    params={
                        "content_id": result['content_id'],
                        "limit": 3
                    }
                )
                
                if response.status_code == 200:
                    recommendations = response.json()
                    
                    if recommendations:
                        print("   Similar videos:")
                        for rec in recommendations:
                            sim_score = rec.get('similarity_score', 0)
                            rec_file = rec.get('file_name', f"ID: {rec.get('content_id')}")
                            print(f"   • {rec_file}: {sim_score:.2%} similar")
                    else:
                        print("   No similar videos found")
                        
            except Exception as e:
                print(f"   ❌ Error getting recommendations: {e}")

def main():
    """Main function untuk run batch analysis"""
    
    print("\n" + "="*70)
    print("  🎬 BATCH VIDEO ANALYSIS TOOL")
    print("="*70)
    
    analyzer = BatchVideoAnalyzer()
    
    # Step 1: Find video files
    print("\n1️⃣ FINDING VIDEO FILES")
    print("-" * 40)
    
    # Option 1: Look dalam current directory
    video_files = analyzer.find_video_files(".")
    
    if not video_files:
        print("\n⚠️ No video files found dalam current directory!")
        print("\n📌 Options:")
        print("   1. Copy video files ke folder ini")
        print("   2. Specify path ke folder dengan videos")
        
        user_path = input("\nMasukkan path ke video folder (atau ENTER untuk exit): ").strip()
        if user_path and os.path.exists(user_path):
            video_files = analyzer.find_video_files(user_path)
        else:
            print("Exiting...")
            return
    
    # Step 2: Select videos untuk analysis
    print("\n2️⃣ SELECT VIDEOS")
    print("-" * 40)
    
    if len(video_files) > 10:
        print(f"\n⚠️ Found {len(video_files)} videos. Analyzing all might take time.")
        choice = input("Analyze how many? (Enter number or 'all'): ").strip()
        
        if choice.lower() != 'all':
            try:
                limit = int(choice)
                video_files = video_files[:limit]
            except:
                video_files = video_files[:5]  # Default to 5
    
    print(f"\n✅ Will analyze {len(video_files)} videos")
    
    # Step 3: Run batch analysis
    print("\n3️⃣ RUNNING BATCH ANALYSIS")
    print("-" * 40)
    
    # Determine max concurrent uploads based on number of videos
    max_concurrent = min(3, len(video_files))  # Max 3 concurrent
    
    # Run async batch analysis
    start_time = time.time()
    results = asyncio.run(analyzer.analyze_batch(video_files, max_concurrent))
    total_time = time.time() - start_time
    
    print(f"\n⏱️ Total batch processing time: {total_time:.2f}s")
    print(f"   Average per video: {total_time/len(video_files):.2f}s")
    
    # Step 4: Analyze results
    if results:
        analyzer.analyze_results(results)
        
        # Step 5: Compare videos
        analyzer.compare_videos(results)
        
        # Step 6: Save results
        analyzer.save_results(results)
    
    # Step 7: Show errors if any
    if analyzer.errors:
        print("\n" + "="*70)
        print("  ⚠️ ERRORS ENCOUNTERED")
        print("="*70)
        for error in analyzer.errors:
            print(f"\n❌ {error['file']}: {error['error']}")
    
    # Final summary
    print("\n" + "="*70)
    print("  ✅ BATCH ANALYSIS COMPLETED")
    print("="*70)
    print(f"\n📊 Final Summary:")
    print(f"   • Videos processed: {len(results)}/{len(video_files)}")
    print(f"   • Success rate: {(len(results)/len(video_files)*100):.1f}%")
    print(f"   • Total time: {total_time:.2f}s")
    
    if results:
        print(f"\n💾 Results saved dalam: batch_results/")
        print("\n💡 Next steps:")
        print("   1. Check batch_results/ folder untuk detailed results")
        print("   2. Use CSV file untuk analysis dalam Excel")
        print("   3. Use content IDs untuk further API calls")

if __name__ == "__main__":
    # Check kalau pandas installed
    try:
        import pandas as pd
    except ImportError:
        print("⚠️ pandas not installed. Installing...")
        os.system("pip install pandas")
        import pandas as pd
    
    main()