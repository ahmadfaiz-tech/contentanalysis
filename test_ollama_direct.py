#!/usr/bin/env python3
"""
Direct Ollama API testing script untuk diagnose AI summary issue
Menggunakan extracted text dari 3 video dengan sama configuration seperti projek
"""

import json
import requests
import time
import sys
from typing import Dict, List, Any, Optional

# Same configuration as project
OLLAMA_CONFIG = {
    "model": "qwen2.5:14b",
    "host": "http://localhost:11434",
    "temperature": 0.2,
    "max_tokens": 2000,
    "timeout": 120,
    "stream": False,
    "options": {
        "temperature": 0.2,
        "top_p": 0.9,
        "num_predict": 2000,
        "num_ctx": 16384
    }
}

# Video data extracted from analysis results
VIDEO_TEST_DATA = {
    "video1_bila_ego": {
        "name": "Bila Ego Lagi Penting",
        "category": "people", 
        "duration": 118.97,
        "objects": "breaking news video, video with captions, man speaking",
        "ocr_text": "AKU PALinG MENYAMPAH, DENGAN RAnG YAnG, TAK TUTU AURAAT, PAKAI SEKSI TAPI, BIA RANG CAKAP, DIA CAKAP HANYA, ALLAH BOLH HUKUM",
        "transcript": "Aku paling menyampah dengan orang yang tak tutup aurat pakai seksi Tapi bila orang cakap sesuatu dekat dia, dia cakap Hanya Allah boleh hukum saya Kau jangan hukum Kalau kau tak nak orang jataskau Kau janganlah buat benda-benda membuat kau orang jataskau Kalau aku nampak penanggi dadah tengah tarik gamb tepi jalan Takkan aku nak fikir dia terima masjid Pas tu bila kau nampak seorang wanitai menutup aurat dengan seburna"
    },
    
    "video2_tak_halal": {
        "name": "Tak Halal 1 Sen",
        "category": "people",
        "duration": 16.13,
        "objects": "official statement video, video with captions, woman presenting",
        "ocr_text": "Menyesal link account dengan tiktok agencypartner, Komisyenkita 40 dia ambik; dahlah tak demembantu langsung: Janji manisje awal awal Sekarang kalau contact da palau yes Dah 3 kali diarejectbilakita request untukunlink Aku takhalalkan I sen pun duit komisyen yangkauamik dari akaunaku",
        "transcript": "Terlukis lalikat insani Dari cinta laut dan ciewa Satu menjahiran rasa Dilas di mata satu laku"
    },
    
    "video3_dma_islam": {
        "name": "DMA Islam Test Audio And Subs", 
        "category": "people",
        "duration": 69.73,
        "objects": "video with captions, someone explaining, man speaking",
        "ocr_text": "ADA BOCAH KATA DMTT, YER DMA GUNA Di Fauaa, LLUCAHLAH MANA Ada auia, LUCAH Mbra, Fuck TAK LLUCAH DMTT aui, PERKATAAN YANG PALING AKADEMIK SEKALI, PERTAMA FUCK F-O-C-K, NI BOCAH AH DMA JLA, ADA 1,000 MAKSUD DMA, BERGANTUNG PADA KONTEKS, BOCAH BOLEH JADI MAKSUD BUDAK BUDAK, MAKSUD KEANAK ANAKAN ATAUPUN TAK MATANG, MAKSUD TAK SEDAP, CONTOH AKU CAKAP OH NASI GORENG, AIR TEH DIA RASA MACAM BOCAH, MAKSUD DiA TAK SEDAP, Fuck ADA 1000 MAKSUD",
        "transcript": "Tak ada bocah kata, eh, DMA guna berkata, Fak lujah lah Mana ada lujah? Fak tak lujah? Mana? Ada dua perkataan yang paling akademik sekali Pertama, Fak, F-U-C-K Ketiga, bocah Sebab, kedua-dua Kataan ni, dia ada seribu maksud berkata pada konteks Bocah boleh jadi maksud budak-budak Tak, tak, tak Bocah boleh jadi maksud ke anak-anakan atau pun tak matam Bocah boleh jadi maksud tak sedap Contoh aku cakap, oh Nasib goreng ni bocah I tell dia ni mocah rasa macam mocah tu maksud dia tak sedap Fak ada seribu maksud"
    }
}

def build_prompt(video_data: Dict[str, Any]) -> str:
    """Build the exact same detailed analysis prompt as video_analyzer.py"""
    return f"""ANALISIS KOMPREHENSIF KANDUNGAN VIDEO UNTUK PENYELIDIKAN:

Sila berikan analisis mendalam terhadap video ini untuk tujuan akademik dan penelitian kandungan media.

**DATA VIDEO:**
- Nama: {video_data['name']}
- Kategori: {video_data['category']}
- Durasi: {video_data['duration']:.1f} saat
- Objek dikesan: {video_data['objects']}
- Teks OCR: {video_data['ocr_text']}

**TRANSKRIP AUDIO:**
{video_data['transcript']}

**TUGASAN ANALISIS:**
Berikan analisis berstruktur dalam Bahasa Melayu yang merangkumi:

1. **TOPIK UTAMA**: Tema atau subjek yang dibincangkan
2. **FAKTA SPESIFIK DARI TEKS**: WAJIB sertakan fakta, nombor, peratusan, atau maklumat penting dari teks OCR (jika ada)
3. **ANALISIS AUDIO**: Kandungan perbualan/transkrip dan poin penting yang disebut
4. **KRONOLOGI/PERISTIWA**: Urutan peristiwa atau timeline yang disebutkan
5. **KESIMPULAN BERDASARKAN FAKTA**: Rumusan berdasarkan data konkrit

PANDUAN PENTING:
- MESTI gunakan maklumat spesifik dari teks OCR dan transkrip
- Sebut nombor, peratusan, nama, atau data yang disebutkan
- Petik teks asal jika perlu untuk sokongan
- Setiap seksyen 2-3 ayat dan berdasarkan fakta sebenar

ANALISIS BERSTRUKTUR:"""

def call_ollama_api(prompt: str) -> Optional[Dict[str, Any]]:
    """Call Ollama API with proper error handling"""
    try:
        print("📤 Sending request to Ollama API...")
        
        # Build request payload
        payload = {
            "model": OLLAMA_CONFIG["model"],
            "prompt": prompt,
            "stream": OLLAMA_CONFIG["stream"],
            "options": OLLAMA_CONFIG["options"]
        }
        
        # Make request with timeout
        response = requests.post(
            f"{OLLAMA_CONFIG['host']}/api/generate",
            json=payload,
            timeout=OLLAMA_CONFIG["timeout"]
        )
        
        # Check response status
        if response.status_code != 200:
            print(f"❌ HTTP Error: {response.status_code}")
            print(f"Response: {response.text[:200]}...")
            return None
        
        # Parse response 
        response_text = response.text.strip()
        
        if not response_text:
            print("❌ Empty response from Ollama")
            return None
        
        # Handle streaming vs non-streaming response
        full_response = ""
        
        try:
            # Try parsing as single JSON (non-streaming)
            data = json.loads(response_text)
            if 'response' in data:
                full_response = data['response']
            else:
                print("❌ No 'response' field in JSON")
                return None
                
        except json.JSONDecodeError:
            # Try parsing as multiple JSON lines (streaming)
            lines = [line.strip() for line in response_text.split('\n') if line.strip()]
            
            for line in lines:
                try:
                    if line.startswith('{'):
                        data = json.loads(line)
                        if 'response' in data:
                            full_response += data['response']
                except json.JSONDecodeError as e:
                    print(f"⚠️ Failed to parse JSON line: {line[:50]}...")
                    continue
        
        if not full_response:
            print("❌ No response content extracted")
            print(f"Raw response preview: {response_text[:200]}...")
            return None
        
        return {
            "success": True,
            "response": full_response,
            "length": len(full_response)
        }
        
    except requests.exceptions.Timeout:
        print(f"❌ Request timeout after {OLLAMA_CONFIG['timeout']} seconds")
        return None
        
    except requests.exceptions.ConnectionError:
        print("❌ Connection error - is Ollama running on http://localhost:11434?")
        return None
        
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        return None

def test_video(video_key: str, video_data: Dict[str, Any]) -> bool:
    """Test single video with Ollama"""
    print(f"\n{'='*60}")
    print(f"🎬 TESTING: {video_data['name']}")
    print(f"{'='*60}")
    
    # Build prompt
    prompt = build_prompt(video_data)
    print(f"📝 Prompt length: {len(prompt)} characters")
    
    # Call Ollama
    start_time = time.time()
    result = call_ollama_api(prompt)
    processing_time = time.time() - start_time
    
    if not result:
        print("❌ FAILED")
        return False
    
    # Display results
    print(f"✅ SUCCESS in {processing_time:.2f}s")
    print(f"📊 Response length: {result['length']} characters")
    print(f"\n🤖 AI SUMMARY OUTPUT:")
    print("=" * 60)
    print(result['response'])
    print("=" * 60)
    
    return True

def main():
    """Main test function"""
    print("🚀 DIRECT OLLAMA API TEST FOR AI SUMMARY DIAGNOSIS")
    print("=" * 60)
    print(f"🤖 Model: {OLLAMA_CONFIG['model']}")
    print(f"🌡️ Temperature: {OLLAMA_CONFIG['temperature']}")
    print(f"📊 Max tokens: {OLLAMA_CONFIG['options']['num_predict']}")
    print(f"📖 Context: {OLLAMA_CONFIG['options']['num_ctx']}")
    print("=" * 60)
    
    # Test all videos
    success_count = 0
    total_count = len(VIDEO_TEST_DATA)
    
    for video_key, video_data in VIDEO_TEST_DATA.items():
        success = test_video(video_key, video_data)
        if success:
            success_count += 1
    
    # Final summary
    print(f"\n{'='*60}")
    print("📊 TEST SUMMARY")
    print(f"{'='*60}")
    print(f"Success rate: {success_count}/{total_count} videos")
    
    if success_count == total_count:
        print("✅ All tests passed - AI model working correctly")
        print("🔍 If your project summaries are brief, the issue is in the video analysis pipeline")
    elif success_count == 0:
        print("❌ All tests failed - there's an issue with AI model or configuration")  
        print("🔧 Check if Ollama is running and model is available")
    else:
        print("⚠️ Mixed results - some content types work better than others")
    
    print(f"\n💡 RECOMMENDATION:")
    if success_count > 0:
        print("   - Compare the detailed outputs above with your project's AI summaries")
        print("   - If this script produces detailed summaries but your project doesn't,")
        print("     the issue is in your video analysis pipeline, not the AI model")
        print("   - Check prompt building in video_analyzer.py _generate_ollama_summary()")
    else:
        print("   - Check Ollama service is running: ollama serve")
        print("   - Verify model is available: ollama list")
        print("   - Test manually: ollama run qwen2.5:14b")
    
    print(f"\n🏁 Test completed!")

if __name__ == "__main__":
    main()