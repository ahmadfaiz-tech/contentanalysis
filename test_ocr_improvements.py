import sys
import os
sys.path.insert(0, 'src')

from analyzers.video_analyzer import VideoAnalyzer

print("Testing OCR Improvements for DMA Islam Video...")
print("=" * 50)

try:
    # Initialize video analyzer
    analyzer = VideoAnalyzer()
    print(f"✅ OCR Backend: {analyzer.ocr_backend}")
    print(f"✅ OCR Reader: {type(analyzer.ocr_reader)}")
    
    # Test with DMA Islam test video
    video_path = "tests/samples/videos/dma islam test audio and subs.mp4"
    
    if os.path.exists(video_path):
        print(f"✅ Testing with video: {video_path}")
        print(f"📁 File size: {os.path.getsize(video_path) / (1024*1024):.2f} MB")
        
        # Run analysis with improved settings
        print("\n🚀 Starting improved OCR analysis...")
        result = analyzer.analyze_video(video_path)
        
        if "error" in result:
            print(f"❌ Error: {result['error']}")
        else:
            print(f"\n✅ Analysis successful!")
            print(f"📊 Category: {result.get('category', 'N/A')}")
            print(f"🎯 Objects: {result.get('detected_objects', [])}")
            
            extracted_texts = result.get('extracted_texts', [])
            print(f"\n📝 Extracted Texts ({len(extracted_texts)} total):")
            print("-" * 40)
            
            for i, text in enumerate(extracted_texts, 1):
                print(f"{i:2d}. {text}")
            
            # Compare with expected results
            print(f"\n🔍 Analysis Summary:")
            print(f"   - Total texts extracted: {len(extracted_texts)}")
            print(f"   - Expected texts (from manual): ~66")
            print(f"   - Coverage: {len(extracted_texts)/66*100:.1f}%")
            
            # Check for key expected phrases
            expected_phrases = [
                "ADA BOCAH KATA",
                "PERKATAAN FUCK", 
                "LUCAHLAH MANA ADA",
                "FUCK TAK LUCAH",
                "PERKATAAN YANG PALING",
                "PALING AKADEMIK SEKALI",
                "PERTAMA FUCK F-U-C-K",
                "SEBAB KE-2",
                "ADA 1,000 MAKSUD",
                "BERGANTUNG KEPADA KONTEKS",
                "BOCAH BOLEH JADI",
                "MAKSUD BUDAK BUDAK",
                "ATAUPUN TAK MATANG",
                "CONTOH AKU CAKAP",
                "OH NASI GORENG",
                "NI BOCAH AH",
                "FUCK ADA 1,000 MAKSUD",
                "FUCK HANYA LUCAH",
                "STOP FUCKING AROUND",
                "BELAJAR BAHASA"
            ]
            
            print(f"\n🎯 Key Phrase Detection:")
            print("-" * 40)
            
            found_count = 0
            for phrase in expected_phrases:
                found = False
                for text in extracted_texts:
                    if phrase.lower() in text.lower() or text.lower() in phrase.lower():
                        found = True
                        break
                
                status = "✅" if found else "❌"
                print(f"{status} {phrase}")
                if found:
                    found_count += 1
            
            print(f"\n📊 Key Phrase Coverage: {found_count}/{len(expected_phrases)} ({found_count/len(expected_phrases)*100:.1f}%)")
            
    else:
        print(f"❌ Video file not found: {video_path}")
        
except Exception as e:
    print(f"❌ Error: {e}")
    import traceback
    traceback.print_exc()

print("\n" + "=" * 50)
print("Test completed!")
