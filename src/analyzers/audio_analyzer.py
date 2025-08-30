#!/usr/bin/env python3
"""
Audio Analysis Module for Content Analysis System
Handles audio content classification, speech-to-text, and lyrics extraction
"""

import os
import json
import tempfile
import requests
import hashlib
import time
from typing import Dict, List, Tuple, Optional, Any
from pathlib import Path

from loguru import logger

# Try to import Ollama for AI summaries
try:
    import ollama
    OLLAMA_AVAILABLE = True
    logger.info("Ollama available for AI summary generation")
except ImportError:
    OLLAMA_AVAILABLE = False
    logger.warning("Ollama not available - AI summaries will not be generated")

# Try to import audio processing libraries
try:
    import librosa
    import numpy as np
    LIBROSA_AVAILABLE = True
    logger.info("Librosa loaded successfully for audio feature extraction")
except ImportError as e:
    LIBROSA_AVAILABLE = False
    logger.warning(f"Librosa not available: {e}. Audio classification will be limited")

# Try to import MoviePy for audio extraction
try:
    from moviepy import VideoFileClip
    MOVIEPY_AVAILABLE = True
    logger.info("MoviePy available for audio extraction")
except ImportError as e:
    MOVIEPY_AVAILABLE = False
    logger.warning(f"MoviePy not available: {e}. Audio extraction will use ffmpeg fallback")
except Exception as e:
    MOVIEPY_AVAILABLE = False
    logger.warning(f"MoviePy import failed: {e}. Using ffmpeg fallback for audio extraction")

# Try to import Whisper for speech-to-text
WHISPER_AVAILABLE = False
try:
    import whisper
    WHISPER_AVAILABLE = True
    logger.info("Whisper loaded successfully for speech-to-text")
except ImportError as e:
    WHISPER_AVAILABLE = False
    logger.warning(f"Whisper not available: {e}. Will try alternative speech-to-text")

# Try to import SpeechRecognition as fallback
SPEECHRECOGNITION_AVAILABLE = False
try:
    import speech_recognition as sr
    SPEECHRECOGNITION_AVAILABLE = True
    logger.info("SpeechRecognition loaded successfully as STT fallback")
except ImportError as e:
    SPEECHRECOGNITION_AVAILABLE = False
    logger.warning(f"SpeechRecognition not available: {e}. Limited STT options")

# Advanced audio analysis libraries
ADVANCED_AUDIO_AVAILABLE = False
try:
    logger.info("✓ Attempting to import advanced audio analysis libraries...")
    
    import librosa
    import soundfile
    import resampy
    import pyAudioAnalysis
    
    logger.info("✓ Advanced audio libraries imported successfully:")
    logger.info(f"   • Librosa: {librosa.__version__}")
    logger.info(f"   • SoundFile: {soundfile.__version__}")
    logger.info(f"   • Resampy: {resampy.__version__}")
    logger.info(f"   • PyAudioAnalysis: {pyAudioAnalysis.__version__}")
    
    ADVANCED_AUDIO_AVAILABLE = True
    logger.info("✓ Using advanced audio analysis with multiple engines")
    
except ImportError as e:
    ADVANCED_AUDIO_AVAILABLE = False
    logger.warning(f"⚠️ Advanced audio libraries not available: {e}")
    logger.info("✓ Will use basic audio analysis fallback")
except Exception as e:
    ADVANCED_AUDIO_AVAILABLE = False
    logger.warning(f"⚠️ Advanced audio libraries test failed: {e}")
    logger.info("✓ Will use basic audio analysis fallback")


class AudioAnalyzer:
    """Advanced audio analysis for music vs speech classification and content extraction"""
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        self.whisper_model = None
        self.sr_recognizer = None
        self.advanced_audio_available = ADVANCED_AUDIO_AVAILABLE
        
        # Load configuration
        if config is None:
            config = self._load_config()
        self.config = config
        
        self._initialize_models()
        
        # Advanced audio classification thresholds
        self.music_tempo_threshold = (60, 180)  # BPM range for music
        self.speech_zero_crossing_threshold = 0.05  # Speech has higher ZCR
        self.music_spectral_rolloff_threshold = 4000  # Music has higher frequencies
        self.music_spectral_bandwidth_threshold = 2000  # Music has wider bandwidth
        
        # Advanced audio feature thresholds
        self.music_mfcc_variance_threshold = 0.8  # Music has more MFCC variance
        self.speech_spectral_centroid_threshold = 2000  # Speech typically lower centroid
        self.music_harmonic_ratio_threshold = 0.3  # Music has more harmonic content
        
        # Audio classification classes
        self.music_classes = [
            'Music', 'Musical instrument', 'Piano', 'Guitar', 'Drum', 'Singing',
            'Song', 'Pop music', 'Rock music', 'Electronic music', 'Dance music',
            'Hip hop music', 'Country music', 'Jazz', 'Classical music', 'Opera',
            'Background music', 'Theme music', 'Instrumental', 'Vocal music'
        ]
        
        self.speech_classes = [
            'Speech', 'Male speech, man speaking', 'Female speech, woman speaking',
            'Child speech, kid speaking', 'Conversation', 'Narration, monologue',
            'Baby cry, infant cry', 'Screaming', 'Whispering', 'Laughter',
            'Speech synthesizer', 'Podcast', 'Radio', 'Television', 'Lecture',
            'Interview', 'Presentation', 'Call center', 'Voice message'
        ]
        
    def _initialize_models(self):
        """Initialize advanced audio analysis and speech-to-text models"""
        try:
            # Initialize advanced audio analysis models
            if self.advanced_audio_available:
                logger.info("✓ Initializing advanced audio analysis models...")
                
                # Test advanced audio libraries
                try:
                    import librosa
                    import soundfile
                    import resampy
                    import pyAudioAnalysis
                    
                    logger.success("✓ Advanced audio analysis models initialized successfully")
                    logger.info("✓ Using multi-engine audio analysis:")
                    logger.info("   • Librosa: Spectral analysis, tempo detection, MFCC features")
                    logger.info("   • SoundFile: High-quality audio I/O")
                    logger.info("   • Resampy: Audio resampling")
                    logger.info("   • PyAudioAnalysis: Advanced audio classification")
                    
                except Exception as audio_error:
                    logger.error(f"✗ Advanced audio models failed: {audio_error}")
                    self.advanced_audio_available = False
                    logger.warning("✗ Falling back to basic audio analysis")
            else:
                logger.info("✓ Using basic audio analysis with enhanced heuristics")
            
            # Initialize Whisper model for speech-to-text (preferred)
            if WHISPER_AVAILABLE:
                logger.info("Initializing Whisper model...")
                self.whisper_model = whisper.load_model("small")  # Better accuracy for Malay speech
                logger.success("Whisper small model loaded successfully")
            
            # Initialize SpeechRecognition as fallback
            if SPEECHRECOGNITION_AVAILABLE:
                logger.info("Initializing SpeechRecognition...")
                self.sr_recognizer = sr.Recognizer()
                logger.success("SpeechRecognition initialized successfully")
                
        except Exception as e:
            logger.error(f"Failed to initialize models: {e}")
            self.yamnet_model = None
            self.yamnet_class_names = None
            self.whisper_model = None
            self.sr_recognizer = None
    
    def analyze_audio(self, video_path: str) -> Dict[str, Any]:
        """
        Comprehensive audio analysis of video file
        
        Args:
            video_path: Path to video file
            
        Returns:
            Dictionary containing audio analysis results
        """
        logger.info(f"🎵 Starting audio analysis for: {video_path}")
        
        # Step 1: Check if video has audio
        has_audio, audio_info = self._check_audio_presence(video_path)
        if not has_audio:
            return {
                "has_audio": False,
                "audio_type": "none",
                "content": {},
                "error": "No audio track found in video"
            }
        
        # Step 2: Extract audio from video
        audio_path = self._extract_audio(video_path)
        if not audio_path:
            logger.warning("Audio extraction failed, trying direct video processing as audio file...")
            return self._analyze_video_directly(video_path)
        
        try:
            # Step 3: Classify audio type (music vs speech)
            audio_type, classification_confidence = self._classify_audio_type(audio_path)
            logger.info(f"✓ Audio classified as: {audio_type} (confidence: {classification_confidence:.2f})")
            
            # Step 4: Process based on audio type
            content = {}
            processing_error = None
            
            if audio_type == "speech":
                content, processing_error = self._process_speech_audio(audio_path)
            elif audio_type == "music":
                content, processing_error = self._process_music_audio(audio_path)
            elif audio_type == "mixed":
                # Handle mixed content (speech + music)
                speech_content, _ = self._process_speech_audio(audio_path)
                music_content, _ = self._process_music_audio(audio_path)
                content = {
                    "speech": speech_content,
                    "music": music_content,
                    "primary_type": "speech" if len(speech_content.get("transcript", "")) > len(music_content.get("lyrics", "")) else "music"
                }
            else:
                content = {"message": "Audio type could not be determined"}
            
            result = {
                "has_audio": True,
                "audio_type": audio_type,
                "classification_confidence": classification_confidence,
                "content": content,
                "audio_info": audio_info,
                "processing_time": 0.0  # Will be calculated by caller
            }
            
            if processing_error:
                result["processing_error"] = processing_error
                
            logger.success(f"✓ Audio analysis completed for {audio_type} content")
            return result
            
        except Exception as e:
            logger.error(f"Audio analysis failed: {e}")
            return {
                "has_audio": True,
                "audio_type": "unknown",
                "content": {},
                "error": f"Audio analysis failed: {str(e)}"
            }
        finally:
            # Cleanup temporary audio file
            if audio_path and os.path.exists(audio_path):
                try:
                    os.unlink(audio_path)
                    logger.debug(f"Cleaned up temporary audio file: {audio_path}")
                except:
                    pass
    
    def analyze_pure_audio(self, audio_path: str) -> Dict[str, Any]:
        """
        Analyze pure audio files (.mp3, .wav, etc.) directly without video extraction
        
        Args:
            audio_path: Path to audio file (not video)
            
        Returns:
            Dictionary containing audio analysis results
        """
        logger.info(f"🎵 Starting pure audio analysis for: {audio_path}")
        
        # Validate that the file exists
        if not os.path.exists(audio_path):
            return {
                "has_audio": False,
                "audio_type": "none", 
                "content": {},
                "error": f"Audio file not found: {audio_path}"
            }
        
        try:
            # Step 1: Classify audio type (music vs speech)
            audio_type, classification_confidence = self._classify_audio_type(audio_path)
            logger.info(f"✓ Audio classified as: {audio_type} (confidence: {classification_confidence:.2f})")
            
            # Step 2: Process based on audio type and confidence
            content = {}
            processing_error = None
            
            # For low confidence classifications, process as mixed content
            if classification_confidence < 0.75:
                logger.info(f"✓ Low confidence ({classification_confidence:.2f}), processing as mixed content...")
                speech_content, speech_error = self._process_speech_audio(audio_path)
                music_content, music_error = self._process_music_audio(audio_path)
                
                content = {
                    "mixed_content": True,
                    "classification_confidence": classification_confidence,
                    "speech_analysis": speech_content if not speech_error else {"error": speech_error},
                    "music_analysis": music_content if not music_error else {"error": music_error}
                }
                
                # Prefer speech if we got good transcript
                if not speech_error and speech_content.get("transcript") and len(speech_content["transcript"].strip()) > 10:
                    content["primary_content"] = "speech"
                    logger.info("✓ Mixed content: Speech analysis produced good results, using as primary")
                else:
                    content["primary_content"] = "music"
                    logger.info("✓ Mixed content: Using music analysis as primary")
                    
            elif audio_type.lower() == "speech":
                content, processing_error = self._process_speech_audio(audio_path)
            elif audio_type.lower() == "music":
                content, processing_error = self._process_music_audio(audio_path)
                
                # If music processing fails or returns no useful content, try speech as fallback
                if (processing_error or 
                    not content.get("lyrics") or 
                    content.get("song_title") == "Unknown"):
                    logger.info("✓ Music processing incomplete, attempting speech fallback...")
                    speech_content, speech_error = self._process_speech_audio(audio_path)
                    
                    if not speech_error and speech_content.get("transcript"):
                        # Add speech content to music result
                        content["speech_fallback"] = speech_content
                        logger.info(f"✓ Speech fallback successful: {len(speech_content['transcript'])} chars extracted")
                        if processing_error:
                            processing_error = None  # Clear music error since we got speech
            else:
                # Mixed or unknown content - try both approaches
                speech_content, speech_error = self._process_speech_audio(audio_path)
                music_content, music_error = self._process_music_audio(audio_path)
                
                content = {
                    "speech_analysis": speech_content if not speech_error else {"error": speech_error},
                    "music_analysis": music_content if not music_error else {"error": music_error}
                }
            
            # Step 3: Generate AI summary for audio content
            malay_summary = self._generate_audio_ai_summary(content, audio_type, classification_confidence, audio_path)
            
            # Step 4: Calculate file hash for deduplication
            file_hash = self._calculate_file_hash(audio_path)
            
            # Step 5: Build result
            result = {
                "has_audio": True,
                "audio_type": audio_type,
                "classification_confidence": classification_confidence,
                "content": content,
                "malay_summary": malay_summary,
                "file_hash": file_hash,
                "file_path": audio_path
            }
            
            if processing_error:
                result["processing_warning"] = processing_error
            
            logger.success(f"✓ Pure audio analysis completed for {audio_type} content")
            return result
            
        except Exception as e:
            logger.error(f"✗ Pure audio analysis failed: {str(e)}")
            return {
                "has_audio": True,
                "audio_type": "unknown",
                "content": {},
                "error": f"Pure audio analysis failed: {str(e)}"
            }
    
    def _analyze_video_directly(self, video_path: str) -> Dict[str, Any]:
        """
        Analyze video file directly as audio input when extraction fails
        Fallback method that treats video file as audio file for direct processing
        
        Args:
            video_path: Path to video file to process as audio
            
        Returns:
            Dictionary containing audio analysis results
        """
        logger.info(f"🎵 Starting direct video-as-audio analysis for: {video_path}")
        
        try:
            # Step 1: Classify audio type (music vs speech) - works with video files
            audio_type, classification_confidence = self._classify_audio_type(video_path)
            logger.info(f"✓ Video audio classified as: {audio_type} (confidence: {classification_confidence:.2f})")
            
            # Step 2: Process based on audio type and confidence
            content = {}
            processing_error = None
            
            # For low confidence classifications, process as mixed content
            if classification_confidence < 0.75:
                logger.info(f"✓ Low confidence ({classification_confidence:.2f}), processing as mixed content...")
                speech_content, speech_error = self._process_speech_audio(video_path)
                music_content, music_error = self._process_music_audio(video_path)
                
                content = {
                    "mixed_content": True,
                    "classification_confidence": classification_confidence,
                    "speech_analysis": speech_content if not speech_error else {"error": speech_error},
                    "music_analysis": music_content if not music_error else {"error": music_error}
                }
                
                # Prefer speech if we got good transcript
                if not speech_error and speech_content.get("transcript") and len(speech_content["transcript"].strip()) > 10:
                    content["primary_content"] = "speech"
                    logger.info("✓ Mixed content: Speech analysis produced good results, using as primary")
                else:
                    content["primary_content"] = "music"
                    logger.info("✓ Mixed content: Using music analysis as primary")
                    
            elif audio_type.lower() == "speech":
                content, processing_error = self._process_speech_audio(video_path)
            elif audio_type.lower() == "music":
                content, processing_error = self._process_music_audio(video_path)
                
                # Add speech fallback for music if no music identification achieved
                if not processing_error and not content.get("song_title") and not content.get("artist"):
                    logger.info("✓ Music processing didn't identify song, trying speech fallback...")
                    speech_content, speech_error = self._process_speech_audio(video_path)
                    if not speech_error and speech_content.get("transcript"):
                        content["speech_fallback"] = speech_content
                        logger.info("✓ Speech fallback successful for music content")
            else:
                # Unknown or mixed - try both
                logger.info("✓ Unknown audio type, trying both speech and music processing...")
                speech_content, speech_error = self._process_speech_audio(video_path)
                if speech_error:
                    content, processing_error = self._process_music_audio(video_path)
                else:
                    content = speech_content
                    
            # Build response
            result = {
                "has_audio": True,
                "audio_type": audio_type,
                "content": content
            }
            
            if processing_error:
                result["error"] = processing_error
            
            return result
            
        except Exception as e:
            logger.error(f"Direct video analysis failed: {e}")
            return {
                "has_audio": True,
                "audio_type": "unknown",
                "content": {},
                "error": f"Direct video analysis failed: {str(e)}"
            }
    
    def _calculate_file_hash(self, file_path: str) -> str:
        """Calculate MD5 hash of file for deduplication"""
        try:
            hash_md5 = hashlib.md5()
            with open(file_path, "rb") as f:
                for chunk in iter(lambda: f.read(4096), b""):
                    hash_md5.update(chunk)
            return hash_md5.hexdigest()
        except Exception as e:
            logger.warning(f"Failed to calculate file hash: {e}")
            return "unknown"
            
    def _preprocess_audio_for_transcription(self, audio_path: str) -> str:
        """Basic audio preprocessing to improve transcription quality"""
        try:
            import tempfile
            import soundfile as sf
            from scipy.signal import wiener
            
            logger.debug("✓ Preprocessing audio for better transcription...")
            
            # Load audio
            audio_data, sample_rate = sf.read(audio_path)
            
            # Convert stereo to mono if needed
            if len(audio_data.shape) > 1:
                audio_data = np.mean(audio_data, axis=1)
                logger.debug("✓ Converted stereo to mono")
            
            # Normalize audio levels (prevent clipping and boost quiet audio)
            if np.max(np.abs(audio_data)) > 0:
                audio_data = audio_data / np.max(np.abs(audio_data)) * 0.9
                logger.debug("✓ Normalized audio levels")
            
            # Basic noise reduction using Wiener filter (if scipy available)
            try:
                audio_data = wiener(audio_data, noise=0.1)
                logger.debug("✓ Applied basic noise reduction")
            except:
                logger.debug("✓ Noise reduction skipped (scipy not available)")
            
            # Save preprocessed audio to temp file
            with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as tmp_file:
                sf.write(tmp_file.name, audio_data, sample_rate)
                logger.debug(f"✓ Saved preprocessed audio to: {tmp_file.name}")
                return tmp_file.name
                
        except Exception as e:
            logger.warning(f"Audio preprocessing failed, using original: {e}")
            return audio_path
    
    def _load_yamnet_class_names(self) -> List[str]:
        """Load YAMNet class names"""
        try:
            # YAMNet uses AudioSet ontology with 521 classes
            # For simplicity, we'll use a subset focused on music/speech
            return [
                'Music', 'Musical instrument', 'Piano', 'Guitar', 'Drum', 'Singing',
                'Song', 'Pop music', 'Rock music', 'Electronic music', 'Dance music',
                'Hip hop music', 'Country music', 'Jazz', 'Classical music', 'Opera',
                'Background music', 'Theme music', 'Speech', 'Male speech, man speaking', 
                'Female speech, woman speaking', 'Child speech, kid speaking', 'Conversation', 
                'Narration, monologue', 'Baby cry, infant cry', 'Screaming', 'Whispering',
                'Laughter', 'Speech synthesizer', 'Podcast', 'Radio', 'Television'
            ]
        except:
            return ['Music', 'Speech', 'Unknown']
    
    def _check_audio_presence(self, video_path: str) -> Tuple[bool, Dict[str, Any]]:
        """Check if video file has audio track and get basic info"""
        audio_info = {}
        
        try:
            if MOVIEPY_AVAILABLE:
                clip = VideoFileClip(video_path)
                has_audio = clip.audio is not None
                if has_audio:
                    audio_info = {
                        "duration": clip.audio.duration,
                        "fps": getattr(clip.audio, 'fps', 'unknown')
                    }
                clip.close()
                return has_audio, audio_info
            else:
                # Fallback: Use ffprobe to check audio
                import subprocess
                result = subprocess.run([
                    'ffprobe', '-v', 'quiet', '-select_streams', 'a:0', 
                    '-show_entries', 'stream=codec_name,duration', 
                    '-of', 'csv=p=0', video_path
                ], capture_output=True, text=True, timeout=10)
                
                if result.returncode == 0 and result.stdout.strip():
                    codec_info = result.stdout.strip().split(',')
                    audio_info = {
                        "codec": codec_info[0] if codec_info else "unknown",
                        "duration": float(codec_info[1]) if len(codec_info) > 1 and codec_info[1] != 'N/A' else 0
                    }
                    return True, audio_info
                
        except Exception as e:
            logger.debug(f"Audio presence check failed: {e}")
            
        return False, {}
    
    def _extract_audio(self, video_path: str) -> Optional[str]:
        """Extract audio from video file"""
        temp_audio_path = None
        
        try:
            # Create temporary WAV file
            with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as tmp_file:
                temp_audio_path = tmp_file.name
            
            if MOVIEPY_AVAILABLE:
                logger.debug("Extracting audio using MoviePy...")
                clip = VideoFileClip(video_path)
                if clip.audio is None:
                    clip.close()
                    return None
                    
                # Extract audio with specific parameters for better processing
                audio_clip = clip.audio
                audio_clip.write_audiofile(
                    temp_audio_path, 
                    codec='pcm_s16le',  # WAV format
                    ffmpeg_params=['-ac', '1', '-ar', '16000'],  # Mono, 16kHz for speech recognition
                    verbose=False, 
                    logger=None
                )
                clip.close()
                audio_clip.close()
                
            else:
                # Fallback: Use ffmpeg directly
                logger.debug("Extracting audio using ffmpeg...")
                import subprocess
                result = subprocess.run([
                    'ffmpeg', '-i', video_path, 
                    '-vn',  # No video
                    '-acodec', 'pcm_s16le',  # WAV format
                    '-ac', '1',  # Mono
                    '-ar', '16000',  # 16kHz sample rate
                    '-y',  # Overwrite output file
                    temp_audio_path
                ], capture_output=True, timeout=60)
                
                if result.returncode != 0:
                    logger.error(f"ffmpeg audio extraction failed: {result.stderr.decode()}")
                    return None
            
            if os.path.exists(temp_audio_path) and os.path.getsize(temp_audio_path) > 0:
                logger.debug(f"Audio extracted successfully: {temp_audio_path}")
                return temp_audio_path
            else:
                logger.error("Audio extraction failed - empty or missing file")
                return None
                
        except Exception as e:
            logger.error(f"Audio extraction failed: {e}")
            if temp_audio_path and os.path.exists(temp_audio_path):
                try:
                    os.unlink(temp_audio_path)
                except:
                    pass
            return None
    
    def _classify_audio_type(self, audio_path: str) -> Tuple[str, float]:
        """
        Classify audio as music, speech, or mixed content using advanced ensemble approach
        
        Returns:
            Tuple of (audio_type, confidence_score)
        """
        logger.info(f"✓ === STARTING ADVANCED AUDIO TYPE CLASSIFICATION ===")
        logger.info(f"✓ Audio file: {audio_path}")
        
        # Method 1: Advanced multi-engine classification (highest priority)
        logger.info(f"✓ === METHOD 1: Advanced Multi-Engine Classification ===")
        if self.advanced_audio_available:
            logger.info(f"✓ Advanced audio engines available - attempting classification...")
            advanced_result = self._classify_with_advanced_engines(audio_path)
            if advanced_result[0] != "unknown":
                logger.success(f"✓ Advanced classification successful: {advanced_result[0]} (confidence: {advanced_result[1]:.3f})")
                logger.info(f"✓ === CLASSIFICATION COMPLETE - Using advanced result ===")
                return advanced_result
            else:
                logger.warning(f"✗ Advanced classification failed or returned unknown result")
        else:
            logger.warning(f"✗ Advanced audio engines not available")
        
        # Method 2: PyAudioAnalysis classification
        logger.info(f"✓ === METHOD 2: PyAudioAnalysis Classification ===")
        try:
            import pyAudioAnalysis
            pyaudio_result = self._classify_with_pyaudio_analysis(audio_path)
            if pyaudio_result[0] != "unknown":
                logger.success(f"✓ PyAudioAnalysis successful: {pyaudio_result[0]} (confidence: {pyaudio_result[1]:.3f})")
                logger.info(f"✓ === CLASSIFICATION COMPLETE - Using PyAudioAnalysis result ===")
                return pyaudio_result
            else:
                logger.warning(f"✗ PyAudioAnalysis failed or returned unknown result")
        except ImportError:
            logger.warning(f"✗ PyAudioAnalysis not available - skipping")
        
        # Method 3: Enhanced spectral analysis (if librosa available)
        logger.info(f"✓ === METHOD 3: Enhanced Spectral Analysis Classification ===")
        if LIBROSA_AVAILABLE:
            logger.info(f"✓ Librosa is available - attempting enhanced spectral analysis...")
            spectral_result = self._classify_with_enhanced_spectral_analysis(audio_path)
            if spectral_result[0] != "unknown":
                logger.success(f"✓ Enhanced spectral analysis successful: {spectral_result[0]} (confidence: {spectral_result[1]:.3f})")
                logger.info(f"✓ === CLASSIFICATION COMPLETE - Using enhanced spectral result ===")
                return spectral_result
            else:
                logger.warning(f"✗ Enhanced spectral analysis failed or returned unknown result")
        else:
            logger.warning(f"✗ Librosa not available - skipping enhanced spectral analysis")
        
        # Method 4: Simple frequency analysis (if scipy available)
        logger.info(f"✓ === METHOD 4: Simple Frequency Analysis ===")
        try:
            import scipy.io.wavfile
            frequency_result = self._classify_with_frequency_analysis(audio_path)
            if frequency_result[0] != "unknown":
                logger.success(f"✓ Frequency analysis successful: {frequency_result[0]} (confidence: {frequency_result[1]:.3f})")
                logger.info(f"✓ === CLASSIFICATION COMPLETE - Using frequency analysis result ===")
                return frequency_result
            else:
                logger.warning(f"✗ Frequency analysis failed or returned unknown result")
        except ImportError:
            logger.warning(f"✗ SciPy not available - skipping frequency analysis")
        
        # Method 5: Enhanced heuristics fallback
        logger.info(f"✓ === METHOD 5: Enhanced Heuristics Classification (FINAL FALLBACK) ===")
        logger.info(f"✗ Using enhanced heuristics as final fallback method...")
        heuristic_result = self._classify_with_enhanced_heuristics(audio_path)
        logger.success(f"✓ Enhanced heuristics result: {heuristic_result[0]} (confidence: {heuristic_result[1]:.3f})")
        logger.info(f"✓ === CLASSIFICATION COMPLETE - Using enhanced heuristics result ===")
        return heuristic_result
    
    def _classify_with_advanced_engines(self, audio_path: str) -> Tuple[str, float]:
        """Classify audio using advanced multi-engine approach (Librosa + PyAudioAnalysis + Enhanced Features)"""
        try:
            logger.info("🎯 === ADVANCED MULTI-ENGINE CLASSIFICATION START ===")
            logger.info("🎯 Using advanced audio analysis engines for classification...")
            
            # Load audio with librosa
            y, sr = librosa.load(audio_path, sr=22050, duration=30)
            logger.info(f"🎯 Audio loaded: {len(y)} samples at {sr}Hz")
            
            if len(y) == 0:
                logger.error("🎯 Empty audio data - cannot perform analysis")
                return "unknown", 0.0
            
            # === ADVANCED FEATURE EXTRACTION ===
            logger.info("🎯 === EXTRACTING ADVANCED AUDIO FEATURES ===")
            
            # 1. Spectral Features
            spectral_centroid = np.mean(librosa.feature.spectral_centroid(y=y, sr=sr))
            spectral_rolloff = np.mean(librosa.feature.spectral_rolloff(y=y, sr=sr))
            spectral_bandwidth = np.mean(librosa.feature.spectral_bandwidth(y=y, sr=sr))
            spectral_contrast = np.mean(librosa.feature.spectral_contrast(y=y, sr=sr))
            
            # 2. MFCC Features
            mfcc = librosa.feature.mfcc(y=y, sr=sr, n_mfcc=13)
            mfcc_mean = np.mean(mfcc, axis=1)
            mfcc_var = np.var(mfcc, axis=1)
            mfcc_variance = np.mean(mfcc_var)
            
            # 3. Rhythm Features
            tempo, _ = librosa.beat.beat_track(y=y, sr=sr)
            onset_strength = np.mean(librosa.onset.onset_strength(y=y, sr=sr))
            
            # 4. Harmonic Features
            harmonic = librosa.effects.harmonic(y)
            harmonic_ratio = np.mean(harmonic) / (np.mean(harmonic) + np.mean(y - harmonic) + 1e-10)
            
            # 5. Zero Crossing Rate
            zcr = np.mean(librosa.feature.zero_crossing_rate(y))
            
            # 6. Root Mean Square Energy
            rms = np.mean(librosa.feature.rms(y=y))
            
            logger.info(f"🎯 === ADVANCED FEATURES EXTRACTED ===")
            logger.info(f"🎯 Spectral Centroid: {spectral_centroid:.1f} Hz")
            logger.info(f"🎯 Spectral Rolloff: {spectral_rolloff:.1f} Hz")
            logger.info(f"🎯 Spectral Bandwidth: {spectral_bandwidth:.1f} Hz")
            logger.info(f"🎯 MFCC Variance: {mfcc_variance:.4f}")
            logger.info(f"🎯 Tempo: {tempo:.1f} BPM")
            logger.info(f"🎯 Harmonic Ratio: {harmonic_ratio:.4f}")
            logger.info(f"🎯 Zero Crossing Rate: {zcr:.4f}")
            logger.info(f"🎯 RMS Energy: {rms:.4f}")
            
            # === ADVANCED CLASSIFICATION SCORING ===
            logger.info("🎯 === ADVANCED CLASSIFICATION SCORING ===")
            
            music_score = 0.0
            speech_score = 0.0
            scoring_details = []
            
            # 1. Tempo Analysis (Music has more regular tempo)
            if 60 <= tempo <= 180:
                music_score += 0.25
                scoring_details.append(f"🎵 MUSIC +0.25: Good tempo {tempo:.1f} BPM")
            else:
                speech_score += 0.15
                scoring_details.append(f"🎤 SPEECH +0.15: Irregular tempo {tempo:.1f} BPM")
            
            # 2. MFCC Variance (Music has more MFCC variance)
            if mfcc_variance > self.music_mfcc_variance_threshold:
                music_score += 0.20
                scoring_details.append(f"🎵 MUSIC +0.20: High MFCC variance {mfcc_variance:.4f}")
            else:
                speech_score += 0.15
                scoring_details.append(f"🎤 SPEECH +0.15: Low MFCC variance {mfcc_variance:.4f}")
            
            # 3. Harmonic Ratio (Music has more harmonic content)
            if harmonic_ratio > self.music_harmonic_ratio_threshold:
                music_score += 0.20
                scoring_details.append(f"🎵 MUSIC +0.20: High harmonic ratio {harmonic_ratio:.4f}")
            else:
                speech_score += 0.15
                scoring_details.append(f"🎤 SPEECH +0.15: Low harmonic ratio {harmonic_ratio:.4f}")
            
            # 4. Spectral Centroid (Music typically higher)
            if spectral_centroid > self.speech_spectral_centroid_threshold:
                music_score += 0.15
                scoring_details.append(f"🎵 MUSIC +0.15: High spectral centroid {spectral_centroid:.0f}Hz")
            else:
                speech_score += 0.20
                scoring_details.append(f"🎤 SPEECH +0.20: Low spectral centroid {spectral_centroid:.0f}Hz")
            
            # 5. Spectral Rolloff (Music has more high frequencies)
            if spectral_rolloff > self.music_spectral_rolloff_threshold:
                music_score += 0.20
                scoring_details.append(f"🎵 MUSIC +0.20: High spectral rolloff {spectral_rolloff:.0f}Hz")
            else:
                speech_score += 0.15
                scoring_details.append(f"🎤 SPEECH +0.15: Low spectral rolloff {spectral_rolloff:.0f}Hz")
            
            # 6. Zero Crossing Rate (Speech typically higher)
            if zcr > self.speech_zero_crossing_threshold:
                speech_score += 0.20
                scoring_details.append(f"🎤 SPEECH +0.20: High ZCR {zcr:.4f}")
            else:
                music_score += 0.15
                scoring_details.append(f"🎵 MUSIC +0.15: Low ZCR {zcr:.4f}")
            
            # === FINAL SCORING ===
            logger.info(f"🎯 === ADVANCED SCORING SUMMARY ===")
            logger.info(f"🎯 Music score: {music_score:.3f}")
            logger.info(f"🎯 Speech score: {speech_score:.3f}")
            
            for detail in scoring_details:
                logger.info(f"🎯 {detail}")
            
            total_score = music_score + speech_score
            if total_score > 0:
                if music_score > speech_score:
                    confidence = min(0.95, music_score / total_score + 0.1)
                    logger.success(f"🎯 ADVANCED RESULT: MUSIC (confidence: {confidence:.3f})")
                    logger.info(f"🎯 === ADVANCED CLASSIFICATION COMPLETE ===")
                    return "music", confidence
                else:
                    confidence = min(0.95, speech_score / total_score + 0.1)
                    logger.success(f"🎯 ADVANCED RESULT: SPEECH (confidence: {confidence:.3f})")
                    logger.info(f"🎯 === ADVANCED CLASSIFICATION COMPLETE ===")
                    return "speech", confidence
            
            logger.warning("🎯 No clear advanced indicators found")
            logger.info(f"🎯 === ADVANCED CLASSIFICATION COMPLETE ===")
            return "unknown", 0.0
            
        except Exception as e:
            logger.error(f"Advanced multi-engine classification failed: {e}")
            return "unknown", 0.0
    
    def _classify_with_enhanced_spectral_analysis(self, audio_path: str) -> Tuple[str, float]:
        """Enhanced classification using advanced spectral analysis with librosa"""
        try:
            logger.info("🔬 === SPECTRAL ANALYSIS DEBUG START ===")
            logger.info("🔬 Using spectral analysis for classification...")
            
            # Load audio file
            logger.info("🔬 Loading audio file for spectral analysis...")
            y, sr = librosa.load(audio_path, sr=22050, duration=30)  # Analyze first 30 seconds
            logger.info(f"🔬 Audio loaded: {len(y)} samples at {sr}Hz sample rate")
            
            if len(y) == 0:
                logger.error("🔬 Empty audio data - cannot perform spectral analysis")
                return "unknown", 0.0
            
            # Extract features
            logger.info("🔬 Extracting spectral features...")
            tempo, _ = librosa.beat.beat_track(y=y, sr=sr)
            zcr = np.mean(librosa.feature.zero_crossing_rate(y)[0])
            spectral_rolloff = np.mean(librosa.feature.spectral_rolloff(y=y, sr=sr)[0])
            spectral_centroid = np.mean(librosa.feature.spectral_centroid(y=y, sr=sr)[0])
            
            logger.info(f"🔬 === SPECTRAL FEATURES ===")
            logger.info(f"🔬 Tempo: {tempo:.1f} BPM")
            logger.info(f"🔬 Zero Crossing Rate: {zcr:.4f}")
            logger.info(f"🔬 Spectral Rolloff: {spectral_rolloff:.1f} Hz")
            logger.info(f"🔬 Spectral Centroid: {spectral_centroid:.1f} Hz")
            
            # Enhanced scoring algorithm
            music_score = 0.0
            speech_score = 0.0
            scoring_details = []
            
            # Tempo scoring (music has more regular tempo)
            logger.info(f"🔬 === TEMPO ANALYSIS ===")
            if 60 <= tempo <= 180:
                music_score += 0.4
                scoring_details.append(f"✓ MUSIC +0.4: Good tempo range ({tempo:.1f} BPM in 60-180)")
                logger.info(f"🎵 MUSIC INDICATOR: Good tempo {tempo:.1f} BPM in range 60-180 → +0.4")
            else:
                speech_score += 0.2
                scoring_details.append(f"🎤 SPEECH +0.2: Irregular tempo ({tempo:.1f} BPM outside 60-180)")
                logger.info(f"🎤 SPEECH INDICATOR: Irregular tempo {tempo:.1f} BPM outside range → +0.2")
            
            # Zero crossing rate (speech typically higher)
            logger.info(f"🔬 === ZERO CROSSING RATE ANALYSIS ===")
            if zcr > 0.05:
                speech_score += 0.3
                scoring_details.append(f"🎤 SPEECH +0.3: High zero crossing rate ({zcr:.4f} > 0.05)")
                logger.info(f"🎤 SPEECH INDICATOR: High ZCR {zcr:.4f} > 0.05 → +0.3")
            else:
                music_score += 0.3
                scoring_details.append(f"✓ MUSIC +0.3: Low zero crossing rate ({zcr:.4f} <= 0.05)")
                logger.info(f"🎵 MUSIC INDICATOR: Low ZCR {zcr:.4f} <= 0.05 → +0.3")
            
            # Spectral rolloff (music typically higher frequencies)
            logger.info(f"🔬 === SPECTRAL ROLLOFF ANALYSIS ===")
            if spectral_rolloff > 4000:
                music_score += 0.3
                scoring_details.append(f"✓ MUSIC +0.3: High spectral rolloff ({spectral_rolloff:.1f} Hz > 4000)")
                logger.info(f"🎵 MUSIC INDICATOR: High rolloff {spectral_rolloff:.1f}Hz > 4000 → +0.3")
            else:
                speech_score += 0.2
                scoring_details.append(f"🎤 SPEECH +0.2: Low spectral rolloff ({spectral_rolloff:.1f} Hz <= 4000)")
                logger.info(f"🎤 SPEECH INDICATOR: Low rolloff {spectral_rolloff:.1f}Hz <= 4000 → +0.2")
            
            # Spectral centroid (brightness)
            logger.info(f"🔬 === SPECTRAL CENTROID ANALYSIS ===")
            if spectral_centroid > 2000:
                music_score += 0.2
                scoring_details.append(f"✓ MUSIC +0.2: High spectral centroid ({spectral_centroid:.1f} Hz > 2000)")
                logger.info(f"🎵 MUSIC INDICATOR: High centroid {spectral_centroid:.1f}Hz > 2000 → +0.2")
            else:
                speech_score += 0.1
                scoring_details.append(f"🎤 SPEECH +0.1: Low spectral centroid ({spectral_centroid:.1f} Hz <= 2000)")
                logger.info(f"🎤 SPEECH INDICATOR: Low centroid {spectral_centroid:.1f}Hz <= 2000 → +0.1")
            
            # Final decision
            logger.info(f"🔬 === SPECTRAL ANALYSIS SCORING SUMMARY ===")
            logger.info(f"🔬 Music score: {music_score:.3f}")
            logger.info(f"🔬 Speech score: {speech_score:.3f}")
            
            for detail in scoring_details:
                logger.info(f"🔬 {detail}")
            
            total_score = music_score + speech_score
            if total_score > 0:
                if music_score > speech_score:
                    confidence = music_score / total_score
                    logger.success(f"🔬 SPECTRAL RESULT: MUSIC (confidence: {confidence:.3f})")
                    logger.info(f"🔬 === SPECTRAL ANALYSIS DEBUG END ===")
                    return "music", confidence
                else:
                    confidence = speech_score / total_score
                    logger.success(f"🔬 SPECTRAL RESULT: SPEECH (confidence: {confidence:.3f})")
                    logger.info(f"🔬 === SPECTRAL ANALYSIS DEBUG END ===")
                    return "speech", confidence
            
            logger.warning("🔬 No clear spectral indicators found")
            logger.info(f"🔬 === SPECTRAL ANALYSIS DEBUG END ===")
            return "unknown", 0.0
            
        except Exception as e:
            logger.error(f"Spectral analysis classification failed: {e}")
            return "unknown", 0.0
    
    def _classify_with_pyaudio_analysis(self, audio_path: str) -> Tuple[str, float]:
        """Classify audio using PyAudioAnalysis library"""
        try:
            logger.info("🎵 === PYAUDIOANALYSIS CLASSIFICATION START ===")
            logger.info("🎵 Using PyAudioAnalysis for audio classification...")
            
            from pyAudioAnalysis import audioBasicIO
            from pyAudioAnalysis import audioFeatureExtraction
            from pyAudioAnalysis import audioSegmentation
            
            # Load audio
            [Fs, x] = audioBasicIO.readAudioFile(audio_path)
            if len(x) == 0:
                logger.error("🎵 Empty audio data - cannot perform analysis")
                return "unknown", 0.0
            
            # Convert to mono if stereo
            if len(x.shape) > 1:
                x = np.mean(x, axis=1)
            
            logger.info(f"🎵 Audio loaded: {len(x)} samples at {Fs}Hz")
            
            # Extract features using PyAudioAnalysis
            features, feature_names = audioFeatureExtraction.stFeatureExtraction(x, Fs, 0.050*Fs, 0.025*Fs)
            
            if features.size == 0:
                logger.error("🎵 No features extracted - cannot perform analysis")
                return "unknown", 0.0
            
            logger.info(f"🎵 Features extracted: {features.shape[1]} frames, {features.shape[0]} features per frame")
            
            # Get feature indices
            zcr_idx = feature_names.index('zcr')
            energy_idx = feature_names.index('energy')
            spectral_centroid_idx = feature_names.index('spectral_centroid')
            spectral_rolloff_idx = feature_names.index('spectral_rolloff')
            spectral_flux_idx = feature_names.index('spectral_flux')
            mfcc_indices = [i for i, name in enumerate(feature_names) if name.startswith('mfcc')]
            
            # Calculate mean features across frames
            zcr_mean = np.mean(features[zcr_idx, :])
            energy_mean = np.mean(features[energy_idx, :])
            spectral_centroid_mean = np.mean(features[spectral_centroid_idx, :])
            spectral_rolloff_mean = np.mean(features[spectral_rolloff_idx, :])
            spectral_flux_mean = np.mean(features[spectral_flux_idx, :])
            mfcc_means = np.mean(features[mfcc_indices, :], axis=1)
            mfcc_variance = np.var(mfcc_means)
            
            logger.info(f"🎵 === PYAUDIOANALYSIS FEATURES ===")
            logger.info(f"🎵 Zero Crossing Rate: {zcr_mean:.4f}")
            logger.info(f"🎵 Energy: {energy_mean:.4f}")
            logger.info(f"🎵 Spectral Centroid: {spectral_centroid_mean:.1f}")
            logger.info(f"🎵 Spectral Rolloff: {spectral_rolloff_mean:.1f}")
            logger.info(f"🎵 Spectral Flux: {spectral_flux_mean:.4f}")
            logger.info(f"🎵 MFCC Variance: {mfcc_variance:.4f}")
            
            # Classification scoring
            music_score = 0.0
            speech_score = 0.0
            scoring_details = []
            
            # 1. Zero Crossing Rate (Speech typically higher)
            if zcr_mean > 0.08:
                speech_score += 0.25
                scoring_details.append(f"🎤 SPEECH +0.25: High ZCR {zcr_mean:.4f}")
            else:
                music_score += 0.20
                scoring_details.append(f"🎵 MUSIC +0.20: Low ZCR {zcr_mean:.4f}")
            
            # 2. Spectral Centroid (Music typically higher)
            if spectral_centroid_mean > 2000:
                music_score += 0.25
                scoring_details.append(f"🎵 MUSIC +0.25: High spectral centroid {spectral_centroid_mean:.0f}")
            else:
                speech_score += 0.20
                scoring_details.append(f"🎤 SPEECH +0.20: Low spectral centroid {spectral_centroid_mean:.0f}")
            
            # 3. Spectral Rolloff (Music has more high frequencies)
            if spectral_rolloff_mean > 4000:
                music_score += 0.20
                scoring_details.append(f"🎵 MUSIC +0.20: High spectral rolloff {spectral_rolloff_mean:.0f}")
            else:
                speech_score += 0.15
                scoring_details.append(f"🎤 SPEECH +0.15: Low spectral rolloff {spectral_rolloff_mean:.0f}")
            
            # 4. MFCC Variance (Music has more MFCC variance)
            if mfcc_variance > 0.5:
                music_score += 0.20
                scoring_details.append(f"🎵 MUSIC +0.20: High MFCC variance {mfcc_variance:.4f}")
            else:
                speech_score += 0.15
                scoring_details.append(f"🎤 SPEECH +0.15: Low MFCC variance {mfcc_variance:.4f}")
            
            # 5. Energy stability (Music more stable)
            energy_std = np.std(features[energy_idx, :])
            if energy_std < 0.1:
                music_score += 0.10
                scoring_details.append(f"🎵 MUSIC +0.10: Stable energy {energy_std:.4f}")
            else:
                speech_score += 0.10
                scoring_details.append(f"🎤 SPEECH +0.10: Variable energy {energy_std:.4f}")
            
            # Final scoring
            logger.info(f"🎵 === PYAUDIOANALYSIS SCORING SUMMARY ===")
            logger.info(f"🎵 Music score: {music_score:.3f}")
            logger.info(f"🎵 Speech score: {speech_score:.3f}")
            
            for detail in scoring_details:
                logger.info(f"🎵 {detail}")
            
            total_score = music_score + speech_score
            if total_score > 0:
                if music_score > speech_score:
                    confidence = min(0.90, music_score / total_score + 0.1)
                    logger.success(f"🎵 PYAUDIOANALYSIS RESULT: MUSIC (confidence: {confidence:.3f})")
                    logger.info(f"🎵 === PYAUDIOANALYSIS CLASSIFICATION COMPLETE ===")
                    return "music", confidence
                else:
                    confidence = min(0.90, speech_score / total_score + 0.1)
                    logger.success(f"🎵 PYAUDIOANALYSIS RESULT: SPEECH (confidence: {confidence:.3f})")
                    logger.info(f"🎵 === PYAUDIOANALYSIS CLASSIFICATION COMPLETE ===")
                    return "speech", confidence
            
            logger.warning("🎵 No clear PyAudioAnalysis indicators found")
            logger.info(f"🎵 === PYAUDIOANALYSIS CLASSIFICATION COMPLETE ===")
            return "unknown", 0.0
            
        except Exception as e:
            logger.error(f"PyAudioAnalysis classification failed: {e}")
            return "unknown", 0.0
    
    def _classify_with_frequency_analysis(self, audio_path: str) -> Tuple[str, float]:
        """Simple frequency analysis using numpy/scipy without external dependencies"""
        try:
            logger.info("🔊 === SIMPLE FREQUENCY ANALYSIS DEBUG START ===")
            logger.info("🔊 Using simple frequency analysis for classification...")
            
            # Load audio file using scipy
            import scipy.io.wavfile
            import numpy as np
            
            sample_rate, audio_data = scipy.io.wavfile.read(audio_path)
            logger.info(f"🔊 Audio loaded: {len(audio_data)} samples at {sample_rate}Hz")
            
            # Convert to mono if stereo
            if len(audio_data.shape) > 1:
                audio_data = np.mean(audio_data, axis=1)
                logger.info("🔊 Converted stereo to mono")
            
            # Convert to float and normalize
            if audio_data.dtype != np.float32:
                audio_data = audio_data.astype(np.float32)
                if np.max(np.abs(audio_data)) > 1.0:
                    audio_data = audio_data / np.max(np.abs(audio_data))
            
            # Take a sample (first 30 seconds or full audio if shorter)
            max_samples = min(len(audio_data), sample_rate * 30)
            audio_sample = audio_data[:max_samples]
            logger.info(f"🔊 Analyzing {len(audio_sample)} samples ({len(audio_sample)/sample_rate:.1f}s)")
            
            if len(audio_sample) < sample_rate * 0.5:  # Less than 0.5 seconds
                logger.warning("🔊 Audio too short for reliable analysis")
                return "unknown", 0.0
            
            # === FREQUENCY DOMAIN ANALYSIS ===
            logger.info("🔊 === FREQUENCY DOMAIN ANALYSIS ===")
            
            # Perform FFT
            fft = np.fft.rfft(audio_sample)
            magnitude = np.abs(fft)
            frequencies = np.fft.rfftfreq(len(audio_sample), 1/sample_rate)
            
            # Calculate spectral features
            # 1. Spectral centroid (brightness)
            spectral_centroid = np.sum(frequencies * magnitude) / np.sum(magnitude)
            
            # 2. Spectral rolloff (85% energy point)
            cumsum_magnitude = np.cumsum(magnitude)
            total_energy = cumsum_magnitude[-1]
            rolloff_point = total_energy * 0.85
            rolloff_idx = np.where(cumsum_magnitude >= rolloff_point)[0]
            spectral_rolloff = frequencies[rolloff_idx[0]] if len(rolloff_idx) > 0 else frequencies[-1]
            
            # 3. Spectral bandwidth
            bandwidth = np.sqrt(np.sum(((frequencies - spectral_centroid) ** 2) * magnitude) / np.sum(magnitude))
            
            # 4. Energy in different frequency bands
            low_freq_energy = np.sum(magnitude[(frequencies >= 0) & (frequencies < 300)])
            mid_freq_energy = np.sum(magnitude[(frequencies >= 300) & (frequencies < 3000)])
            high_freq_energy = np.sum(magnitude[(frequencies >= 3000) & (frequencies < 8000)])
            total_energy_freq = low_freq_energy + mid_freq_energy + high_freq_energy
            
            if total_energy_freq > 0:
                low_freq_ratio = low_freq_energy / total_energy_freq
                mid_freq_ratio = mid_freq_energy / total_energy_freq
                high_freq_ratio = high_freq_energy / total_energy_freq
            else:
                low_freq_ratio = mid_freq_ratio = high_freq_ratio = 0.0
            
            logger.info(f"🔊 === FREQUENCY FEATURES ===")
            logger.info(f"🔊 Spectral Centroid: {spectral_centroid:.1f} Hz")
            logger.info(f"🔊 Spectral Rolloff: {spectral_rolloff:.1f} Hz")
            logger.info(f"🔊 Spectral Bandwidth: {bandwidth:.1f} Hz")
            logger.info(f"🔊 Low freq ratio (0-300Hz): {low_freq_ratio:.3f}")
            logger.info(f"🔊 Mid freq ratio (300-3kHz): {mid_freq_ratio:.3f}")
            logger.info(f"🔊 High freq ratio (3-8kHz): {high_freq_ratio:.3f}")
            
            # === TIME DOMAIN ANALYSIS ===
            logger.info("🔊 === TIME DOMAIN ANALYSIS ===")
            
            # 1. Zero crossing rate
            zero_crossings = np.where(np.diff(np.sign(audio_sample)))[0]
            zcr = len(zero_crossings) / len(audio_sample)
            
            # 2. RMS energy
            rms_energy = np.sqrt(np.mean(audio_sample ** 2))
            
            # 3. Dynamic range (ratio of max to mean amplitude)
            dynamic_range = np.max(np.abs(audio_sample)) / (np.mean(np.abs(audio_sample)) + 1e-10)
            
            logger.info(f"🔊 Zero Crossing Rate: {zcr:.4f}")
            logger.info(f"🔊 RMS Energy: {rms_energy:.4f}")
            logger.info(f"🔊 Dynamic Range: {dynamic_range:.2f}")
            
            # === CLASSIFICATION SCORING ===
            logger.info("🔊 === FREQUENCY CLASSIFICATION SCORING ===")
            music_score = 0.0
            speech_score = 0.0
            scoring_details = []
            
            # Spectral centroid scoring (music tends to have higher centroid)
            if spectral_centroid > 2500:  # High brightness suggests music
                music_score += 0.3
                scoring_details.append(f"✓ MUSIC +0.3: High spectral centroid ({spectral_centroid:.0f}Hz > 2500)")
                logger.info(f"🎵 MUSIC INDICATOR: High spectral centroid {spectral_centroid:.0f}Hz → +0.3")
            elif spectral_centroid < 1500:  # Lower centroid suggests speech
                speech_score += 0.25
                scoring_details.append(f"🎤 SPEECH +0.25: Low spectral centroid ({spectral_centroid:.0f}Hz < 1500)")
                logger.info(f"🎤 SPEECH INDICATOR: Low spectral centroid {spectral_centroid:.0f}Hz → +0.25")
            else:
                scoring_details.append(f"⚪ NEUTRAL: Spectral centroid {spectral_centroid:.0f}Hz in neutral range")
                logger.info(f"⚪ NEUTRAL CENTROID: {spectral_centroid:.0f}Hz in neutral range")
            
            # Spectral rolloff scoring (music has more high frequency content)
            if spectral_rolloff > 4500:  # High rolloff suggests music
                music_score += 0.25
                scoring_details.append(f"✓ MUSIC +0.25: High spectral rolloff ({spectral_rolloff:.0f}Hz > 4500)")
                logger.info(f"🎵 MUSIC INDICATOR: High spectral rolloff {spectral_rolloff:.0f}Hz → +0.25")
            elif spectral_rolloff < 2500:  # Low rolloff suggests speech
                speech_score += 0.2
                scoring_details.append(f"🎤 SPEECH +0.2: Low spectral rolloff ({spectral_rolloff:.0f}Hz < 2500)")
                logger.info(f"🎤 SPEECH INDICATOR: Low spectral rolloff {spectral_rolloff:.0f}Hz → +0.2")
            else:
                scoring_details.append(f"⚪ NEUTRAL: Spectral rolloff {spectral_rolloff:.0f}Hz in neutral range")
                logger.info(f"⚪ NEUTRAL ROLLOFF: {spectral_rolloff:.0f}Hz in neutral range")
            
            # High frequency energy scoring (music often has more highs)
            if high_freq_ratio > 0.15:  # Significant high frequency content
                music_score += 0.2
                scoring_details.append(f"✓ MUSIC +0.2: High frequency content ({high_freq_ratio:.3f} > 0.15)")
                logger.info(f"🎵 MUSIC INDICATOR: High frequency content {high_freq_ratio:.3f} → +0.2")
            elif high_freq_ratio < 0.05:  # Little high frequency content
                speech_score += 0.15
                scoring_details.append(f"🎤 SPEECH +0.15: Low high frequency content ({high_freq_ratio:.3f} < 0.05)")
                logger.info(f"🎤 SPEECH INDICATOR: Low high frequency content {high_freq_ratio:.3f} → +0.15")
            else:
                scoring_details.append(f"⚪ NEUTRAL: High frequency content {high_freq_ratio:.3f} in neutral range")
                logger.info(f"⚪ NEUTRAL HIGH FREQ: {high_freq_ratio:.3f} in neutral range")
            
            # Zero crossing rate scoring (speech typically has higher ZCR)
            if zcr > 0.1:  # High ZCR suggests speech
                speech_score += 0.2
                scoring_details.append(f"🎤 SPEECH +0.2: High zero crossing rate ({zcr:.4f} > 0.1)")
                logger.info(f"🎤 SPEECH INDICATOR: High ZCR {zcr:.4f} → +0.2")
            elif zcr < 0.05:  # Low ZCR suggests music
                music_score += 0.15
                scoring_details.append(f"✓ MUSIC +0.15: Low zero crossing rate ({zcr:.4f} < 0.05)")
                logger.info(f"🎵 MUSIC INDICATOR: Low ZCR {zcr:.4f} → +0.15")
            else:
                scoring_details.append(f"⚪ NEUTRAL: Zero crossing rate {zcr:.4f} in neutral range")
                logger.info(f"⚪ NEUTRAL ZCR: {zcr:.4f} in neutral range")
            
            # Dynamic range scoring (music often has more dynamic range)
            if dynamic_range > 8.0:  # High dynamic range suggests music
                music_score += 0.1
                scoring_details.append(f"✓ MUSIC +0.1: High dynamic range ({dynamic_range:.2f} > 8.0)")
                logger.info(f"🎵 MUSIC INDICATOR: High dynamic range {dynamic_range:.2f} → +0.1")
            elif dynamic_range < 4.0:  # Low dynamic range might suggest compressed speech
                speech_score += 0.1
                scoring_details.append(f"🎤 SPEECH +0.1: Low dynamic range ({dynamic_range:.2f} < 4.0)")
                logger.info(f"🎤 SPEECH INDICATOR: Low dynamic range {dynamic_range:.2f} → +0.1")
            else:
                scoring_details.append(f"⚪ NEUTRAL: Dynamic range {dynamic_range:.2f} in neutral range")
                logger.info(f"⚪ NEUTRAL DYNAMIC: {dynamic_range:.2f} in neutral range")
            
            # Final scoring
            logger.info(f"🔊 === FREQUENCY ANALYSIS SCORING SUMMARY ===")
            logger.info(f"🔊 Music score: {music_score:.3f}")
            logger.info(f"🔊 Speech score: {speech_score:.3f}")
            
            for detail in scoring_details:
                logger.info(f"🔊 {detail}")
            
            total_score = music_score + speech_score
            if total_score > 0:
                if music_score > speech_score:
                    confidence = music_score / total_score
                    # Boost confidence for clear distinction
                    margin = music_score - speech_score
                    if margin > 0.2:
                        confidence = min(0.8, confidence + margin * 0.2)
                    logger.success(f"🔊 FREQUENCY RESULT: MUSIC (confidence: {confidence:.3f})")
                    logger.info(f"🔊 === SIMPLE FREQUENCY ANALYSIS DEBUG END ===")
                    return "music", confidence
                else:
                    confidence = speech_score / total_score
                    # Boost confidence for clear distinction
                    margin = speech_score - music_score
                    if margin > 0.2:
                        confidence = min(0.8, confidence + margin * 0.2)
                    logger.success(f"🔊 FREQUENCY RESULT: SPEECH (confidence: {confidence:.3f})")
                    logger.info(f"🔊 === SIMPLE FREQUENCY ANALYSIS DEBUG END ===")
                    return "speech", confidence
            
            logger.warning("🔊 No clear frequency indicators found")
            logger.info(f"🔊 === SIMPLE FREQUENCY ANALYSIS DEBUG END ===")
            return "unknown", 0.0
            
        except Exception as e:
            logger.error(f"Simple frequency analysis failed: {e}")
            logger.info(f"🔊 === SIMPLE FREQUENCY ANALYSIS DEBUG END ===")
            return "unknown", 0.0
    
    def _classify_with_enhanced_heuristics(self, audio_path: str) -> Tuple[str, float]:
        """Enhanced heuristics-based classification for music vs speech"""
        try:
            logger.info("🔍 === AUDIO CLASSIFICATION DEBUG START ===")
            logger.info(f"🔍 Using enhanced heuristics for classification of: {audio_path}")
            
            # Get file metadata
            file_size = os.path.getsize(audio_path)
            logger.info(f"🔍 File size: {file_size} bytes ({file_size/1024:.1f} KB)")
            
            # Score-based approach instead of simple counting
            music_score = 0.0
            speech_score = 0.0
            confidence_factors = []
            scoring_details = []
            
            # Try to get detailed audio info using mutagen
            try:
                from mutagen import File
                audio_file = File(audio_path)
                if audio_file is not None:
                    info = audio_file.info
                    bitrate = getattr(info, 'bitrate', 0)
                    duration = getattr(info, 'length', 0)
                    channels = getattr(info, 'channels', 1)
                    
                    logger.info(f"🔍 Audio metadata: bitrate={bitrate}kbps, duration={duration:.1f}s, channels={channels}")
                    
                    # Enhanced Bitrate Analysis (reduced bias for speech classification)
                    logger.info(f"🔍 === BITRATE ANALYSIS ===")
                    if bitrate > 240:  # Extremely high bitrate - moderate music indicator
                        music_score += 0.15
                        confidence_factors.append(f"very_high_bitrate({bitrate})")
                        scoring_details.append(f"✓ MUSIC +0.15: Very high bitrate ({bitrate}kbps > 240)")
                        logger.info(f"🎵 MUSIC INDICATOR: Very high bitrate {bitrate}kbps > 240 → +0.15 music score")
                    elif bitrate > 160:  # High bitrate - weak music indicator  
                        music_score += 0.1
                        confidence_factors.append(f"high_bitrate({bitrate})")
                        scoring_details.append(f"✓ MUSIC +0.1: High bitrate ({bitrate}kbps > 160)")
                        logger.info(f"🎵 MUSIC INDICATOR: High bitrate {bitrate}kbps > 160 → +0.1 music score")
                    elif bitrate < 48:  # Very low bitrate - strong speech indicator
                        speech_score += 0.3
                        confidence_factors.append(f"low_bitrate({bitrate})")
                        scoring_details.append(f"🎤 SPEECH +0.3: Very low bitrate ({bitrate}kbps < 48)")
                        logger.info(f"🎤 SPEECH INDICATOR: Very low bitrate {bitrate}kbps < 48 → +0.3 speech score")
                    elif bitrate < 80:  # Low bitrate - moderate speech indicator
                        speech_score += 0.15
                        confidence_factors.append(f"speech_bitrate({bitrate})")
                        scoring_details.append(f"🎤 SPEECH +0.15: Low bitrate ({bitrate}kbps < 80)")
                        logger.info(f"🎤 SPEECH INDICATOR: Low bitrate {bitrate}kbps < 80 → +0.15 speech score")
                    else:
                        scoring_details.append(f"⚪ NEUTRAL: Bitrate {bitrate}kbps in neutral range (80-160)")
                        logger.info(f"⚪ NEUTRAL BITRATE: {bitrate}kbps in neutral range → no score change")
                    
                    # Enhanced Duration Analysis
                    logger.info(f"🔍 === DURATION ANALYSIS ===")
                    if duration > 120:  # Very long - strong music indicator (2+ minutes)
                        music_score += 0.3
                        confidence_factors.append(f"long_duration({duration:.1f}s)")
                        scoring_details.append(f"✓ MUSIC +0.3: Very long duration ({duration:.1f}s > 120s)")
                        logger.info(f"🎵 MUSIC INDICATOR: Very long duration {duration:.1f}s > 120s → +0.3 music score")
                    elif duration > 60:  # Long - moderate music indicator
                        music_score += 0.2
                        confidence_factors.append(f"medium_duration({duration:.1f}s)")
                        scoring_details.append(f"✓ MUSIC +0.2: Long duration ({duration:.1f}s > 60s)")
                        logger.info(f"🎵 MUSIC INDICATOR: Long duration {duration:.1f}s > 60s → +0.2 music score")
                    elif duration < 15:  # Very short - might be speech/sound effect
                        speech_score += 0.2
                        confidence_factors.append(f"short_duration({duration:.1f}s)")
                        scoring_details.append(f"🎤 SPEECH +0.2: Very short duration ({duration:.1f}s < 15s)")
                        logger.info(f"🎤 SPEECH INDICATOR: Very short duration {duration:.1f}s < 15s → +0.2 speech score")
                    elif duration < 45:  # Short-medium - could be speech
                        speech_score += 0.1
                        confidence_factors.append(f"speech_duration({duration:.1f}s)")
                        scoring_details.append(f"🎤 SPEECH +0.1: Short-medium duration ({duration:.1f}s < 45s)")
                        logger.info(f"🎤 SPEECH INDICATOR: Short-medium duration {duration:.1f}s < 45s → +0.1 speech score")
                    else:
                        scoring_details.append(f"⚪ NEUTRAL: Duration {duration:.1f}s in neutral range (45-120s)")
                        logger.info(f"⚪ NEUTRAL DURATION: {duration:.1f}s in neutral range → no score change")
                    
                    # File Size Analysis (combining with duration for bitrate estimation)
                    logger.info(f"🔍 === BITRATE ESTIMATION ANALYSIS ===")
                    if duration > 0:
                        estimated_bitrate = (file_size * 8) / (duration * 1000)  # Rough bitrate estimation
                        logger.info(f"🔍 Estimated bitrate: {estimated_bitrate:.0f}kbps (calculated from file size and duration)")
                        if estimated_bitrate > 128:
                            music_score += 0.2
                            confidence_factors.append(f"est_high_br({estimated_bitrate:.0f})")
                            scoring_details.append(f"✓ MUSIC +0.2: High estimated bitrate ({estimated_bitrate:.0f}kbps > 128)")
                            logger.info(f"🎵 MUSIC INDICATOR: High estimated bitrate {estimated_bitrate:.0f}kbps > 128 → +0.2 music score")
                        elif estimated_bitrate < 64:
                            speech_score += 0.15
                            confidence_factors.append(f"est_low_br({estimated_bitrate:.0f})")
                            scoring_details.append(f"🎤 SPEECH +0.15: Low estimated bitrate ({estimated_bitrate:.0f}kbps < 64)")
                            logger.info(f"🎤 SPEECH INDICATOR: Low estimated bitrate {estimated_bitrate:.0f}kbps < 64 → +0.15 speech score")
                        else:
                            scoring_details.append(f"⚪ NEUTRAL: Estimated bitrate {estimated_bitrate:.0f}kbps in neutral range")
                            logger.info(f"⚪ NEUTRAL EST. BITRATE: {estimated_bitrate:.0f}kbps in neutral range → no score change")
                    
                    # Channel Analysis
                    logger.info(f"🔍 === CHANNEL ANALYSIS ===")
                    if channels > 1:  # Stereo/multi-channel suggests music
                        music_score += 0.15
                        confidence_factors.append(f"stereo({channels}ch)")
                        scoring_details.append(f"✓ MUSIC +0.15: Stereo/multi-channel ({channels} channels)")
                        logger.info(f"🎵 MUSIC INDICATOR: Stereo/multi-channel {channels} channels → +0.15 music score")
                    else:  # Mono might suggest speech recording
                        speech_score += 0.1
                        confidence_factors.append("mono")
                        scoring_details.append(f"🎤 SPEECH +0.1: Mono channel")
                        logger.info(f"🎤 SPEECH INDICATOR: Mono channel → +0.1 speech score")
                    
                    # File Size Absolute Analysis
                    logger.info(f"🔍 === FILE SIZE ANALYSIS ===")
                    if file_size > 2 * 1024 * 1024:  # > 2MB strongly suggests music
                        music_score += 0.25
                        confidence_factors.append(f"large_file({file_size//1024//1024}MB)")
                        scoring_details.append(f"✓ MUSIC +0.25: Large file size ({file_size//1024//1024}MB > 2MB)")
                        logger.info(f"🎵 MUSIC INDICATOR: Large file size {file_size//1024//1024}MB > 2MB → +0.25 music score")
                    elif file_size < 500 * 1024:  # < 500KB might suggest speech
                        speech_score += 0.1
                        confidence_factors.append(f"small_file({file_size//1024}KB)")
                        scoring_details.append(f"🎤 SPEECH +0.1: Small file size ({file_size//1024}KB < 500KB)")
                        logger.info(f"🎤 SPEECH INDICATOR: Small file size {file_size//1024}KB < 500KB → +0.1 speech score")
                    else:
                        scoring_details.append(f"⚪ NEUTRAL: File size {file_size//1024}KB in neutral range")
                        logger.info(f"⚪ NEUTRAL FILE SIZE: {file_size//1024}KB in neutral range → no score change")
                        
            except ImportError:
                logger.warning("✗ Mutagen not available, using enhanced basic file analysis")
                logger.info(f"🔍 === ENHANCED BASIC FILE ANALYSIS (FALLBACK) ===")
                
                # Enhanced file size analysis with better thresholds
                logger.info(f"🔍 === FILE SIZE ANALYSIS (ENHANCED) ===")
                if file_size > 5 * 1024 * 1024:  # > 5MB - very likely music
                    music_score += 0.4
                    confidence_factors.append(f"very_large_file({file_size//1024//1024}MB)")
                    scoring_details.append(f"✓ MUSIC +0.4: Very large file ({file_size//1024//1024}MB > 5MB)")
                    logger.info(f"🎵 MUSIC INDICATOR: Very large file {file_size//1024//1024}MB > 5MB → +0.4 music score")
                elif file_size > 2 * 1024 * 1024:  # > 2MB - likely music
                    music_score += 0.3
                    confidence_factors.append(f"large_file({file_size//1024//1024}MB)")
                    scoring_details.append(f"✓ MUSIC +0.3: Large file ({file_size//1024//1024}MB > 2MB)")
                    logger.info(f"🎵 MUSIC INDICATOR: Large file {file_size//1024//1024}MB > 2MB → +0.3 music score")
                elif file_size > 500 * 1024:  # > 500KB - could be short music or long speech
                    # Neutral zone - need more indicators
                    scoring_details.append(f"⚪ NEUTRAL: Medium file size ({file_size//1024}KB 500KB-2MB) - need more indicators")
                    logger.info(f"⚪ NEUTRAL FILE SIZE: {file_size//1024}KB in neutral range 500KB-2MB")
                elif file_size > 100 * 1024:  # > 100KB - likely speech but could be short music
                    speech_score += 0.1  # Reduced from 0.2
                    confidence_factors.append(f"medium_file({file_size//1024}KB)")
                    scoring_details.append(f"🎤 SPEECH +0.1: Medium-small file ({file_size//1024}KB 100KB-500KB)")
                    logger.info(f"🎤 SPEECH INDICATOR: Medium-small file {file_size//1024}KB → +0.1 speech score")
                else:  # < 100KB - very likely short audio clip or speech
                    speech_score += 0.2
                    confidence_factors.append(f"small_file({file_size//1024}KB)")
                    scoring_details.append(f"🎤 SPEECH +0.2: Small file ({file_size//1024}KB < 100KB)")
                    logger.info(f"🎤 SPEECH INDICATOR: Small file {file_size//1024}KB < 100KB → +0.2 speech score")
                
                # Try to guess audio format from temp filename
                logger.info(f"🔍 === AUDIO FORMAT ANALYSIS ===")
                audio_path_lower = audio_path.lower()
                if '.mp3' in audio_path_lower:
                    # MP3 format suggests music (higher compression, commonly used for music)
                    music_score += 0.15
                    confidence_factors.append("mp3_format")
                    scoring_details.append(f"✓ MUSIC +0.15: MP3 format detected")
                    logger.info(f"🎵 MUSIC INDICATOR: MP3 format → +0.15 music score")
                elif '.wav' in audio_path_lower:
                    # WAV format could be either (our temp files are WAV)
                    scoring_details.append(f"⚪ NEUTRAL: WAV format detected")
                    logger.info(f"⚪ NEUTRAL FORMAT: WAV format → no score change")
                else:
                    scoring_details.append(f"⚪ NEUTRAL: Unknown audio format")
                    logger.info(f"⚪ NEUTRAL FORMAT: Unknown format → no score change")
                
                # Basic duration estimation from file size (rough approximation)
                logger.info(f"🔍 === DURATION ESTIMATION ===")
                # Assume average bitrate of 128kbps for estimation
                estimated_duration = (file_size * 8) / (128 * 1000)  # seconds
                logger.info(f"🔍 Estimated duration: {estimated_duration:.1f}s (rough approximation)")
                
                if estimated_duration > 180:  # > 3 minutes - likely music
                    music_score += 0.2
                    confidence_factors.append(f"long_est_duration({estimated_duration:.0f}s)")
                    scoring_details.append(f"✓ MUSIC +0.2: Long estimated duration ({estimated_duration:.0f}s > 180s)")
                    logger.info(f"🎵 MUSIC INDICATOR: Long estimated duration {estimated_duration:.0f}s → +0.2 music score")
                elif estimated_duration > 60:  # > 1 minute - could be music
                    music_score += 0.1
                    confidence_factors.append(f"medium_est_duration({estimated_duration:.0f}s)")
                    scoring_details.append(f"✓ MUSIC +0.1: Medium estimated duration ({estimated_duration:.0f}s > 60s)")
                    logger.info(f"🎵 MUSIC INDICATOR: Medium estimated duration {estimated_duration:.0f}s → +0.1 music score")
                elif estimated_duration < 10:  # < 10 seconds - likely short clip or alert
                    speech_score += 0.1
                    confidence_factors.append(f"very_short_est_duration({estimated_duration:.0f}s)")
                    scoring_details.append(f"🎤 SPEECH +0.1: Very short estimated duration ({estimated_duration:.0f}s < 10s)")
                    logger.info(f"🎤 SPEECH INDICATOR: Very short estimated duration {estimated_duration:.0f}s → +0.1 speech score")
                else:
                    scoring_details.append(f"⚪ NEUTRAL: Estimated duration {estimated_duration:.0f}s in neutral range")
                    logger.info(f"⚪ NEUTRAL DURATION: Estimated {estimated_duration:.0f}s in neutral range")
            
            # Enhanced Decision Logic
            logger.info(f"🔍 === SCORING SUMMARY ===")
            logger.info(f"🔍 Total music score: {music_score:.3f}")
            logger.info(f"🔍 Total speech score: {speech_score:.3f}")
            total_score = music_score + speech_score
            logger.info(f"🔍 Total combined score: {total_score:.3f}")
            
            # Print detailed scoring breakdown
            logger.info(f"🔍 === DETAILED SCORING BREAKDOWN ===")
            for detail in scoring_details:
                logger.info(f"🔍 {detail}")
            
            if total_score > 0:
                music_confidence = music_score / total_score
                speech_confidence = speech_score / total_score
                
                logger.info(f"🔍 Raw music confidence: {music_confidence:.3f} ({music_confidence*100:.1f}%)")
                logger.info(f"🔍 Raw speech confidence: {speech_confidence:.3f} ({speech_confidence*100:.1f}%)")
                
                # Determine classification with better confidence calculation
                if music_score > speech_score:
                    classification = "music"
                    raw_confidence = music_confidence
                    winning_margin = music_score - speech_score
                    logger.info(f"🎵 WINNER: MUSIC (margin: {winning_margin:.3f})")
                else:
                    classification = "speech"
                    raw_confidence = speech_confidence  
                    winning_margin = speech_score - music_score
                    logger.info(f"🎤 WINNER: SPEECH (margin: {winning_margin:.3f})")
                
                # Enhanced confidence calculation based on number of indicators and margin
                num_indicators = len(confidence_factors)
                
                # Base confidence penalty for few indicators
                if num_indicators == 1:
                    confidence_penalty = 0.3  # Significant penalty for single indicator
                elif num_indicators == 2:
                    confidence_penalty = 0.15  # Moderate penalty for two indicators
                elif num_indicators == 3:
                    confidence_penalty = 0.05  # Small penalty for three indicators
                else:
                    confidence_penalty = 0.0  # No penalty for many indicators
                
                # Boost confidence based on winning margin
                margin_boost = min(0.15, winning_margin * 0.4)
                
                # Calculate final confidence with better logic
                base_confidence = raw_confidence - confidence_penalty
                final_confidence = min(0.85, max(0.3, base_confidence + margin_boost))
                
                logger.info(f"🔍 Enhanced confidence calculation:")
                logger.info(f"   - Number of indicators: {num_indicators}")
                logger.info(f"   - Confidence penalty: {confidence_penalty:.3f}")
                logger.info(f"   - Margin boost: {margin_boost:.3f}")
                logger.info(f"   - Base confidence: {base_confidence:.3f}")
                
                logger.info(f"🔍 === CONFIDENCE CALCULATION ===")
                logger.info(f"🔍 Raw confidence: {raw_confidence:.3f}")
                logger.info(f"🔍 Winning margin: {winning_margin:.3f}")
                logger.info(f"🔍 Number of indicators: {len(confidence_factors)}")
                logger.info(f"🔍 Confidence boost: {margin_boost:.3f}")
                logger.info(f"🔍 Final confidence: {final_confidence:.3f}")
                
                logger.success(f"🔍 === FINAL RESULT ===")
                logger.success(f"🔍 Classification: {classification.upper()}")
                logger.success(f"🔍 Confidence: {final_confidence:.3f} ({final_confidence*100:.1f}%)")
                logger.success(f"🔍 Indicators: {', '.join(confidence_factors)}")
                logger.info(f"🔍 === AUDIO CLASSIFICATION DEBUG END ===")
                
                return classification, final_confidence
            
            # No meaningful indicators found
            logger.warning("🤷 No clear audio indicators found, defaulting to speech")
            logger.info(f"🔍 === AUDIO CLASSIFICATION DEBUG END ===")
            return "speech", 0.3
            
        except Exception as e:
            logger.error(f"Enhanced heuristic classification failed: {e}")
            return "unknown", 0.0
    
    def _process_speech_audio(self, audio_path: str) -> Tuple[Dict[str, Any], Optional[str]]:
        """Process speech audio for transcription"""
        logger.info("🎤 Processing speech audio for transcription...")
        
        content = {}
        error = None
        
        try:
            if WHISPER_AVAILABLE and self.whisper_model:
                # Use Whisper for transcription (preferred)
                logger.debug("Using Whisper for transcription...")
                
                # Basic audio preprocessing for better transcription quality
                processed_audio_path = self._preprocess_audio_for_transcription(audio_path)
                
                # Enhanced transcription parameters for better accuracy
                transcribe_options = {
                    "language": "ms",  # Specify Malay language
                    "temperature": 0,  # More deterministic results
                    "compression_ratio_threshold": 2.4,  # Better quality threshold
                    "logprob_threshold": -1.0,  # Better quality threshold
                    "no_speech_threshold": 0.6,  # Adjust silence detection
                    "condition_on_previous_text": False,  # Fresh context for each segment
                    "initial_prompt": "Percakapan dalam bahasa Melayu"  # Malay language hint
                }
                
                logger.info(f"✓ Transcribing with enhanced parameters: language=ms, temperature=0")
                result = self.whisper_model.transcribe(processed_audio_path, **transcribe_options)
                
                # Cleanup temporary preprocessed file if it was created
                if processed_audio_path != audio_path:
                    try:
                        import os
                        os.unlink(processed_audio_path)
                        logger.debug("✓ Cleaned up temporary preprocessed audio file")
                    except:
                        pass
                
                content = {
                    "transcript": result["text"].strip(),
                    "language": result.get("language", "ms"),
                    "confidence": 1.0,  # Whisper doesn't provide confidence scores
                    "method": "whisper_enhanced",
                    "segments": len(result.get("segments", [])),
                    "transcription_params": transcribe_options
                }
                
                logger.info(f"✓ Whisper transcription completed: {len(content['transcript'])} characters, {content['segments']} segments")
                
            elif SPEECHRECOGNITION_AVAILABLE and self.sr_recognizer:
                # Fallback to SpeechRecognition
                logger.debug("Using SpeechRecognition for transcription...")
                import speech_recognition as sr
                
                with sr.AudioFile(audio_path) as source:
                    audio_data = self.sr_recognizer.record(source)
                
                # Try Google Speech Recognition (free)
                try:
                    transcript = self.sr_recognizer.recognize_google(audio_data)
                    content = {
                        "transcript": transcript,
                        "language": "en",  # Google API default
                        "confidence": 0.8,  # Estimated
                        "method": "google_speech_api"
                    }
                    logger.info(f"✓ Google Speech API transcription completed: {len(transcript)} characters")
                    
                except sr.UnknownValueError:
                    error = "Speech not clearly audible for transcription"
                    logger.warning("Speech recognition could not understand audio")
                    
                except sr.RequestError as e:
                    error = f"Speech recognition service error: {e}"
                    logger.error(f"Speech recognition request failed: {e}")
                    
            else:
                error = "No speech-to-text engine available"
                logger.error("No speech recognition engines initialized")
                
        except Exception as e:
            error = f"Speech processing failed: {str(e)}"
            logger.error(f"Speech processing error: {e}")
            
        return content, error
    
    def _process_music_audio(self, audio_path: str) -> Tuple[Dict[str, Any], Optional[str]]:
        """Process music audio for song identification and lyrics"""
        logger.info("🎵 Processing music audio for identification and lyrics...")
        
        content = {}
        error = None
        
        try:
            # For now, implement a basic placeholder
            # This would be where we integrate with music recognition APIs
            content = {
                "song_title": "Unknown",
                "artist": "Unknown", 
                "lyrics": "",
                "identification_method": "none",
                "confidence": 0.0
            }
            
            # TODO: Implement actual music recognition
            # Options:
            # 1. Shazam API integration
            # 2. AudD API integration  
            # 3. ACRCloud API integration
            # 4. Local audio fingerprinting
            
            # Since music recognition is not implemented, try speech fallback
            logger.info("🎵 Music recognition not implemented, attempting speech fallback...")
            speech_content, speech_error = self._process_speech_audio(audio_path)
            
            if not speech_error and speech_content.get("transcript"):
                content["speech_fallback"] = speech_content
                logger.info(f"✓ Speech fallback successful: {len(speech_content['transcript'])} characters transcribed")
                # Don't set error since we got speech content
            else:
                error = "Music recognition not yet implemented"
                logger.warning("Music recognition functionality not yet implemented and speech fallback failed")
            
        except Exception as e:
            error = f"Music processing failed: {str(e)}"
            logger.error(f"Music processing error: {e}")
            
        return content, error
    
    def _load_config(self) -> Dict[str, Any]:
        """Load configuration from models.json"""
        try:
            config_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "config", "models.json")
            with open(config_path, "r") as f:
                return json.load(f)
        except Exception as e:
            logger.warning(f"Failed to load configuration: {e}")
            return {}
    
    def _generate_ollama_summary(self, transcript: str, audio_type: str, 
                                classification_confidence: float, metadata: Optional[Dict[str, Any]] = None) -> Optional[str]:
        """Generate AI summary using Ollama for audio content"""
        
        if not OLLAMA_AVAILABLE:
            logger.debug("Ollama not available for AI summary generation")
            return None
            
        ollama_config = self.config.get('ollama', {})
        if not ollama_config.get('enabled', True):
            logger.debug("Ollama disabled in configuration")
            return None
        
        if not transcript or len(transcript.strip()) < 10:
            logger.debug("Transcript too short for meaningful AI summary")
            return None
            
        try:
            logger.info("🤖 Generating AI summary for audio content...")
            
            # Build comprehensive prompt for audio analysis
            prompt = self._build_audio_analysis_prompt(transcript, audio_type, classification_confidence, metadata)
            
            # Get speed-optimized models from config
            models_to_try = self._get_audio_models()
            
            performance_config = ollama_config.get('performance', {})
            max_tokens = performance_config.get('num_predict', 2000)
            timeout = ollama_config.get('timeout', 60)
            temperature = ollama_config.get('temperature', 0.2)
            
            # Try each model until one succeeds
            for model_name in models_to_try:
                logger.debug(f"🤖 Trying model: {model_name}")
                
                start_time = time.time()
                
                try:
                    response = ollama.generate(
                        model=model_name,
                        prompt=prompt,
                        options={
                            "temperature": temperature,
                            "top_p": 0.9,
                            "num_predict": max_tokens,
                            "num_ctx": performance_config.get('context_length', 16384),
                            "num_gpu": 1 if performance_config.get('use_gpu', True) else 0,
                        }
                    )
                    
                    processing_time = time.time() - start_time
                    
                    if not response or not response.get('response'):
                        logger.warning(f"Model {model_name} returned empty response")
                        continue
                    
                    ai_summary = response['response'].strip()
                    
                    # Quick refusal check
                    if any(word in ai_summary.lower() for word in ['cannot', 'inappropriate', 'unable']):
                        logger.warning(f"Model {model_name} refused to analyze - trying next model")
                        continue
                    
                    logger.success(f"✓ AI summary generated in {processing_time:.2f}s using {model_name}")
                    logger.info(f"📝 Summary preview: {ai_summary[:100]}...")
                    
                    # Clean and format the AI summary for better readability
                    cleaned_summary = self._clean_ai_summary_formatting(ai_summary)
                    
                    return cleaned_summary
                    
                except Exception as e:
                    logger.warning(f"Model {model_name} failed: {e}")
                    continue
            
            # All models failed
            logger.warning("All models failed to generate AI summary")
            return None
            
        except Exception as e:
            logger.error(f"AI summary generation failed: {e}")
            return None
    
    def _build_audio_analysis_prompt(self, transcript: str, audio_type: str, 
                                   classification_confidence: float, metadata: Optional[Dict[str, Any]] = None) -> str:
        """Build comprehensive prompt for audio analysis"""
        
        # Get basic metadata
        duration = metadata.get('duration', 0) if metadata else 0
        file_size = metadata.get('file_size', 0) if metadata else 0
        
        # Build enhanced prompt similar to video analyzer
        prompt = f"""ANALISIS KOMPREHENSIF KANDUNGAN AUDIO UNTUK PENYELIDIKAN:

Sila berikan analisis mendalam terhadap audio ini untuk tujuan akademik dan penelitian kandungan media.

**DATA AUDIO:**
- Jenis Audio: {audio_type} (keyakinan: {classification_confidence:.2f})
- Durasi: {duration:.1f} saat
- Saiz Fail: {file_size} bytes

**TRANSKRIP AUDIO:**
{transcript}

**TUGASAN ANALISIS:**
Berikan analisis berstruktur dalam Bahasa Melayu yang merangkumi:

1. **TOPIK UTAMA**: Tema atau subjek yang dibincangkan dalam audio
2. **FAKTA SPESIFIK DARI TRANSKRIP**: WAJIB sertakan fakta, nombor, peratusan, atau maklumat penting dari transkrip
3. **ANALISIS KANDUNGAN**: Poin-poin penting yang disebut dan mesej yang disampaikan
4. **KRONOLOGI/PERISTIWA**: Urutan peristiwa atau timeline yang disebutkan (jika ada)
5. **KESIMPULAN BERDASARKAN FAKTA**: Rumusan berdasarkan data konkrit dari audio

PANDUAN PENTING:
- MESTI gunakan maklumat spesifik dari transkrip audio
- Sebut nombor, peratusan, nama, atau data yang disebutkan
- Petik teks asal jika perlu untuk sokongan
- Setiap seksyen 2-3 ayat dan berdasarkan fakta sebenar
- Analisis mestilah berdasarkan kandungan sebenar audio yang didengar

ANALISIS BERSTRUKTUR:"""

        return prompt
    
    def _get_audio_models(self) -> List[str]:
        """Get list of models to try for audio analysis"""
        ollama_config = self.config.get('ollama', {})
        
        # Use speed-optimized models if available, otherwise fallback
        models = ollama_config.get('speed_optimized_models', [])
        if not models:
            models = ollama_config.get('fallback_models', [])
        if not models:
            models = [ollama_config.get('model', 'qwen2.5:14b')]
            
        return models
    
    def _generate_audio_ai_summary(self, content: Dict[str, Any], audio_type: str, 
                                  classification_confidence: float, audio_path: str) -> Optional[str]:
        """Generate AI summary for audio content by extracting transcript and calling Ollama"""
        try:
            # Extract transcript from different content structures
            transcript = self._extract_transcript_from_content(content)
            
            if not transcript:
                logger.debug("No transcript found in content for AI summary generation")
                return None
            
            # Get file metadata for enhanced analysis
            metadata = {
                'duration': 0,
                'file_size': os.path.getsize(audio_path) if os.path.exists(audio_path) else 0
            }
            
            # Try to get duration from audio file using librosa
            try:
                if LIBROSA_AVAILABLE:
                    y, sr = librosa.load(audio_path, duration=1)  # Load just 1 second to get info
                    full_duration = librosa.get_duration(path=audio_path)
                    metadata['duration'] = full_duration
                    logger.debug(f"Audio duration detected: {full_duration:.1f}s")
            except Exception as e:
                logger.debug(f"Failed to get audio duration: {e}")
            
            # Generate AI summary using the extracted transcript
            ai_summary = self._generate_ollama_summary(
                transcript=transcript,
                audio_type=audio_type,
                classification_confidence=classification_confidence,
                metadata=metadata
            )
            
            return ai_summary
            
        except Exception as e:
            logger.error(f"Failed to generate audio AI summary: {e}")
            return None
    
    def _extract_transcript_from_content(self, content: Dict[str, Any]) -> Optional[str]:
        """Extract transcript text from various content structures"""
        
        # Handle mixed content (low confidence classification)
        if content.get("mixed_content"):
            # Try speech analysis first
            speech_analysis = content.get("speech_analysis", {})
            if speech_analysis and not speech_analysis.get("error"):
                transcript = speech_analysis.get("transcript")
                if transcript and len(transcript.strip()) > 10:
                    logger.debug(f"Using transcript from speech analysis: {len(transcript)} chars")
                    return transcript.strip()
            
            # Try music analysis speech fallback
            music_analysis = content.get("music_analysis", {})
            if music_analysis and not music_analysis.get("error"):
                speech_fallback = music_analysis.get("speech_fallback", {})
                if speech_fallback:
                    transcript = speech_fallback.get("transcript")
                    if transcript and len(transcript.strip()) > 10:
                        logger.debug(f"Using transcript from music speech fallback: {len(transcript)} chars")
                        return transcript.strip()
        
        # Handle direct speech content
        elif content.get("transcript"):
            transcript = content.get("transcript")
            if transcript and len(transcript.strip()) > 10:
                logger.debug(f"Using direct transcript: {len(transcript)} chars")
                return transcript.strip()
        
        # Handle speech fallback in music content
        elif content.get("speech_fallback"):
            speech_fallback = content.get("speech_fallback", {})
            transcript = speech_fallback.get("transcript")
            if transcript and len(transcript.strip()) > 10:
                logger.debug(f"Using transcript from speech fallback: {len(transcript)} chars")
                return transcript.strip()
        
        logger.debug("No suitable transcript found in content")
        return None
    
    def _clean_ai_summary_formatting(self, ai_summary: str) -> str:
        """Clean and format AI summary for better readability"""
        if not ai_summary:
            return ai_summary
            
        try:
            # Remove all ** markdown bold formatting
            cleaned_summary = ai_summary.replace('**', '')
            
            import re
            
            # Ensure there's a line break after the main title
            if 'ANALISIS KOMPREHENSIF KANDUNGAN AUDIO' in cleaned_summary:
                cleaned_summary = cleaned_summary.replace(
                    'ANALISIS KOMPREHENSIF KANDUNGAN AUDIO',
                    'ANALISIS KOMPREHENSIF KANDUNGAN AUDIO\n\n'
                )
            
            # Add line breaks before each numbered point (1., 2., 3., etc.)
            # This will separate each section clearly
            pattern = r'(\s)(\d+\.\s*[A-Z][A-Z\s]+?)(\n|[A-Z])'
            cleaned_summary = re.sub(pattern, r'\1\n\2\3', cleaned_summary)
            
            # More aggressive approach: find numbered points and ensure line break before them
            # Pattern matches "text1. TITLE" and becomes "text\n\n1. TITLE"
            pattern = r'([a-z\.])(\d+\.\s*[A-Z][A-Z\s]*[A-Z])'
            cleaned_summary = re.sub(pattern, r'\1\n\n\2', cleaned_summary)
            
            # Add line breaks after numbered point titles
            # Pattern: "1. TOPIK UTAMA Topik utama" becomes "1. TOPIK UTAMA\nTopik utama"
            pattern = r'(\d+\.\s*[A-Z][A-Z\s]+?)([A-Z][a-z])'
            cleaned_summary = re.sub(pattern, r'\1\n\2', cleaned_summary)
            
            # Clean up multiple consecutive newlines (more than 2)
            cleaned_summary = re.sub(r'\n{3,}', '\n\n', cleaned_summary)
            
            # Strip extra whitespace and return
            cleaned_summary = cleaned_summary.strip()
            
            logger.debug(f"AI summary formatting cleaned: {len(cleaned_summary)} chars")
            return cleaned_summary
            
        except Exception as e:
            logger.warning(f"Failed to clean AI summary formatting: {e}")
            # Return original if cleaning fails
            return ai_summary.replace('**', '') if ai_summary else ai_summary