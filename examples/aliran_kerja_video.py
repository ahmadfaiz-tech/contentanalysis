#!/usr/bin/env python3
"""
Complete Workflow Example - Image & Video Analysis
===================================================
Contoh lengkap workflow dari upload sampai dapat recommendations.
Guna actual sample files dalam /tests/samples/

Workflow:
1. Upload & analyze image
2. Upload & analyze video  
3. Get analysis results
4. Find similar content
5. Export results

Pastikan server running:
    start_server.bat

Author: Content Analysis Team
Date: 2025
"""

import os
import sys
import json
import time
import requests
from pathlib import Path
from typing import Dict, Any, List
from datetime import datetime

# Add parent directory to path
sys.path.append(str(Path(__file__).parent.parent))

# Configuration
API_BASE_URL = "http://localhost:8088"
SAMPLES_DIR = Path(__file__).parent.parent / "tests" / "samples"
OUTPUT_DIR = Path(__file__).parent / "workflow_results"

class ContentAnalysisWorkflow:
    """Complete workflow untuk content analysis"""
    
    def __init__(self):
        self.api_base = API_BASE_URL
        self.samples_dir = SAMPLES_DIR
        self.output_dir = OUTPUT_DIR
        self.results = {
            'images': [],
            'videos': [],
            'recommendations': []
        }
        
        # Create output directory
        self.output_dir.mkdir(exist_ok=True)
        
    def print_section(self, title: str, emoji: str = "📌"):
        """Print formatted section header"""
        print(f"\n{emoji} {title}")
        print("-" * 60)
    
    def check_server(self) -> bool:
        """Check kalau server running"""
        try:
            response = requests.get(f"{self.api_base}/docs")
            if response.status_code == 200:
                print("✅ Server connected successfully")
                return True
        except:
            pass
        
        print("❌ Server tidak dijumpai!")
        print("📌 Sila run: start_server.bat")
        return False
    
    def find_sample_files(self) -> Dict[str, List[Path]]:
        """Cari sample files dalam /tests/samples/"""
        files = {
            'images': [],
            'videos': []
        }
        
        # Find images
        image_dir = self.samples_dir / "images"
        if image_dir.exists():
            for ext in ['.jpg', '.jpeg', '.png', '.gif']:
                files['images'].extend(image_dir.glob(f"*{ext}"))
        
        # Find videos
        video_dir = self.samples_dir / "videos"
        if video_dir.exists():
            for ext in ['.mp4', '.avi', '.mov', '.mkv']:
                files['videos'].extend(video_dir.glob(f"*{ext}"))
        
        return files
    
    def analyze_image(self, image_path: Path) -> Dict[str, Any]:
        """
        Upload dan analyze satu image
        
        Args:
            image_path: Path ke image file
            
        Returns:
            API response dictionary
        """
        print(f"\n📸 Analyzing image: {image_path.name}")
        print(f"   Size: {image_path.stat().st_size / 1024:.2f} KB")
        
        url = f"{self.api_base}/api/v1/analyze/image"
        
        with open(image_path, 'rb') as f:
            files = {'file': (image_path.name, f, 'image/jpeg')}
            
            start_time = time.time()
            response = requests.post(url, files=files)
            processing_time = time.time() - start_time
            
            if response.status_code == 200:
                result = response.json()
                result['_processing_time'] = processing_time
                result['_file_path'] = str(image_path)
                
                print(f"   ✅ Success! Content ID: {result.get('content_id')}")
                print(f"   Category: {result.get('category')}")
                print(f"   Processing time: {processing_time:.2f}s")
                
                # Show top labels
                labels = result.get('labels', {})
                if labels:
                    top_3 = sorted(labels.items(), key=lambda x: x[1], reverse=True)[:3]
                    print("   Top labels:")
                    for label, score in top_3:
                        print(f"     • {label}: {score:.2%}")
                
                return result
            else:
                print(f"   ❌ Failed: {response.status_code}")
                return {'error': response.text}
    
    def analyze_video(self, video_path: Path) -> Dict[str, Any]:
        """
        Upload dan analyze satu video
        
        Args:
            video_path: Path ke video file
            
        Returns:
            API response dictionary
        """
        print(f"\n🎬 Analyzing video: {video_path.name}")
        print(f"   Size: {video_path.stat().st_size / (1024*1024):.2f} MB")
        
        url = f"{self.api_base}/api/v1/analyze/video"
        
        with open(video_path, 'rb') as f:
            files = {'file': (video_path.name, f, 'video/mp4')}
            
            print("   ⏳ Uploading dan processing... (mungkin ambil masa)")
            start_time = time.time()
            response = requests.post(url, files=files, timeout=300)
            processing_time = time.time() - start_time
            
            if response.status_code == 200:
                result = response.json()
                result['_processing_time'] = processing_time
                result['_file_path'] = str(video_path)
                
                print(f"   ✅ Success! Content ID: {result.get('content_id')}")
                print(f"   Category: {result.get('category')}")
                print(f"   Processing time: {processing_time:.2f}s")
                
                # Show metadata
                metadata = result.get('metadata', {})
                if metadata:
                    print(f"   Video info:")
                    print(f"     • Duration: {metadata.get('duration', 0):.1f}s")
                    print(f"     • Resolution: {metadata.get('width')}x{metadata.get('height')}")
                    print(f"     • FPS: {metadata.get('fps')}")
                    print(f"     • Scenes detected: {metadata.get('scene_count', 0)}")
                
                # Show top labels
                labels = result.get('labels', {})
                if labels:
                    top_3 = sorted(labels.items(), key=lambda x: x[1], reverse=True)[:3]
                    print("   Top labels:")
                    for label, score in top_3:
                        print(f"     • {label}: {score:.2%}")
                
                return result
            else:
                print(f"   ❌ Failed: {response.status_code}")
                return {'error': response.text}
    
    def get_content_details(self, content_id: int) -> Dict[str, Any]:
        """
        Get detailed analysis results by content ID
        
        Args:
            content_id: Content ID from analysis
            
        Returns:
            Full content details
        """
        url = f"{self.api_base}/api/v1/content/{content_id}"
        
        response = requests.get(url)
        if response.status_code == 200:
            return response.json()
        else:
            return {'error': f"Failed to get content {content_id}"}
    
    def find_similar_content(self, content_id: int, limit: int = 5) -> List[Dict]:
        """
        Find similar content based on analysis
        
        Args:
            content_id: Content ID untuk cari similar
            limit: Max number of results
            
        Returns:
            List of similar content
        """
        url = f"{self.api_base}/api/v1/recommendations"
        params = {
            'content_id': content_id,
            'limit': limit
        }
        
        response = requests.get(url, params=params)
        if response.status_code == 200:
            return response.json()
        else:
            return []
    
    def export_results(self):
        """Export semua results ke files"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # Export as JSON
        json_file = self.output_dir / f"workflow_results_{timestamp}.json"
        with open(json_file, 'w', encoding='utf-8') as f:
            json.dump(self.results, f, indent=2, ensure_ascii=False)
        
        print(f"\n💾 Results exported to: {json_file}")
        
        # Create summary report
        report_file = self.output_dir / f"workflow_report_{timestamp}.txt"
        with open(report_file, 'w', encoding='utf-8') as f:
            f.write("CONTENT ANALYSIS WORKFLOW REPORT\n")
            f.write("="*50 + "\n")
            f.write(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
            
            # Images summary
            f.write("IMAGES ANALYZED\n")
            f.write("-"*30 + "\n")
            for img in self.results['images']:
                if 'error' not in img:
                    f.write(f"• {Path(img['_file_path']).name}\n")
                    f.write(f"  Content ID: {img.get('content_id')}\n")
                    f.write(f"  Category: {img.get('category')}\n")
                    f.write(f"  Processing: {img.get('_processing_time', 0):.2f}s\n\n")
            
            # Videos summary
            f.write("\nVIDEOS ANALYZED\n")
            f.write("-"*30 + "\n")
            for vid in self.results['videos']:
                if 'error' not in vid:
                    f.write(f"• {Path(vid['_file_path']).name}\n")
                    f.write(f"  Content ID: {vid.get('content_id')}\n")
                    f.write(f"  Category: {vid.get('category')}\n")
                    f.write(f"  Duration: {vid.get('metadata', {}).get('duration', 0):.1f}s\n")
                    f.write(f"  Processing: {vid.get('_processing_time', 0):.2f}s\n\n")
            
            # Recommendations summary
            f.write("\nRECOMMENDATIONS FOUND\n")
            f.write("-"*30 + "\n")
            for rec in self.results['recommendations']:
                f.write(f"• For Content ID {rec['source_id']}:\n")
                for similar in rec['similar_content']:
                    f.write(f"  - ID {similar.get('content_id')}: ")
                    f.write(f"{similar.get('similarity_score', 0):.2%} similar\n")
                f.write("\n")
        
        print(f"📄 Report saved to: {report_file}")
    
    def run_complete_workflow(self):
        """Run complete workflow dari start sampai end"""
        
        print("\n" + "="*60)
        print("  🚀 COMPLETE CONTENT ANALYSIS WORKFLOW")
        print("="*60)
        print("\nWorkflow ini akan:")
        print("1. Analyze images dari /tests/samples/images/")
        print("2. Analyze videos dari /tests/samples/videos/")
        print("3. Get detailed results")
        print("4. Find similar content")
        print("5. Export semua results")
        
        # Step 1: Check server
        self.print_section("STEP 1: CHECK SERVER CONNECTION", "1️⃣")
        if not self.check_server():
            return
        
        # Step 2: Find sample files
        self.print_section("STEP 2: FINDING SAMPLE FILES", "2️⃣")
        files = self.find_sample_files()
        
        print(f"\n📁 Sample files found:")
        print(f"   • Images: {len(files['images'])} files")
        for img in files['images']:
            print(f"     - {img.name}")
        print(f"   • Videos: {len(files['videos'])} files")
        for vid in files['videos']:
            print(f"     - {vid.name}")
        
        if not files['images'] and not files['videos']:
            print("\n❌ No sample files found!")
            print(f"📌 Please add files to:")
            print(f"   • Images: {self.samples_dir / 'images'}")
            print(f"   • Videos: {self.samples_dir / 'videos'}")
            return
        
        # Step 3: Analyze images
        if files['images']:
            self.print_section("STEP 3: ANALYZING IMAGES", "3️⃣")
            for image_path in files['images']:
                result = self.analyze_image(image_path)
                self.results['images'].append(result)
                time.sleep(1)  # Small delay between requests
        
        # Step 4: Analyze videos
        if files['videos']:
            self.print_section("STEP 4: ANALYZING VIDEOS", "4️⃣")
            for video_path in files['videos']:
                result = self.analyze_video(video_path)
                self.results['videos'].append(result)
                time.sleep(1)
        
        # Step 5: Get recommendations
        self.print_section("STEP 5: FINDING SIMILAR CONTENT", "5️⃣")
        
        # Get recommendations untuk setiap content
        all_content = self.results['images'] + self.results['videos']
        
        for content in all_content:
            if 'content_id' in content:
                content_id = content['content_id']
                file_name = Path(content['_file_path']).name
                
                print(f"\n🔍 Finding similar to: {file_name} (ID: {content_id})")
                similar = self.find_similar_content(content_id, limit=3)
                
                if similar:
                    print(f"   Found {len(similar)} similar items:")
                    for item in similar:
                        sim_score = item.get('similarity_score', 0)
                        sim_name = item.get('file_name', f"ID {item.get('content_id')}")
                        print(f"   • {sim_name}: {sim_score:.2%} similar")
                    
                    self.results['recommendations'].append({
                        'source_id': content_id,
                        'source_file': file_name,
                        'similar_content': similar
                    })
                else:
                    print("   No similar content found")
        
        # Step 6: Get detailed results for some content
        self.print_section("STEP 6: GET DETAILED RESULTS", "6️⃣")
        
        # Get details untuk first image dan first video
        sample_details = []
        
        if self.results['images'] and 'content_id' in self.results['images'][0]:
            img_id = self.results['images'][0]['content_id']
            print(f"\n📸 Getting details for image content ID: {img_id}")
            details = self.get_content_details(img_id)
            if 'error' not in details:
                print(f"   File: {details.get('file_name')}")
                print(f"   Created: {details.get('created_at')}")
                print(f"   Hash: {details.get('file_hash', 'N/A')[:16]}...")
                sample_details.append(details)
        
        if self.results['videos'] and 'content_id' in self.results['videos'][0]:
            vid_id = self.results['videos'][0]['content_id']
            print(f"\n🎬 Getting details for video content ID: {vid_id}")
            details = self.get_content_details(vid_id)
            if 'error' not in details:
                print(f"   File: {details.get('file_name')}")
                print(f"   Created: {details.get('created_at')}")
                print(f"   Hash: {details.get('file_hash', 'N/A')[:16]}...")
                sample_details.append(details)
        
        # Step 7: Export results
        self.print_section("STEP 7: EXPORT RESULTS", "7️⃣")
        self.export_results()
        
        # Final summary
        self.print_section("WORKFLOW COMPLETED", "✅")
        
        total_content = len(self.results['images']) + len(self.results['videos'])
        successful = sum(1 for r in all_content if 'content_id' in r)
        
        print(f"\n📊 Summary:")
        print(f"   • Total content analyzed: {total_content}")
        print(f"   • Successful: {successful}")
        print(f"   • Failed: {total_content - successful}")
        print(f"   • Recommendations found: {len(self.results['recommendations'])}")
        
        print(f"\n💡 Next steps:")
        print(f"   1. Check results dalam: {self.output_dir}")
        print(f"   2. Guna content IDs untuk further API calls")
        print(f"   3. Add more files ke /tests/samples/ untuk test")
        print(f"   4. Check API docs: http://localhost:8088/docs")
    
    def test_single_endpoint(self, endpoint: str, method: str = "GET", **kwargs):
        """
        Test single API endpoint untuk debugging
        
        Args:
            endpoint: API endpoint path
            method: HTTP method
            **kwargs: Additional parameters
        """
        url = f"{self.api_base}{endpoint}"
        
        print(f"\n🔧 Testing endpoint: {method} {endpoint}")
        
        try:
            if method == "GET":
                response = requests.get(url, **kwargs)
            elif method == "POST":
                response = requests.post(url, **kwargs)
            else:
                print(f"❌ Unsupported method: {method}")
                return
            
            print(f"   Status: {response.status_code}")
            
            if response.status_code == 200:
                data = response.json()
                print(f"   ✅ Success!")
                print(f"   Response preview:")
                print(json.dumps(data, indent=2)[:500])  # First 500 chars
            else:
                print(f"   ❌ Failed: {response.text[:200]}")
                
        except Exception as e:
            print(f"   ❌ Error: {e}")

def main():
    """Main function"""
    
    # Create workflow instance
    workflow = ContentAnalysisWorkflow()
    
    # Print menu
    print("\n" + "="*60)
    print("  CONTENT ANALYSIS WORKFLOW TOOL")
    print("="*60)
    print("\nOptions:")
    print("1. Run complete workflow (recommended)")
    print("2. Test single image analysis")
    print("3. Test single video analysis")
    print("4. Test API endpoints")
    print("5. Exit")
    
    choice = input("\nPilih option (1-5): ").strip()
    
    if choice == "1":
        # Run complete workflow
        workflow.run_complete_workflow()
        
    elif choice == "2":
        # Test single image
        workflow.print_section("SINGLE IMAGE TEST", "📸")
        if not workflow.check_server():
            return
        
        files = workflow.find_sample_files()
        if files['images']:
            result = workflow.analyze_image(files['images'][0])
            print("\n📄 Full response:")
            print(json.dumps(result, indent=2))
        else:
            print("❌ No images found in samples folder")
    
    elif choice == "3":
        # Test single video
        workflow.print_section("SINGLE VIDEO TEST", "🎬")
        if not workflow.check_server():
            return
        
        files = workflow.find_sample_files()
        if files['videos']:
            result = workflow.analyze_video(files['videos'][0])
            print("\n📄 Full response:")
            print(json.dumps(result, indent=2))
        else:
            print("❌ No videos found in samples folder")
    
    elif choice == "4":
        # Test API endpoints
        workflow.print_section("API ENDPOINT TEST", "🔧")
        if not workflow.check_server():
            return
        
        # Test stats endpoint
        workflow.test_single_endpoint("/api/v1/stats")
        
        # Test recent content
        workflow.test_single_endpoint("/api/v1/content/recent", params={"limit": 5})
    
    elif choice == "5":
        print("\n👋 Goodbye!")
        return
    
    else:
        print("\n❌ Invalid choice!")

if __name__ == "__main__":
    main()