"""
Test client for the new hybrid Rust + Python architecture
"""

import asyncio
import json
import time
from pathlib import Path
import requests
import websocket
from typing import Optional


class HybridAPITester:
    def __init__(self, api_url: str = "http://localhost:8080"):
        self.api_url = api_url
        
    def check_health(self) -> bool:
        """Check if the API is healthy"""
        try:
            response = requests.get(f"{self.api_url}/health")
            if response.status_code == 200:
                data = response.json()
                print("✅ API Health Check:")
                print(f"   - Status: {data.get('status')}")
                print(f"   - Redis: {data.get('redis_status')}")
                print(f"   - Database: {data.get('db_status')}")
                return True
        except Exception as e:
            print(f"❌ API is not responding: {e}")
            return False
        return False
    
    def upload_file(self, file_path: str) -> Optional[str]:
        """Upload a file for analysis"""
        if not Path(file_path).exists():
            print(f"❌ File not found: {file_path}")
            return None
            
        try:
            with open(file_path, 'rb') as f:
                files = {'file': f}
                response = requests.post(f"{self.api_url}/upload", files=files)
                
            if response.status_code == 200:
                data = response.json()
                job_id = data.get('job_id')
                print(f"✅ File uploaded successfully")
                print(f"   - Job ID: {job_id}")
                print(f"   - Status: {data.get('status')}")
                return job_id
            else:
                print(f"❌ Upload failed: {response.text}")
                
        except Exception as e:
            print(f"❌ Upload error: {e}")
            
        return None
    
    def check_job_status(self, job_id: str) -> dict:
        """Check the status of an analysis job"""
        try:
            response = requests.get(f"{self.api_url}/analysis/{job_id}")
            if response.status_code == 200:
                return response.json()
            elif response.status_code == 404:
                print(f"❌ Job not found: {job_id}")
            else:
                print(f"❌ Status check failed: {response.text}")
        except Exception as e:
            print(f"❌ Status check error: {e}")
        return {}
    
    def check_job_progress(self, job_id: str) -> dict:
        """Check the progress of an analysis job"""
        try:
            response = requests.get(f"{self.api_url}/analysis/{job_id}/progress")
            if response.status_code == 200:
                return response.json()
        except Exception as e:
            print(f"❌ Progress check error: {e}")
        return {}
    
    def wait_for_completion(self, job_id: str, timeout: int = 60) -> dict:
        """Wait for a job to complete"""
        print(f"\n⏳ Waiting for job {job_id} to complete...")
        start_time = time.time()
        
        while time.time() - start_time < timeout:
            # Check progress
            progress = self.check_job_progress(job_id)
            if progress:
                percent = progress.get('progress', 0)
                message = progress.get('message', 'Processing...')
                print(f"   [{percent:3d}%] {message}", end='\r')
            
            # Check if completed
            status = self.check_job_status(job_id)
            if status.get('status') == 'completed':
                print(f"\n✅ Job completed!")
                return status
            elif status.get('status') == 'failed':
                print(f"\n❌ Job failed: {status.get('error')}")
                return status
            
            time.sleep(1)
        
        print(f"\n⏱️ Timeout waiting for job completion")
        return {}


def main():
    """Run tests"""
    print("=" * 50)
    print("Testing Hybrid Rust + Python Architecture")
    print("=" * 50)
    
    tester = HybridAPITester()
    
    # 1. Check health
    print("\n1. Checking API health...")
    if not tester.check_health():
        print("Please start the services first: ./start_services.sh")
        return
    
    # 2. Test file upload (create a test file)
    print("\n2. Creating test file...")
    test_file = "test_image.txt"
    with open(test_file, "w") as f:
        f.write("This is a test file for the hybrid architecture")
    
    print("\n3. Uploading test file...")
    job_id = tester.upload_file(test_file)
    
    if job_id:
        # 3. Wait for completion
        result = tester.wait_for_completion(job_id)
        
        # 4. Show results
        if result:
            print("\n4. Analysis Results:")
            print(json.dumps(result, indent=2))
    
    # Cleanup
    Path(test_file).unlink(missing_ok=True)
    
    print("\n" + "=" * 50)
    print("✅ Test completed!")


if __name__ == "__main__":
    main()