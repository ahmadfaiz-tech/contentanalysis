#!/usr/bin/env python
"""Test enhanced detailed summary generation"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from loguru import logger
import ollama

def test_enhanced_summary():
    """Test the new detailed summary prompts"""
    
    logger.info("=" * 70)
    logger.info("Testing Enhanced Detailed Summary Generation")
    logger.info("=" * 70)
    
    # Test data similar to "bila ego lagi penting.mp4"
    sample_data = {
        'category': 'people',
        'duration': 119.0,
        'objects': ['man speaking', 'video with captions', 'breaking news video'],
        'transcript': 'Aku paling menyampah dengan orang yang tak tutup aurat pakai seksi Tapi bila orang cakap sesuatu dekat dia, dia cakap Hanya Allah boleh hukum saya. Kalau kau tak nak orang judge kau, kau janganlah buat benda-benda yang membuat orang judge kau.',
        'texts': ['AKU PALING MENYAMPAH', 'DENGAN ORANG YANG', 'TAK TUTUP AURAT']
    }
    
    # Build enhanced prompt
    detailed_prompt = f"""ANALISIS KOMPREHENSIF KANDUNGAN VIDEO UNTUK PENYELIDIKAN:

Sila berikan analisis mendalam terhadap video ini untuk tujuan akademik dan penelitian kandungan media.

**DATA VIDEO:**
- Kategori: {sample_data['category']}
- Durasi: {sample_data['duration']:.1f} saat
- Objek dikesan: {', '.join(sample_data['objects'])}
- Teks OCR: {', '.join(sample_data['texts'])}

**TRANSKRIP AUDIO:**
{sample_data['transcript']}

**TUGASAN ANALISIS:**
Berikan analisis berstruktur dalam Bahasa Melayu yang merangkumi:
1. **Topik utama** yang dibincangkan
2. **Isi kandungan detail** dan poin-poin penting
3. **Analisis audio/perbualan** dan gaya penyampaian
4. **Konteks dan latar belakang** 
5. **Kesimpulan dan nilai informatif**

Setiap seksyen hendaklah 2-3 ayat dan berdasarkan data sebenar.

ANALISIS BERSTRUKTUR:
"""
    
    logger.info("\n🧪 Testing Enhanced Detailed Summary with qwen2.5:14b")
    logger.info(f"📊 Test data: {sample_data['duration']:.1f}s video, {len(sample_data['transcript'])} char transcript")
    
    try:
        response = ollama.generate(
            model="qwen2.5:14b",
            prompt=detailed_prompt,
            options={
                "temperature": 0.2,
                "num_predict": 2000,  # Allow longer response
                "top_p": 0.9,
                "stop": ["END_ANALYSIS", "###"]
            }
        )
        
        if response and 'response' in response:
            result = response['response'].strip()
            
            # Check for refusal
            if any(word in result.lower() for word in ['cannot', 'tidak dapat', 'inappropriate', 'tidak sesuai']):
                logger.error("❌ Model refused to analyze")
                logger.error(f"Response: {result}")
            else:
                logger.success("✅ Enhanced detailed summary generated successfully!")
                logger.info("\n📄 ENHANCED SUMMARY:")
                logger.info("-" * 50)
                print(result)
                logger.info("-" * 50)
                
                # Analyze quality
                word_count = len(result.split())
                paragraph_count = len([p for p in result.split('\n') if p.strip()])
                
                logger.info(f"\n📊 Summary Quality Analysis:")
                logger.info(f"   📝 Word count: {word_count} words")
                logger.info(f"   📄 Paragraphs/sections: {paragraph_count}")
                logger.info(f"   📏 Length improvement: {'Excellent' if word_count > 100 else 'Good' if word_count > 50 else 'Short'}")
                
                # Check for structure
                has_structure = any(marker in result for marker in ['**', '1.', '2.', 'TOPIK', 'ISI', 'ANALISIS'])
                logger.info(f"   🏗️ Structured format: {'✅ Yes' if has_structure else '❌ No'}")
                
        else:
            logger.error("❌ No response received")
            
    except Exception as e:
        logger.error(f"❌ Error: {e}")
    
    logger.info("\n" + "=" * 70)
    logger.info("Test completed!")
    logger.info("=" * 70)

if __name__ == "__main__":
    test_enhanced_summary()