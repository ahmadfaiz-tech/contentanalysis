import os
import json
import hashlib
import time
from typing import Dict, List, Tuple, Optional, Any
from pathlib import Path

import torch
import torch.nn.functional as F
import numpy as np
from PIL import Image
from loguru import logger
from torchvision import models, transforms
import cv2
import re

# Import enhanced analyzer for zero-shot categorization
try:
    from .enhanced_analyzer import get_enhanced_analyzer
    ENHANCED_ANALYZER_AVAILABLE = True
    logger.info("Enhanced analyzer available for zero-shot categorization")
except ImportError:
    ENHANCED_ANALYZER_AVAILABLE = False
    logger.warning("Enhanced analyzer not available - using manual categories")

# Try to import CLIP with fallback options
try:
    import clip
    CLIP_AVAILABLE = True
    logger.info("CLIP loaded successfully from openai/CLIP")
except ImportError:
    try:
        from transformers import CLIPProcessor, CLIPModel
        CLIP_AVAILABLE = "transformers"
        logger.info("Using CLIP from Transformers library")
    except ImportError:
        CLIP_AVAILABLE = False
        logger.warning("CLIP not available, will use ResNet only")

# Optional: Advanced vision-language models
try:
    from transformers import BlipProcessor, BlipForConditionalGeneration
    BLIP_AVAILABLE = True
except ImportError:
    BLIP_AVAILABLE = False

# Optional Ollama import for AI-powered summaries
try:
    import ollama
    OLLAMA_AVAILABLE = True
    logger.info("Ollama client loaded successfully for AI summaries")
except ImportError:
    OLLAMA_AVAILABLE = False
    logger.warning("Ollama not available - AI summaries will use fallback methods")

# Try to import OCR libraries (same as video analyzer)
OCR_BACKEND = None

# Try PaddleOCR first
try:
    from paddleocr import PaddleOCR
    import paddle
    PADDLEOCR_AVAILABLE = True
    logger.info("PaddleOCR import successful for image analysis")
except ImportError as e:
    PADDLEOCR_AVAILABLE = False
    logger.warning(f"PaddleOCR not available for images: {e}")
except Exception as e:
    PADDLEOCR_AVAILABLE = False
    logger.error(f"PaddleOCR import error for images: {e}")

# Try EasyOCR
EASYOCR_AVAILABLE = False
try:
    import easyocr
    EASYOCR_AVAILABLE = True
    logger.info("EasyOCR loaded successfully for image analysis")
except ImportError as e:
    EASYOCR_AVAILABLE = False
    logger.warning(f"EasyOCR not available for images: {e}")
except Exception as e:
    EASYOCR_AVAILABLE = False
    logger.error(f"EasyOCR initialization error for images: {e}")

# Try pytesseract
PYTESSERACT_AVAILABLE = False
try:
    import pytesseract
    PYTESSERACT_AVAILABLE = True
    logger.info("Pytesseract loaded successfully for image analysis")
except ImportError as e:
    PYTESSERACT_AVAILABLE = False
    logger.warning(f"Pytesseract not available for images: {e}")
except Exception as e:
    PYTESSERACT_AVAILABLE = False
    logger.error(f"Pytesseract initialization error for images: {e}")

# Set default OCR backend based on availability (same priority as video)
if PADDLEOCR_AVAILABLE:
    OCR_BACKEND = "paddleocr"
elif PYTESSERACT_AVAILABLE:
    OCR_BACKEND = "pytesseract"
else:
    OCR_BACKEND = None
    
logger.info("Image OCR backends available:")
if PADDLEOCR_AVAILABLE:
    logger.info("  ✓ PaddleOCR")
else:
    logger.error("  ✗ PaddleOCR - NOT AVAILABLE")
if EASYOCR_AVAILABLE:
    logger.info("  ✓ EasyOCR")
else:
    logger.info("  - EasyOCR - Not available")
if PYTESSERACT_AVAILABLE:
    logger.info("  ✓ Pytesseract")
else:
    logger.error("  ✗ Pytesseract - NOT AVAILABLE")
    
if OCR_BACKEND:
    logger.info(f"Default image OCR backend selected: {OCR_BACKEND}")
else:
    logger.error("🚨 CRITICAL: No OCR backend available for images - text extraction will be disabled!")


class ImageAnalyzer:
    """Advanced image analysis using CLIP and ResNet models"""
    
    def __init__(self, config_path: str = "config/models.json"):
        self.config = self._load_config(config_path)
        self.device = self._get_device()
        self.models = {}
        self.processors = {}
        
        # Initialize enhanced analyzer for zero-shot categorization
        self.enhanced_analyzer = None
        if ENHANCED_ANALYZER_AVAILABLE:
            try:
                self.enhanced_analyzer = get_enhanced_analyzer()
                logger.info("Enhanced analyzer initialized for smart categorization")
            except Exception as e:
                logger.warning(f"Could not initialize enhanced analyzer: {e}")
                self.enhanced_analyzer = None
        
        self._initialize_models()
        
    def _load_config(self, config_path: str) -> dict:
        """Load model configuration"""
        with open(config_path, 'r') as f:
            config = json.load(f)
        logger.info(f"Configuration loaded from {config_path}")
        return config
        
    def _get_device(self) -> str:
        """Determine the device to use (GPU/CPU)"""
        if self.config['inference'].get('enable_gpu', True) and torch.cuda.is_available():
            device = "cuda"
            logger.info(f"Using GPU: {torch.cuda.get_device_name(0)}")
        else:
            device = "cpu"
            logger.info("Using CPU for inference")
        return device
        
    def _initialize_models(self):
        """Initialize all AI models"""
        try:
            # Initialize CLIP model
            logger.info("Loading CLIP model...")
            self.models['clip'], self.processors['clip'] = clip.load(
                self.config['clip']['model_name'], 
                device=self.device
            )
            
            # Initialize ResNet model
            logger.info("Loading ResNet model...")
            self.models['resnet'] = models.resnet50(pretrained=True)
            self.models['resnet'].eval()
            self.models['resnet'].to(self.device)
            
            # ResNet preprocessing
            self.processors['resnet'] = transforms.Compose([
                transforms.Resize(256),
                transforms.CenterCrop(224),
                transforms.ToTensor(),
                transforms.Normalize(mean=[0.485, 0.456, 0.406], 
                                   std=[0.229, 0.224, 0.225])
            ])
            
            # Load ImageNet class labels
            self._load_imagenet_labels()
            
            # Initialize BLIP model if available
            if BLIP_AVAILABLE:
                logger.info("Loading BLIP model for image captioning...")
                self.models['blip'] = BlipForConditionalGeneration.from_pretrained(
                    "Salesforce/blip-image-captioning-base"
                )
                self.processors['blip'] = BlipProcessor.from_pretrained(
                    "Salesforce/blip-image-captioning-base"
                )
                self.models['blip'].to(self.device)
                self.models['blip'].eval()
                logger.success("BLIP model loaded successfully")
            else:
                logger.warning("BLIP not available, captions will be based on labels only")
            
            # Initialize OCR reader with proper fallback (same as video analyzer)
            self.ocr_reader = None
            self.ocr_backend = None
            self.fallback_ocr_backends = []
            
            # Build list of OCR backends to try in priority order
            ocr_backends_to_try = []
            
            if PADDLEOCR_AVAILABLE:
                ocr_backends_to_try.append(("paddleocr", "PaddleOCR"))
            
            # Re-enable EasyOCR as fallback (fixed unpacking issue with numpy arrays)
            if EASYOCR_AVAILABLE:
                ocr_backends_to_try.append(("easyocr", "EasyOCR"))
                
            if PYTESSERACT_AVAILABLE:
                ocr_backends_to_try.append(("pytesseract", "Pytesseract"))
            
            # Try each OCR backend until one works
            ocr_initialized = False
            for backend_name, backend_display_name in ocr_backends_to_try:
                if ocr_initialized:
                    # Add remaining backends as fallback options
                    self.fallback_ocr_backends.append(backend_name)
                    continue
                    
                try:
                    logger.info(f"Attempting to initialize {backend_display_name} for image text extraction...")
                    
                    if backend_name == "paddleocr":
                        # Try to initialize PaddleOCR
                        self.ocr_reader = PaddleOCR()
                        self.ocr_backend = "paddleocr"
                        logger.success("PaddleOCR initialized for image analysis")
                        ocr_initialized = True
                        
                    elif backend_name == "easyocr":
                        # Initialize EasyOCR
                        self.ocr_reader = easyocr.Reader(['en'], gpu=False, verbose=False)
                        self.ocr_backend = "easyocr"
                        logger.success("EasyOCR initialized successfully for image analysis")
                        ocr_initialized = True
                        
                    elif backend_name == "pytesseract":
                        # Pytesseract doesn't need initialization
                        self.ocr_reader = "pytesseract"  # Use string marker
                        self.ocr_backend = "pytesseract"
                        logger.success("Pytesseract initialized for image analysis")
                        ocr_initialized = True
                        
                except Exception as e:
                    logger.error(f"🚨 {backend_display_name} initialization failed for images: {e}")
                    if backend_name == "paddleocr":
                        logger.error("PaddleOCR dependency issue in image analyzer - will try fallback backends")
                    continue
            
            if self.ocr_backend:
                logger.info(f"OCR backend '{self.ocr_backend}' initialized successfully for images")
                if self.fallback_ocr_backends:
                    logger.info(f"Fallback OCR backends available for images: {self.fallback_ocr_backends}")
            else:
                logger.warning("✗ No OCR backend could be initialized for images - text extraction disabled!")
                
            logger.success("All models loaded successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize models: {e}")
            raise
            
    def _load_imagenet_labels(self):
        """Load ImageNet class labels for ResNet with extensive animal classification"""
        self.imagenet_labels = {
            # Cats
            281: "tabby cat",
            282: "tiger cat", 
            283: "Persian cat",
            284: "Siamese cat",
            285: "Egyptian cat",
            
            # Dogs
            151: "Chihuahua",
            152: "Japanese spaniel",
            153: "Maltese dog",
            154: "Pekinese",
            155: "Shih-Tzu",
            156: "Blenheim spaniel", 
            157: "papillon",
            158: "toy terrier",
            159: "Rhodesian ridgeback",
            160: "Afghan hound",
            161: "basset",
            162: "beagle",
            163: "bloodhound",
            164: "bluetick",
            165: "black-and-tan coonhound",
            166: "Walker hound",
            167: "English foxhound",
            168: "redbone",
            169: "borzoi",
            170: "Irish wolfhound",
            171: "Italian greyhound",
            172: "whippet",
            173: "Ibizan hound",
            174: "Norwegian elkhound",
            175: "otterhound",
            176: "Saluki",
            177: "Scottish deerhound",
            178: "Weimaraner",
            179: "Staffordshire bullterrier",
            180: "American Staffordshire terrier",
            181: "Bedlington terrier",
            182: "Border terrier",
            183: "Kerry blue terrier",
            184: "Irish terrier",
            185: "Norfolk terrier",
            186: "Norwich terrier",
            187: "Yorkshire terrier",
            188: "wire-haired fox terrier",
            189: "Lakeland terrier",
            190: "Sealyham terrier",
            191: "Airedale",
            192: "cairn",
            193: "Australian terrier",
            194: "Dandie Dinmont",
            195: "Boston bull",
            196: "miniature schnauzer",
            197: "giant schnauzer",
            198: "standard schnauzer",
            199: "Scotch terrier",
            200: "Tibetan terrier",
            201: "silky terrier",
            202: "soft-coated wheaten terrier",
            203: "West Highland white terrier",
            204: "Lhasa",
            205: "flat-coated retriever",
            206: "curly-coated retriever",
            207: "golden retriever",
            208: "Labrador retriever",
            209: "Chesapeake Bay retriever",
            210: "German short-haired pointer",
            211: "vizsla",
            212: "English setter",
            213: "Irish setter",
            214: "Gordon setter",
            215: "Brittany spaniel",
            216: "clumber",
            217: "English springer",
            218: "Welsh springer spaniel",
            219: "cocker spaniel",
            220: "Sussex spaniel",
            221: "Irish water spaniel",
            222: "kuvasz",
            223: "schipperke",
            224: "groenendael",
            225: "malinois",
            226: "briard",
            227: "kelpie",
            228: "komondor",
            229: "Old English sheepdog",
            230: "Shetland sheepdog",
            231: "collie",
            232: "Border collie",
            233: "Bouvier des Flandres",
            234: "Rottweiler",
            235: "German shepherd",
            236: "Doberman",
            237: "miniature pinscher",
            238: "Greater Swiss Mountain dog",
            239: "Bernese mountain dog",
            240: "Appenzeller",
            241: "EntleBucher",
            242: "boxer",
            243: "bull mastiff",
            244: "Tibetan mastiff",
            245: "French bulldog",
            246: "Great Dane",
            247: "Saint Bernard",
            248: "Eskimo dog",
            249: "malamute",
            250: "Siberian husky",
            251: "dalmatian",
            252: "affenpinscher",
            253: "basenji",
            254: "pug",
            255: "Leonberg",
            256: "Newfoundland",
            257: "Great Pyrenees",
            258: "Samoyed",
            259: "Pomeranian",
            260: "chow",
            261: "keeshond",
            262: "Brabancon griffon",
            263: "Pembroke",
            264: "Cardigan",
            265: "toy poodle",
            266: "miniature poodle", 
            267: "standard poodle",
            268: "Mexican hairless",
            269: "timber wolf",
            270: "white wolf",
            271: "red wolf",
            272: "coyote",
            273: "dingo",
            274: "dhole",
            275: "African hunting dog",
            276: "hyena",
            277: "red fox",
            278: "kit fox",
            279: "Arctic fox",
            280: "grey fox",
            
            # Wild Animals
            286: "lynx",
            287: "leopard",
            288: "snow leopard", 
            289: "jaguar",
            290: "lion",
            291: "tiger",
            292: "cheetah",
            293: "brown bear",
            294: "American black bear",
            295: "ice bear",
            296: "sloth bear",
            297: "mongoose",
            298: "meerkat", 
            299: "tiger beetle",
            300: "ladybug",
            
            # Primates
            365: "chimpanzee",
            366: "gibbon", 
            367: "siamang",
            368: "guenon",
            369: "patas",
            370: "baboon",
            371: "macaque",
            372: "langur",
            373: "colobus",
            374: "proboscis monkey",
            375: "marmoset",
            376: "capuchin",
            377: "howler monkey",
            378: "titi",
            379: "spider monkey",
            380: "squirrel monkey",
            381: "Madagascar cat",
            382: "indri",
            
            # Marine Life
            0: "tench",
            1: "goldfish",
            2: "great white shark",
            3: "tiger shark",
            4: "hammerhead",
            5: "electric ray",
            6: "stingray",
            7: "cock",
            8: "hen",
            9: "ostrich",
            10: "brambling",
            11: "goldfinch",
            12: "house finch",
            13: "junco",
            14: "indigo bunting",
            15: "robin",
            16: "bulbul",
            17: "jay",
            18: "magpie",
            19: "chickadee",
            20: "water ouzel",
            21: "kite",
            22: "bald eagle",
            23: "vulture",
            24: "great grey owl",
            
            # Farm Animals
            345: "pig",
            346: "wild boar", 
            347: "warthog",
            348: "hippopotamus",
            349: "ox",
            350: "water buffalo",
            351: "bison",
            
            # Other Animals
            383: "porcupine",
            384: "fox squirrel",
            385: "marmot",
            386: "beaver",
            387: "guinea pig",
            388: "sorrel",
            389: "zebra",
            390: "hog",
            391: "wild boar",
            392: "warthog",
            393: "hippopotamus",
            
            # Insects & Small Creatures
            394: "bee",
            395: "ant",
            396: "grasshopper",
            397: "cricket",
            
            # Reptiles & Amphibians
            31: "bullfrog",
            32: "tree frog",
            33: "tailed frog",
            34: "loggerhead",
            35: "leatherback turtle", 
            36: "mud turtle",
            37: "terrapin",
            38: "box turtle",
            39: "banded gecko",
            40: "common iguana",
            41: "American chameleon",
            42: "whiptail",
            43: "agama",
            44: "frilled lizard",
            45: "alligator lizard",
            46: "Gila monster",
            47: "green lizard",
            48: "African chameleon",
            49: "Komodo dragon",
            50: "African crocodile",
            51: "American alligator",
            52: "triceratops",
            53: "thunder snake",
            54: "ringneck snake",
            55: "hognose snake",
            56: "green snake",
            57: "king snake",
            58: "garter snake",
            59: "water snake",
            60: "vine snake",
            61: "night snake",
            62: "boa constrictor",
            63: "rock python",
            64: "Indian cobra",
            65: "green mamba",
            66: "sea snake",
            67: "horned viper",
            68: "diamondback",
            69: "sidewinder",
            
            # Non-animal items (keep some for context)
            928: "ice cream",
            963: "pizza",
            109: "brain coral",
            973: "coral reef",
            980: "volcano"
        }
        
    def _clean_extracted_text(self, text: str) -> str:
        """Clean extracted text by removing noise characters and symbols (same as video analyzer)"""
        if not text:
            return ""
        
        # Remove common OCR noise characters
        # @ symbols, | separators, and other character noise
        
        # Clean text step by step
        cleaned = text
        
        # Remove @ symbols that appear as prefixes (e.g., "@ORANG" -> "ORANG")
        cleaned = re.sub(r'@+', '', cleaned)
        
        # Replace | separators with spaces (e.g., "DOSA UNTUK | JUSTIFY" -> "DOSA UNTUK JUSTIFY")
        cleaned = re.sub(r'\s*\|\s*', ' ', cleaned)
        
        # Remove other common OCR noise characters
        noise_chars = ['~', '`', '^', '_', '#', '$', '%', '&', '*', '=', '+', '<', '>', '{', '}', '[', ']']
        for char in noise_chars:
            cleaned = cleaned.replace(char, '')
        
        # Clean up multiple spaces
        cleaned = re.sub(r'\s+', ' ', cleaned)
        
        # Remove leading/trailing whitespace
        cleaned = cleaned.strip()
        
        if cleaned != text and cleaned:
            logger.debug(f"Image text cleaned: '{text}' -> '{cleaned}'")
        
        return cleaned
    
    def _extract_text_from_image(self, image_path: str) -> str:
        """Extract text from image using available OCR backend (adapted from video analyzer)"""
        try:
            if not self.ocr_reader or not self.ocr_backend:
                logger.debug("No OCR backend available for image")
                return ""
            
            logger.debug(f"Attempting OCR on image using {self.ocr_backend}: {image_path}")
            extracted_texts = []
            
            if self.ocr_backend == "paddleocr":
                # PaddleOCR processing
                results = self.ocr_reader.ocr(image_path)
                
                if results and len(results) > 0:
                    result = results[0]  # Get first result
                    
                    texts = []
                    scores = []
                    
                    # Try different ways to access text and confidence (same as video analyzer)
                    if hasattr(result, 'img') and hasattr(result, 'json'):
                        try:
                            json_data = result.json()
                            if isinstance(json_data, dict):
                                if 'rec_texts' in json_data and 'rec_scores' in json_data:
                                    texts = json_data['rec_texts']
                                    scores = json_data['rec_scores']
                                elif 'text' in json_data and 'score' in json_data:
                                    texts = json_data['text']
                                    scores = json_data['score']
                        except:
                            pass
                    
                    # Method 2: Try direct attribute access
                    if not texts and hasattr(result, 'rec_texts'):
                        texts = result.rec_texts
                    if not scores and hasattr(result, 'rec_scores'):
                        scores = result.rec_scores
                    
                    # Method 3: Try as dict-like object
                    if not texts and hasattr(result, '__getitem__'):
                        try:
                            if 'rec_texts' in result:
                                texts = result['rec_texts']
                            if 'rec_scores' in result:
                                scores = result['rec_scores']
                        except:
                            pass
                    
                    # Method 4: Try as list/tuple
                    if not texts and isinstance(result, (list, tuple)) and len(result) > 0:
                        if isinstance(result[0], (list, tuple)) and len(result[0]) >= 2:
                            for item in result[0]:
                                if len(item) >= 2 and isinstance(item[1], (list, tuple)) and len(item[1]) >= 2:
                                    texts.append(item[1][0])
                                    scores.append(item[1][1])
                    
                    if texts and scores:
                        logger.debug(f"PaddleOCR found {len(texts)} text elements in image")
                        for i, text in enumerate(texts):
                            if i < len(scores):
                                confidence = float(scores[i]) if isinstance(scores[i], (int, float)) else 0.0
                                logger.debug(f"Image OCR text: '{text}' (confidence: {confidence:.2f})")
                                if confidence > 0.5:  # Only high confidence text
                                    extracted_texts.append(str(text).strip())
                                    
            elif self.ocr_backend == "easyocr":
                # EasyOCR processing (same preprocessing as video analyzer)
                img = cv2.imread(image_path)
                if img is None:
                    logger.error(f"Could not load image: {image_path}")
                    return ""
                
                # Convert to grayscale for EasyOCR
                if len(img.shape) == 3:
                    gray_img = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
                else:
                    gray_img = img.copy()
                
                # Ensure exactly 2D shape for EasyOCR
                if len(gray_img.shape) == 3:
                    gray_img = np.squeeze(gray_img)
                
                if len(gray_img.shape) == 3 and gray_img.shape[2] == 1:
                    gray_img = gray_img[:, :, 0]
                
                # Final validation - MUST be exactly 2D
                if len(gray_img.shape) != 2:
                    logger.error(f"CRITICAL: Grayscale image has wrong dimensions: {gray_img.shape}")
                    return ""
                
                # Ensure proper data type
                if gray_img.dtype != np.uint8:
                    gray_img = gray_img.astype(np.uint8)
                
                logger.debug(f"✓ Final grayscale image for EasyOCR: shape={gray_img.shape}, dtype={gray_img.dtype}")
                
                try:
                    # Use same progressive fallback as video analyzer
                    easyocr_attempts = [
                        ("numpy array, detail=1", lambda: self.ocr_reader.readtext(gray_img, detail=1)),
                        ("numpy array, detail=1, paragraph=False", lambda: self.ocr_reader.readtext(gray_img, detail=1, paragraph=False)),
                        ("file path, detail=1", lambda: self.ocr_reader.readtext(image_path, detail=1)),
                        ("file path, default", lambda: self.ocr_reader.readtext(image_path))
                    ]
                    
                    results = None
                    last_error = None
                    
                    for attempt_name, attempt_func in easyocr_attempts:
                        try:
                            logger.debug(f"EasyOCR attempt: {attempt_name}")
                            results = attempt_func()
                            logger.debug(f"EasyOCR success with {attempt_name}: {len(results) if results else 0} results found")
                            break
                        except Exception as attempt_error:
                            logger.warning(f"EasyOCR attempt '{attempt_name}' failed: {attempt_error}")
                            last_error = attempt_error
                            continue
                    
                    if results is None:
                        raise last_error if last_error else Exception("All EasyOCR attempts failed")
                        
                except Exception as readtext_error:
                    logger.error(f"EasyOCR failed for image: {readtext_error}")
                    results = []
                
                # Process EasyOCR results
                if results:
                    logger.debug(f"EasyOCR found {len(results)} text elements in image")
                    for result in results:
                        try:
                            text = ""
                            confidence = 0.0
                            
                            if isinstance(result, (list, tuple)):
                                if len(result) >= 3:
                                    # Standard EasyOCR format: [bbox, text, confidence]
                                    text = result[1]
                                    confidence = result[2]
                                elif len(result) == 2:
                                    text = result[0]
                                    confidence = result[1]
                                elif len(result) == 1:
                                    text = result[0]
                                    confidence = 1.0
                            elif isinstance(result, str):
                                text = result
                                confidence = 1.0
                            
                            # Ensure text is string and confidence is numeric
                            text = str(text).strip() if text else ""
                            confidence = float(confidence) if isinstance(confidence, (int, float)) else 0.0
                                
                            if text and confidence > 0.5:  # Only high confidence text
                                logger.debug(f"Image OCR text accepted: '{text}' (confidence: {confidence:.2f})")
                                extracted_texts.append(text)
                                
                        except Exception as e:
                            logger.error(f"Error processing EasyOCR result: {e}")
                            continue
                            
            elif self.ocr_backend == "pytesseract":
                # Pytesseract processing
                try:
                    import pytesseract
                    
                    image = Image.open(image_path)
                    # Get text with confidence scores
                    data = pytesseract.image_to_data(image, output_type=pytesseract.Output.DICT)
                    
                    n_boxes = len(data['text'])
                    for i in range(n_boxes):
                        text = str(data['text'][i]).strip()
                        conf = int(data['conf'][i]) if data['conf'][i] != -1 else 0
                        
                        if conf > 50 and text:  # Confidence threshold for pytesseract
                            logger.debug(f"Image OCR text: '{text}' (confidence: {conf}%)")
                            extracted_texts.append(text)
                            
                except Exception as pytesseract_error:
                    logger.error(f"Pytesseract failed for image: {pytesseract_error}")
            
            # Join and clean extracted texts
            final_text = " | ".join(extracted_texts) if extracted_texts else ""
            
            # Clean the extracted text to remove noise
            if final_text:
                cleaned_text = self._clean_extracted_text(final_text)
                if cleaned_text:
                    logger.info(f"[{self.ocr_backend}] Image extracted text: '{cleaned_text}'")
                    return cleaned_text
                else:
                    logger.debug(f"[{self.ocr_backend}] Image text cleaned to empty, original: '{final_text}'")
            
            return cleaned_text if 'cleaned_text' in locals() else ""
            
        except Exception as e:
            logger.error(f"OCR text extraction failed for image {image_path} using {self.ocr_backend}: {e}")
            return ""
        
    def analyze_image(self, image_path: str) -> Dict[str, Any]:
        """
        Comprehensive image analysis
        
        Args:
            image_path: Path to the image file
            
        Returns:
            Dictionary containing analysis results
        """
        start_time = time.time()
        
        # Load and validate image
        image = self._load_image(image_path)
        if image is None:
            return {"error": "Failed to load image"}
            
        # Calculate file hash
        file_hash = self._calculate_file_hash(image_path)
        
        # Get image metadata
        metadata = self._extract_metadata(image)
        
        # Run CLIP analysis
        clip_results = self._analyze_with_clip(image)
        
        # Run ResNet analysis
        resnet_results = self._analyze_with_resnet(image)
        
        # Extract features for similarity search
        feature_vector = self._extract_feature_vector(image)
        
        # Extract text from image using OCR
        extracted_text = self._extract_text_from_image(image_path)
        
        # Combine results
        labels = self._combine_labels(clip_results, resnet_results)
        confidence_scores = self._calculate_confidence_scores(labels)
        
        # Generate image caption first (needed for smart categorization)
        caption = self._generate_caption(image) if BLIP_AVAILABLE else None
        
        # Smart categorization using caption, labels, and extracted text
        category = self._determine_category(labels, extracted_text, caption)
        
        # Generate Malay summary with improved categorization
        malay_summary = self._generate_malay_summary(labels, caption, category, extracted_text)
        
        processing_time = time.time() - start_time
        
        return {
            "file_hash": file_hash,
            "labels": labels,
            "confidence_scores": confidence_scores,
            "feature_vector": feature_vector.tolist(),
            "metadata": metadata,
            "category": category,
            "caption": caption,
            "malay_summary": malay_summary,
            "extracted_texts": [extracted_text] if extracted_text else [],  # Convert to list format like video analyzer
            "processing_time": processing_time,
            "clip_results": clip_results,
            "resnet_results": resnet_results
        }
        
    def _load_image(self, image_path: str) -> Optional[Image.Image]:
        """Load and validate image file"""
        try:
            image = Image.open(image_path).convert('RGB')
            logger.info(f"Image loaded: {image_path}")
            return image
        except Exception as e:
            logger.error(f"Failed to load image {image_path}: {e}")
            return None
            
    def _calculate_file_hash(self, file_path: str) -> str:
        """Calculate SHA256 hash of file"""
        sha256_hash = hashlib.sha256()
        with open(file_path, "rb") as f:
            for byte_block in iter(lambda: f.read(4096), b""):
                sha256_hash.update(byte_block)
        return sha256_hash.hexdigest()
        
    def _extract_metadata(self, image: Image.Image) -> dict:
        """Extract image metadata"""
        metadata = {
            "width": image.width,
            "height": image.height,
            "mode": image.mode,
            "format": image.format,
            "size_bytes": image.width * image.height * len(image.getbands()),
            "aspect_ratio": round(image.width / image.height, 2)
        }
        
        # Extract EXIF data if available
        if hasattr(image, '_getexif') and image._getexif():
            exif = image._getexif()
            metadata["has_exif"] = True
        else:
            metadata["has_exif"] = False
            
        return metadata
        
    def _analyze_with_clip(self, image: Image.Image) -> Dict[str, float]:
        """Analyze image using CLIP model"""
        try:
            # Preprocess image
            image_tensor = self.processors['clip'](image).unsqueeze(0).to(self.device)
            
            # Get custom labels from config
            text_labels = self.config.get('custom_labels', [
                "a photo of a cat",
                "a photo of a dog",
                "a photo of food",
                "a photo of a person",
                "a photo of nature"
            ])
            
            # Tokenize text labels
            text_tokens = clip.tokenize(text_labels).to(self.device)
            
            # Calculate similarities
            with torch.no_grad():
                image_features = self.models['clip'].encode_image(image_tensor)
                text_features = self.models['clip'].encode_text(text_tokens)
                
                # Normalize features
                image_features = image_features / image_features.norm(dim=1, keepdim=True)
                text_features = text_features / text_features.norm(dim=1, keepdim=True)
                
                # Calculate cosine similarity
                similarity = (100.0 * image_features @ text_features.T).softmax(dim=-1)
                
            # Convert to dictionary
            results = {}
            for i, label in enumerate(text_labels):
                clean_label = label.replace("a photo of ", "").replace("a ", "")
                results[clean_label] = float(similarity[0][i])
                
            return results
            
        except Exception as e:
            logger.error(f"CLIP analysis failed: {e}")
            return {}
            
    def _analyze_with_resnet(self, image: Image.Image) -> Dict[str, float]:
        """Analyze image using ResNet model"""
        try:
            # Preprocess image
            image_tensor = self.processors['resnet'](image).unsqueeze(0).to(self.device)
            
            # Get predictions
            with torch.no_grad():
                outputs = self.models['resnet'](image_tensor)
                probabilities = F.softmax(outputs, dim=1)
                
            # Get top 5 predictions
            top5_prob, top5_idx = torch.topk(probabilities, 5)
            
            results = {}
            for i in range(5):
                idx = int(top5_idx[0][i])
                prob = float(top5_prob[0][i])
                
                # Get label if available
                label = self.imagenet_labels.get(idx, f"class_{idx}")
                if prob > self.config['inference']['confidence_threshold']:
                    results[label] = prob
                    
            return results
            
        except Exception as e:
            logger.error(f"ResNet analysis failed: {e}")
            return {}
            
    def _extract_feature_vector(self, image: Image.Image) -> np.ndarray:
        """Extract feature vector for similarity search"""
        try:
            # Use CLIP image features as the feature vector
            image_tensor = self.processors['clip'](image).unsqueeze(0).to(self.device)
            
            with torch.no_grad():
                features = self.models['clip'].encode_image(image_tensor)
                features = features / features.norm(dim=1, keepdim=True)
                
            return features.cpu().numpy().flatten()
            
        except Exception as e:
            logger.error(f"Feature extraction failed: {e}")
            return np.zeros(512)  # Return zero vector on failure
            
    def _combine_labels(self, clip_results: dict, resnet_results: dict) -> Dict[str, float]:
        """Combine results from multiple models"""
        combined = {}
        
        # Add CLIP results with weight
        for label, score in clip_results.items():
            if score > self.config['inference']['confidence_threshold']:
                combined[label] = score * 0.7  # CLIP weight
                
        # Add ResNet results with weight
        for label, score in resnet_results.items():
            if label in combined:
                combined[label] = (combined[label] + score * 0.3) / 2
            else:
                combined[label] = score * 0.3  # ResNet weight
                
        # Sort by score and limit to max labels
        sorted_labels = dict(sorted(combined.items(), 
                                  key=lambda x: x[1], 
                                  reverse=True)[:self.config['inference']['max_labels']])
        
        return sorted_labels
        
    def _calculate_confidence_scores(self, labels: dict) -> dict:
        """Calculate confidence scores for detected labels"""
        if not labels:
            return {}
            
        # Normalize scores to sum to 1
        total = sum(labels.values())
        return {label: score/total for label, score in labels.items()}
        
    def _determine_category(self, labels: dict, extracted_text: str = None, caption: str = None) -> str:
        """Smart category determination using zero-shot classification"""
        # Try zero-shot classification first (more intelligent)
        if self.enhanced_analyzer:
            try:
                # Create comprehensive text for categorization
                analysis_text = self._create_analysis_text(labels, extracted_text, caption)
                
                if analysis_text:
                    # Generate smart categories from the content
                    smart_categories = self._generate_smart_categories(analysis_text, labels)
                    
                    if smart_categories:
                        # Use zero-shot to determine best category
                        categorization = self.enhanced_analyzer.categorize_with_zero_shot(
                            analysis_text, 
                            smart_categories
                        )
                        
                        if categorization:
                            # Return highest scoring category
                            top_category = max(categorization.items(), key=lambda x: x[1])
                            logger.info(f"Zero-shot categorization: {top_category[0]} (confidence: {top_category[1]:.3f})")
                            return top_category[0]
                            
            except Exception as e:
                logger.warning(f"Smart categorization failed, falling back to manual: {e}")
        
        # Fallback to manual categorization (legacy method)
        return self._manual_categorization_fallback(labels, extracted_text)
    
    def _create_analysis_text(self, labels: dict, extracted_text: str = None, caption: str = None) -> str:
        """Create comprehensive text for zero-shot analysis"""
        text_parts = []
        
        # Add caption if available
        if caption and caption.strip():
            text_parts.append(caption.strip())
        
        # Add extracted text
        if extracted_text and extracted_text.strip():
            text_parts.append(extracted_text.strip())
            
        # Add top labels as context
        if labels:
            top_labels = list(labels.keys())[:5]  # Top 5 labels
            text_parts.append(" ".join(top_labels))
        
        return ". ".join(text_parts) if text_parts else ""
    
    def _generate_smart_categories(self, analysis_text: str, labels: dict) -> List[str]:
        """Generate intelligent category options based on content"""
        # Base categories that cover most content types
        base_categories = [
            "vehicles", "transportation", "racing", "sports", "automotive",
            "news", "politics", "entertainment", "music", "dance", "performance",
            "people", "portrait", "human", "person", "family",
            "animals", "pets", "wildlife", "nature", "landscape",
            "food", "cooking", "meal", "restaurant",
            "technology", "computer", "phone", "gadget", "electronic",
            "art", "painting", "design", "creative", "architecture", 
            "fashion", "clothing", "style", "beauty",
            "business", "office", "work", "professional", "meeting",
            "education", "school", "learning", "academic", "study",
            "travel", "vacation", "tourism", "adventure",
            "home", "interior", "furniture", "domestic",
            "health", "medical", "fitness", "exercise", "wellness",
            "science", "research", "laboratory", "experiment",
            "military", "police", "security", "defense",
            "religion", "spiritual", "ceremony", "celebration"
        ]
        
        # Add content-specific categories based on analysis
        text_lower = analysis_text.lower()
        specific_categories = []
        
        # Vehicle/transportation specific
        if any(word in text_lower for word in ["car", "mercedes", "bmw", "toyota", "f1", "racing", "formula", "vehicle", "truck", "bus", "motorcycle"]):
            specific_categories.extend(["racing car", "formula one", "luxury car", "sports car", "motor vehicle"])
        
        # Science fiction / alien content
        if any(word in text_lower for word in ["alien", "ufo", "extraterrestrial", "space", "sci-fi", "science fiction"]):
            specific_categories.extend(["science fiction", "alien", "extraterrestrial", "space", "ufo", "fantasy"])
            
        # Prehistoric content
        if any(word in text_lower for word in ["dinosaur", "prehistoric", "fossil", "jurassic", "paleontology"]):
            specific_categories.extend(["prehistoric", "dinosaur", "paleontology", "fossil", "ancient"])
        
        # News/political content
        if any(word in text_lower for word in ["minister", "politician", "government", "news", "press", "announcement"]):
            specific_categories.extend(["political news", "government announcement", "press conference", "politics"])
        
        # Combine and deduplicate
        all_categories = list(set(base_categories + specific_categories))
        
        # Limit to reasonable number for zero-shot performance
        return all_categories[:30]
    
    def _manual_categorization_fallback(self, labels: dict, extracted_text: str = None) -> str:
        """Fallback manual categorization (original method)"""
        if not labels:
            return "uncategorized"
            
        categories = self.config.get('categories', {})
        category_scores = {}
        
        # News indicators check
        if extracted_text:
            text_lower = extracted_text.lower()
            news_indicators = [
                'beautifulnara', 'berita', 'news', 'akhbar', 
                'fuziah salleh', 'menteri', 'minister', 'politik',
                'kerajaan', 'government', 'parlimen', 'parliament',
                'warga emas', 'rm100', 'kenyataan', 'statement'
            ]
            
            for indicator in news_indicators:
                if indicator in text_lower:
                    category_scores['news'] = category_scores.get('news', 0) + 0.5
        
        # Standard label matching
        for category, keywords in categories.items():
            score = category_scores.get(category, 0)
            for label in labels:
                for keyword in keywords:
                    if keyword.lower() in label.lower():
                        score += labels[label]
            if score > 0:
                category_scores[category] = score
                
        if category_scores:
            return max(category_scores, key=category_scores.get)
        
        return "other"
        
    def batch_analyze(self, image_paths: List[str], batch_size: int = 32) -> List[dict]:
        """Analyze multiple images in batches"""
        results = []
        
        for i in range(0, len(image_paths), batch_size):
            batch = image_paths[i:i+batch_size]
            logger.info(f"Processing batch {i//batch_size + 1}/{(len(image_paths)-1)//batch_size + 1}")
            
            for image_path in batch:
                result = self.analyze_image(image_path)
                result['file_path'] = image_path
                results.append(result)
                
        return results
        
    def analyze_similarity(self, image_path1: str, image_path2: str) -> float:
        """Calculate similarity between two images"""
        # Extract feature vectors
        image1 = self._load_image(image_path1)
        image2 = self._load_image(image_path2)
        
        if image1 is None or image2 is None:
            return 0.0
            
        features1 = self._extract_feature_vector(image1)
        features2 = self._extract_feature_vector(image2)
        
        # Calculate cosine similarity
        similarity = np.dot(features1, features2) / (np.linalg.norm(features1) * np.linalg.norm(features2))
        
        return float(similarity)
    
    def _generate_caption(self, image: Image.Image) -> str:
        """Generate image caption using BLIP model"""
        try:
            # Prepare image for BLIP
            inputs = self.processors['blip'](image, return_tensors="pt").to(self.device)
            
            # Generate caption
            with torch.no_grad():
                output = self.models['blip'].generate(**inputs, max_length=50, num_beams=5)
                caption = self.processors['blip'].decode(output[0], skip_special_tokens=True)
            
            return caption
            
        except Exception as e:
            logger.error(f"Caption generation failed: {e}")
            return ""
    
    def _generate_malay_summary(self, labels: dict, caption: str = None, category: str = "other", extracted_text: str = None) -> str:
        """Generate comprehensive Malay summary based on detected category and content"""
        try:
            # First, analyze the caption and labels to identify the main subject
            main_subject = self._identify_main_subject(caption, labels)
            
            # Generate summary based on detected category (supports dynamic categories)
            category_lower = category.lower()
            
            # Handle dynamic vehicle/transportation categories  
            if any(word in category_lower for word in ["vehicle", "racing", "automotive", "car", "formula", "transportation"]):
                return self._generate_vehicles_summary(labels, caption, main_subject, extracted_text, category)
            
            # Handle science fiction/alien categories
            elif any(word in category_lower for word in ["alien", "extraterrestrial", "science fiction", "ufo", "space"]):
                return self._generate_scifi_summary(labels, caption, main_subject, extracted_text, category)
            
            # Handle prehistoric/dinosaur categories
            elif any(word in category_lower for word in ["prehistoric", "dinosaur", "fossil", "ancient"]):
                return self._generate_prehistoric_summary(labels, caption, main_subject, extracted_text, category)
            
            # Original static categories
            elif category == "news":
                return self._generate_news_summary(labels, caption, main_subject, extracted_text)
            elif category == "animals":
                return self._generate_animal_summary(labels, caption, main_subject, extracted_text)
            elif category == "people":
                return self._generate_people_summary(labels, caption, main_subject, extracted_text)
            elif category == "education":
                return self._generate_education_summary(labels, caption, main_subject, extracted_text)
            elif category == "entertainment":
                return self._generate_entertainment_summary(labels, caption, main_subject, extracted_text)
            elif category == "food":
                return self._generate_food_summary(labels, caption, main_subject, extracted_text)
            elif category == "nature":
                return self._generate_nature_summary(labels, caption, main_subject, extracted_text)
            elif category == "technology":
                return self._generate_technology_summary(labels, caption, main_subject, extracted_text)
            else:
                return self._generate_dynamic_summary(labels, caption, main_subject, category, extracted_text)
            
        except Exception as e:
            logger.error(f"Malay summary generation failed: {e}")
            return "Analisis gambar telah selesai tetapi ringkasan tidak dapat dijana."
    
    def _identify_main_subject(self, caption: str = None, labels: dict = None) -> dict:
        """Identify the main subject from BLIP caption and labels"""
        subject_info = {
            "type": "unknown",
            "subject": None,
            "action": None,
            "location": None,
            "visual_details": {}
        }
        
        if not caption and not labels:
            return subject_info
            
        caption_lower = caption.lower() if caption else ""
        
        # Identify human subjects
        human_indicators = ["man", "woman", "person", "people", "child", "boy", "girl", "baby"]
        for indicator in human_indicators:
            if indicator in caption_lower:
                subject_info["type"] = "human"
                # Check woman FIRST (before man) to avoid "woman" matching "man"
                if "woman" in caption_lower:
                    subject_info["subject"] = "perempuan"
                elif "man" in caption_lower:
                    subject_info["subject"] = "lelaki"
                elif "child" in caption_lower or "boy" in caption_lower or "girl" in caption_lower:
                    subject_info["subject"] = "kanak-kanak"
                else:
                    subject_info["subject"] = "orang"
                break
        
        # Also check labels for human detection if not found in caption
        if subject_info["type"] == "unknown" and labels:
            for label in labels:
                label_lower = label.lower()
                if any(human_word in label_lower for human_word in ["person", "man", "woman", "people", "human"]):
                    subject_info["type"] = "human"
                    if "woman" in label_lower:
                        subject_info["subject"] = "perempuan"
                    elif "man" in label_lower:
                        subject_info["subject"] = "lelaki"
                    else:
                        subject_info["subject"] = "orang"
                    break
        
        # Identify animal subjects
        if subject_info["type"] == "unknown":
            animal_indicators = ["dog", "cat", "bird", "horse", "cow", "pig", "sheep", "tiger", "lion", "elephant"]
            for animal in animal_indicators:
                if animal in caption_lower:
                    subject_info["type"] = "animal"
                    subject_info["subject"] = self._translate_animal(animal)
                    break
            
            # Check labels for animals too
            if subject_info["type"] == "unknown" and labels:
                for label in labels:
                    for animal in animal_indicators:
                        if animal in label.lower():
                            subject_info["type"] = "animal"
                            subject_info["subject"] = self._translate_animal(animal)
                            break
                    if subject_info["type"] == "animal":
                        break
        
        # Identify actions - first from caption, then from labels
        actions = {
            "speaking": "bercakap", "talking": "bercakap", "presenting": "membentangkan",
            "holding": "memegang", "sitting": "duduk", "standing": "berdiri",
            "walking": "berjalan", "running": "berlari", "playing": "bermain",
            "eating": "makan", "drinking": "minum", "reading": "membaca",
            "looking": "melihat", "smiling": "tersenyum", "jumping": "melompat",
            "dancing": "menari", "performing": "persembahan", "singing": "menyanyi",
            "exercising": "bersenam", "posing": "berposing", "moving": "bergerak",
            "celebrating": "meraikan", "clapping": "bertepuk tangan"
        }
        
        # First try from caption
        for eng_action, malay_action in actions.items():
            if eng_action in caption_lower:
                subject_info["action"] = malay_action
                break
        
        # If no action found in caption, try from labels
        if not subject_info["action"] and labels:
            for label in labels:
                label_lower = label.lower()
                for eng_action, malay_action in actions.items():
                    if eng_action in label_lower:
                        subject_info["action"] = malay_action
                        break
                if subject_info["action"]:
                    break
            
            # Also check for specific entertainment actions in labels
            if not subject_info["action"]:
                if any("dance" in label.lower() for label in labels):
                    subject_info["action"] = "menari"
                elif any("music" in label.lower() or "musician" in label.lower() for label in labels):
                    subject_info["action"] = "persembahan muzik"
                elif any("performance" in label.lower() or "performer" in label.lower() for label in labels):
                    subject_info["action"] = "persembahan"
                elif any("sport" in label.lower() for label in labels):
                    subject_info["action"] = "bersukan"
        
        # Extract visual details from caption
        if caption:
            subject_info["visual_details"] = self._extract_visual_details(caption)
        
        # Identify locations
        locations = {
            "park": "taman", "building": "bangunan", "house": "rumah",
            "street": "jalan", "beach": "pantai", "forest": "hutan",
            "room": "bilik", "kitchen": "dapur", "garden": "taman",
            "stage": "panggung", "studio": "studio", "theater": "teater"
        }
        for eng_location, malay_location in locations.items():
            if eng_location in caption_lower:
                subject_info["location"] = malay_location
                break
                
        # Also check labels for locations
        if not subject_info["location"] and labels:
            for label in labels:
                label_lower = label.lower()
                for eng_location, malay_location in locations.items():
                    if eng_location in label_lower:
                        subject_info["location"] = malay_location
                        break
                if subject_info["location"]:
                    break
                
        return subject_info
    
    def _translate_animal(self, animal: str) -> str:
        """Translate animal names to Malay"""
        animal_translations = {
            "dog": "anjing", "cat": "kucing", "bird": "burung", "horse": "kuda",
            "cow": "lembu", "pig": "babi", "sheep": "biri-biri", "tiger": "harimau",
            "lion": "singa", "elephant": "gajah", "monkey": "monyet",
            "fish": "ikan", "rabbit": "arnab", "duck": "itik"
        }
        return animal_translations.get(animal.lower(), animal)
    
    def _generate_news_summary(self, labels: dict, caption: str, main_subject: dict, extracted_text: str = None) -> str:
        """Generate summary for news category"""
        parts = []
        
        # Identify if it's a political figure speaking
        if main_subject["type"] == "human":
            if main_subject["subject"]:
                parts.append(f"Gambar ini menunjukkan seorang {main_subject['subject']}")
            else:
                parts.append("Gambar ini menunjukkan seseorang")
            
            # Add specific context from extracted text
            if extracted_text and extracted_text.strip():
                text_lower = extracted_text.lower()
                
                # Identify the speaker
                if "fuziah salleh" in text_lower:
                    parts[0] = "Gambar ini menunjukkan Fuziah Salleh"
                    
                # Add action
                if main_subject["action"]:
                    if "microphone" in caption.lower() or "mikrofon" in text_lower:
                        parts.append(f"sedang {main_subject['action']} menggunakan mikrofon")
                    else:
                        parts.append(f"sedang {main_subject['action']}")
                elif "microphone" in caption.lower():
                    parts.append("sedang bercakap menggunakan mikrofon")
                    
                # Add the news context
                if "rm100" in text_lower and "warga emas" in text_lower:
                    parts.append("membuat kenyataan berkenaan RM100 untuk warga emas")
                elif "cukup" in text_lower:
                    parts.append("membuat kenyataan berkenaan isu sara hidup")
                else:
                    parts.append("dalam konteks berita atau kenyataan rasmi")
                    
                # Add source if detected
                if "beautifulnara" in text_lower:
                    parts.append("Sumber: beautifulnara.com")
            else:
                # Generic news content
                parts.append("dalam konteks berita semasa")
        else:
            # Non-human news content
            parts.append("Gambar ini menunjukkan kandungan berita")
            
            if extracted_text and extracted_text.strip():
                text_lower = extracted_text.lower()
                if "rm100" in text_lower and "warga emas" in text_lower:
                    parts.append("berkenaan isu RM100 untuk warga emas")
                    
        return ". ".join(parts) + "."
    
    def _generate_entertainment_summary(self, labels: dict, caption: str, main_subject: dict, extracted_text: str = None) -> str:
        """Generate summary for entertainment category"""
        parts = []
        
        if main_subject["type"] == "human":
            if main_subject["subject"]:
                parts.append(f"Gambar ini menunjukkan seorang {main_subject['subject']}")
            else:
                parts.append("Gambar ini menunjukkan seseorang")
                
            # Extract visual details from caption
            visual_details = self._extract_visual_details(caption)
            
            # Add clothing/appearance details
            if visual_details.get("clothing"):
                parts.append(f"berpakaian {visual_details['clothing']}")
                
            # Add action with enhanced detection
            action = main_subject.get("action")
            if not action and labels:
                # Try to infer action from labels
                if any("dance" in label.lower() for label in labels):
                    action = "menari"
                elif any("music" in label.lower() for label in labels):
                    action = "persembahan muzik"
                elif any("performance" in label.lower() or "performing" in label.lower() for label in labels):
                    action = "persembahan"
                    
            if action:
                parts.append(f"sedang {action}")
                
            # Add location/background details
            if visual_details.get("background"):
                parts.append(f"di hadapan latar {visual_details['background']}")
            elif visual_details.get("location"):
                parts.append(f"di {visual_details['location']}")
                
            # Add entertainment context
            if labels:
                # Check what type of entertainment
                if any("dance" in label.lower() for label in labels):
                    parts.append("dalam konteks tarian dan hiburan")
                elif any("music" in label.lower() for label in labels):
                    parts.append("dalam konteks muzik dan hiburan")
                elif any("performance" in label.lower() for label in labels):
                    parts.append("dalam konteks persembahan hiburan")
                else:
                    parts.append("dalam konteks hiburan")
            else:
                parts.append("dalam konteks hiburan")
                
        else:
            # Non-human entertainment content
            parts.append("Gambar ini menunjukkan kandungan hiburan")
            
            if labels:
                entertainment_types = []
                for label in labels:
                    label_lower = label.lower()
                    if "dance" in label_lower:
                        entertainment_types.append("tarian")
                    elif "music" in label_lower:
                        entertainment_types.append("muzik")
                    elif "performance" in label_lower:
                        entertainment_types.append("persembahan")
                        
                if entertainment_types:
                    parts.append(f"berkaitan dengan {' dan '.join(entertainment_types)}")
                    
        return ". ".join(parts) + "."
    
    def _extract_visual_details(self, caption: str) -> dict:
        """Extract visual details from caption text"""
        details = {
            "clothing": "",
            "colors": [],
            "background": "",
            "location": ""
        }
        
        if not caption:
            return details
            
        caption_lower = caption.lower()
        
        # Extract clothing details
        clothing_items = []
        if "suit" in caption_lower:
            # Look for color before suit
            words = caption_lower.split()
            for i, word in enumerate(words):
                if "suit" in word and i > 0:
                    prev_word = words[i-1]
                    if prev_word in ["yellow", "kuning", "red", "merah", "blue", "biru", "black", "hitam", "white", "putih", "green", "hijau"]:
                        clothing_items.append(f"sut {self._translate_color(prev_word)}")
                    else:
                        clothing_items.append("sut")
                    break
            if not clothing_items:
                clothing_items.append("sut")
                
        if "dress" in caption_lower:
            words = caption_lower.split()
            for i, word in enumerate(words):
                if "dress" in word and i > 0:
                    prev_word = words[i-1]
                    if prev_word in ["yellow", "kuning", "red", "merah", "blue", "biru", "black", "hitam", "white", "putih", "green", "hijau"]:
                        clothing_items.append(f"gaun {self._translate_color(prev_word)}")
                    else:
                        clothing_items.append("gaun")
                    break
            if not clothing_items and "dress" in caption_lower:
                clothing_items.append("gaun")
                
        if "shirt" in caption_lower:
            words = caption_lower.split()
            for i, word in enumerate(words):
                if "shirt" in word and i > 0:
                    prev_word = words[i-1]
                    if prev_word in ["yellow", "kuning", "red", "merah", "blue", "biru", "black", "hitam", "white", "putih", "green", "hijau"]:
                        clothing_items.append(f"baju {self._translate_color(prev_word)}")
                    else:
                        clothing_items.append("baju")
                    break
            if not clothing_items and "shirt" in caption_lower:
                clothing_items.append("baju")
        
        details["clothing"] = ", ".join(clothing_items)
        
        # Extract background details
        if "background" in caption_lower:
            # Look for color/type before background
            words = caption_lower.split()
            for i, word in enumerate(words):
                if "background" in word and i > 0:
                    prev_word = words[i-1]
                    if prev_word in ["purple", "ungu", "blue", "biru", "red", "merah", "green", "hijau", "yellow", "kuning", "white", "putih", "black", "hitam"]:
                        details["background"] = f"belakang berwarna {self._translate_color(prev_word)}"
                    elif prev_word in ["stage", "panggung", "studio"]:
                        details["background"] = f"latar {prev_word}"
                    break
                    
        # Extract location details
        if "stage" in caption_lower:
            details["location"] = "atas panggung"
        elif "studio" in caption_lower:
            details["location"] = "dalam studio"
        elif "outdoor" in caption_lower:
            details["location"] = "di luar"
        elif "indoor" in caption_lower:
            details["location"] = "di dalam"
            
        return details
    
    def _translate_color(self, color: str) -> str:
        """Translate color names to Malay"""
        color_map = {
            "yellow": "kuning",
            "red": "merah", 
            "blue": "biru",
            "green": "hijau",
            "purple": "ungu",
            "black": "hitam",
            "white": "putih",
            "orange": "oren",
            "pink": "merah jambu",
            "brown": "coklat",
            "gray": "kelabu",
            "grey": "kelabu"
        }
        return color_map.get(color.lower(), color)
    
    def _generate_animal_summary(self, labels: dict, caption: str, main_subject: dict, extracted_text: str = None) -> str:
        """Generate summary for animal category"""
        parts = []
        
        # Check if we have specific animal detection
        specific_animals = []
        for label, confidence in labels.items():
            if any(animal in label.lower() for animal in ["cat", "dog", "bird", "horse", "tiger", "lion"]):
                if confidence > 0.3:
                    specific_animals.append((label, confidence))
        
        if specific_animals:
            # Sort by confidence
            specific_animals.sort(key=lambda x: x[1], reverse=True)
            best_animal = specific_animals[0][0]
            confidence = specific_animals[0][1]
            
            translated_animal = self._translate_animal(best_animal)
            
            if confidence > 0.6:
                parts.append(f"Dalam gambar ini terdapat seekor {translated_animal}")
            else:
                parts.append(f"Gambar ini menunjukkan seekor {translated_animal}")
        else:
            parts.append("Gambar ini menunjukkan haiwan")
        
        # Add action and location from caption
        if main_subject["action"]:
            parts.append(f"yang sedang {main_subject['action']}")
        if main_subject["location"]:
            parts.append(f"di {main_subject['location']}")
            
        return ". ".join(parts) + "."
    
    def _generate_people_summary(self, labels: dict, caption: str, main_subject: dict, extracted_text: str = None) -> str:
        """Generate summary for people category"""
        parts = []
        
        if main_subject["subject"]:
            parts.append(f"Dalam gambar ini terdapat seorang {main_subject['subject']}")
        else:
            parts.append("Gambar ini menunjukkan manusia")
        
        # Add action
        if main_subject["action"]:
            parts.append(f"yang sedang {main_subject['action']}")
        
        # Add object being held or interacted with
        if caption:
            if "book" in caption.lower():
                parts.append("buku")
            elif "phone" in caption.lower():
                parts.append("telefon")
            elif "cup" in caption.lower():
                parts.append("cawan")
        
        # Add location
        if main_subject["location"]:
            parts.append(f"di hadapan {main_subject['location']}")
            
        return ". ".join(parts) + "."
    
    def _generate_education_summary(self, labels: dict, caption: str, main_subject: dict, extracted_text: str = None) -> str:
        """Generate summary for education category"""
        parts = []
        
        if main_subject["type"] == "human":
            if main_subject["subject"]:
                parts.append(f"Gambar ini menunjukkan seorang {main_subject['subject']}")
            else:
                parts.append("Gambar ini menunjukkan seseorang")
                
            # Add action if detected
            if main_subject["action"]:
                if "microphone" in caption.lower():
                    parts.append(f"yang sedang {main_subject['action']} menggunakan mikrofon")
                else:
                    parts.append(f"yang sedang {main_subject['action']}")
                    
            # Educational context
            if caption:
                if "book" in caption.lower():
                    parts.append("dengan buku")
                elif "reading" in caption.lower():
                    parts.append("yang sedang membaca")
                elif "studying" in caption.lower():
                    parts.append("yang sedang belajar")
                elif "microphone" in caption.lower():
                    if not main_subject["action"]:  # Only add if action not already mentioned
                        parts.append("menggunakan mikrofon")
            
            parts.append("dalam konteks pembelajaran atau pendidikan")
            
            # Add extracted text information if available
            if extracted_text and extracted_text.strip():
                # Extract key information from text
                text_lower = extracted_text.lower()
                
                # Look for speaker name
                if "fuziah salleh" in text_lower:
                    parts.append("Pembentang dikenali sebagai Fuziah Salleh")
                
                # Look for key topics
                if "rm100" in text_lower or "warga emas" in text_lower:
                    parts.append("berkenaan topik 'RM100 untuk Warga Emas'")
                elif "cukup" in text_lower:
                    parts.append("berkaitan topik kewangan dan keperluan hidup")
                    
        else:
            parts.append("Gambar ini berkaitan dengan aktiviti pendidikan dan pembelajaran")
            
            # Add text content even if no human detected
            if extracted_text and extracted_text.strip():
                text_lower = extracted_text.lower()
                if "rm100" in text_lower or "warga emas" in text_lower:
                    parts.append("berkenaan 'RM100 untuk Warga Emas'")
            
        return ". ".join(parts) + "."
    
    def _generate_food_summary(self, labels: dict, caption: str, main_subject: dict, extracted_text: str = None) -> str:
        """Generate summary for food category"""
        parts = ["Gambar ini menunjukkan makanan"]
        
        if caption:
            if "pizza" in caption.lower():
                parts[0] = "Gambar ini menunjukkan pizza"
            elif "burger" in caption.lower():
                parts[0] = "Gambar ini menunjukkan burger"
            elif "cake" in caption.lower():
                parts[0] = "Gambar ini menunjukkan kek"
        
        return ". ".join(parts) + "."
    
    def _generate_nature_summary(self, labels: dict, caption: str, main_subject: dict, extracted_text: str = None) -> str:
        """Generate summary for nature category"""
        parts = ["Gambar ini menunjukkan pemandangan alam"]
        
        if caption:
            if "mountain" in caption.lower():
                parts[0] = "Gambar ini menunjukkan gunung"
            elif "beach" in caption.lower():
                parts[0] = "Gambar ini menunjukkan pantai"
            elif "forest" in caption.lower():
                parts[0] = "Gambar ini menunjukkan hutan"
            elif "lake" in caption.lower():
                parts[0] = "Gambar ini menunjukkan tasik"
        
        return ". ".join(parts) + "."
    
    def _generate_technology_summary(self, labels: dict, caption: str, main_subject: dict, extracted_text: str = None) -> str:
        """Generate summary for technology category"""
        parts = ["Gambar ini menunjukkan teknologi atau gadget"]
        
        if caption:
            if "phone" in caption.lower():
                parts[0] = "Gambar ini menunjukkan telefon"
            elif "computer" in caption.lower():
                parts[0] = "Gambar ini menunjukkan komputer"
            elif "car" in caption.lower():
                parts[0] = "Gambar ini menunjukkan kereta"
        
        return ". ".join(parts) + "."
    
    def _generate_general_summary(self, labels: dict, caption: str, main_subject: dict, category: str, extracted_text: str = None) -> str:
        """Generate summary for other categories"""
        if main_subject["type"] == "human":
            if main_subject["subject"]:
                summary = f"Gambar ini menunjukkan seorang {main_subject['subject']}"
            else:
                summary = "Gambar ini menunjukkan seseorang"
                
            if main_subject["action"]:
                summary += f" yang sedang {main_subject['action']}"
                
        elif main_subject["type"] == "animal":
            if main_subject["subject"]:
                summary = f"Gambar ini menunjukkan seekor {main_subject['subject']}"
            else:
                summary = "Gambar ini menunjukkan haiwan"
        else:
            # Generic based on caption
            if caption and len(caption) > 5:
                summary = f"Gambar ini menunjukkan {self._simple_caption_translate(caption)}"
            else:
                summary = "Gambar ini menunjukkan pelbagai objek dan elemen visual"
        
        return summary + "."
    
    def _simple_caption_translate(self, caption: str) -> str:
        """Simple translation of key caption elements"""
        if not caption:
            return "kandungan visual"
            
        # Key translations
        caption_lower = caption.lower()
        if "man" in caption_lower and "book" in caption_lower:
            return "seorang lelaki dengan buku"
        elif "woman" in caption_lower:
            return "seorang perempuan"
        elif "child" in caption_lower:
            return "seorang kanak-kanak"
        elif "dog" in caption_lower:
            return "seekor anjing"
        elif "cat" in caption_lower:
            return "seekor kucing"
        else:
            return "kandungan yang menarik"
    
    def _generate_dynamic_summary(self, labels: dict, caption: str, main_subject: dict, category: str, extracted_text: str = None) -> str:
        """Generate AI-powered summary for any category using Ollama"""
        # Try Ollama first for intelligent summary
        if OLLAMA_AVAILABLE:
            try:
                ai_summary = self._generate_ollama_summary(labels, caption, main_subject, category, extracted_text)
                if ai_summary:
                    return ai_summary
            except Exception as e:
                logger.warning(f"Ollama summary generation failed: {e}")
        
        # Fallback to general summary if Ollama fails
        return self._generate_general_summary(labels, caption, main_subject, category, extracted_text)
    
    def _generate_ollama_summary(self, labels: dict, caption: str, main_subject: dict, category: str, extracted_text: str = None) -> Optional[str]:
        """Generate AI-powered summary using Ollama"""
        try:
            # Prepare context for Ollama
            context_parts = []
            
            # Add caption if available
            if caption:
                context_parts.append(f"Caption: {caption}")
            
            # Add top labels
            if labels:
                top_labels = sorted(labels.items(), key=lambda x: x[1], reverse=True)[:5]
                labels_text = ", ".join([label for label, _ in top_labels])
                context_parts.append(f"Detected objects/concepts: {labels_text}")
            
            # Add category
            context_parts.append(f"Category: {category}")
            
            # Add extracted text if available
            if extracted_text:
                context_parts.append(f"Text in image: {extracted_text[:200]}")
            
            # Build prompt
            context = "\n".join(context_parts)
            # Check if analysis mode is enabled
            ollama_config = self.config.get('ollama', {})
            if ollama_config.get('detailed_analysis_mode', False):
                prompt = f"""ANALISIS KOMPREHENSIF GAMBAR UNTUK PENYELIDIKAN AKADEMIK:

Sila berikan analisis mendalam terhadap gambar ini untuk tujuan akademik dan penelitian kandungan media.

{context}

TUGASAN ANALISIS:
Berikan analisis berstruktur dalam Bahasa Melayu yang merangkumi:

1. DESKRIPSI VISUAL UTAMA
Huraikan elemen visual utama, objek, atau subjek yang dominan dalam gambar dengan terperinci

2. KOMPOSISI DAN ELEMEN  
Analisis komposisi gambar, warna, pencahayaan, dan elemen artistik atau teknikal yang ketara

3. KANDUNGAN TEKS DAN MAKLUMAT
WAJIB sertakan sebarang teks, nombor, logo, atau maklumat bertulis yang kelihatan dalam gambar

4. KONTEKS DAN INTERPRETASI
Berikan interpretasi konteks gambar, situasi, lokasi, atau mesej yang cuba disampaikan

5. NILAI INFORMATIF DAN KESIMPULAN
Rumuskan nilai informatif, pendidikan, atau komunikatif serta kesimpulan berdasarkan analisis visual

PANDUAN PENTING:
- MESTI gunakan maklumat spesifik dari elemen visual yang dikesan
- Sebut warna, objek, kedudukan, dan ciri-ciri visual yang jelas
- Jika ada teks, WAJIB transkripsi dan analisis maknanya
- Setiap seksyen 2-3 ayat dan berdasarkan fakta visual sebenar
- Analisis mestilah objektif dan menyeluruh
- JANGAN guna tanda ### atau markdown formatting
- Guna format nombor biasa seperti "1. TAJUK" bukan "### 1. TAJUK"

ANALISIS BERSTRUKTUR:
"""
            elif ollama_config.get('analysis_mode', False):
                prompt = f"""ANALISIS KANDUNGAN GAMBAR UNTUK TUJUAN AKADEMIK/PENYELIDIKAN:

Sila analisis kandungan gambar ini secara objektif untuk tujuan penelitian dan analisis kandungan media.
Ini adalah untuk analisis kandungan visual, bukan untuk menghasilkan konten baru.
Jika gambar mengandungi elemen atau teks yang sensitif, analisis secara neutral dan objektif.

{context}

Berikan ringkasan descriptif dan neutral dalam Bahasa Melayu (2-3 perenggan) yang menerangkan:
1. Kandungan visual utama dan objek yang dikesan
2. Elemen teks atau maklumat bertulis (jika ada)
3. Konteks dan interpretasi keseluruhan gambar

RINGKASAN KOMPREHENSIF:
"""
            else:
                prompt = f"""Analyze this image and provide a natural summary in Bahasa Melayu (Malay).

{context}

Generate a descriptive and natural summary in Bahasa Melayu that describes what is shown in the image. 
The summary should be 2-3 paragraphs and sound natural, not robotic.
Do not use phrases like 'Gambar ini menunjukkan' repeatedly.
Be creative and descriptive.

Detailed Summary in Bahasa Melayu:"""
            
            # Get Ollama response
            response = ollama.generate(
                model=self.config.get('ollama', {}).get('model', 'llama3.1:8b'),
                prompt=prompt,
                options={
                    "temperature": 0.7,
                    "top_p": 0.9,
                    "num_predict": ollama_config.get('performance', {}).get('num_predict', 2000),
                    "stop": ["END_ANALYSIS", "###", "**"],
                }
            )
            
            if response and 'response' in response:
                summary = response['response'].strip()
                
                # Clean up the summary - preserve line breaks for structured format
                # Remove excessive newlines but keep structure
                import re
                summary = re.sub(r'\n{3,}', '\n\n', summary)
                
                # Remove ### markdown headers (primary fix)
                summary = re.sub(r'#+\s*', '', summary)
                
                # Remove markdown bold formatting for cleaner output
                summary = summary.replace('**', '')
                
                # Remove any remaining markdown formatting
                summary = summary.replace('*', '')
                summary = summary.replace('_', '')
                
                # Ensure proper formatting for numbered points
                pattern = r'(\d+\.\s*[A-Z][A-Z\s]+?)([A-Z][a-z])'
                summary = re.sub(pattern, r'\1\n\2', summary)
                
                # Clean up and strip
                summary = summary.strip()
                
                # Ensure it ends with a period
                if summary and not summary.endswith('.'):
                    summary += '.'
                
                logger.info(f"✓ Ollama generated structured summary: {summary[:100]}...")
                return summary
            
        except Exception as e:
            logger.error(f"Ollama summary generation error: {e}")
        
        return None
    
    def _generate_vehicles_summary(self, labels: dict, caption: str, main_subject: dict, extracted_text: str, category: str) -> str:
        """Generate summary for vehicle/automotive categories"""
        if OLLAMA_AVAILABLE:
            # Build specific context for vehicles
            vehicle_prompt = f"""ANALISIS GAMBAR KENDERAAN UNTUK TUJUAN PENELITIAN:

Sila analisis gambar kenderaan ini secara objektif untuk tujuan analisis kandungan.
Caption: {caption}
Category: {category}

Berikan deskripsi neutral tentang kenderaan, jenis, dan ciri-ciri penting dalam Bahasa Melayu:
"""
            
            try:
                response = ollama.generate(
                    model=self.config.get('ollama', {}).get('model', 'llama3.1:8b'),
                    prompt=vehicle_prompt,
                    options={"temperature": 0.7, "num_predict": 100}
                )
                if response and 'response' in response:
                    return response['response'].strip()
            except:
                pass
        
        # Fallback
        if "formula" in category.lower() or "f1" in str(labels).lower():
            return "Gambar menunjukkan kereta lumba Formula 1 atau kenderaan perlumbaan berkelajuan tinggi."
        elif "car" in caption.lower():
            return "Gambar menunjukkan sebuah kereta atau kenderaan bermotor."
        else:
            return "Gambar menunjukkan kenderaan atau elemen automotif."
    
    def _generate_scifi_summary(self, labels: dict, caption: str, main_subject: dict, extracted_text: str, category: str) -> str:
        """Generate summary for science fiction/alien categories"""
        if OLLAMA_AVAILABLE:
            try:
                ai_summary = self._generate_ollama_summary(labels, caption, main_subject, category, extracted_text)
                if ai_summary:
                    return ai_summary
            except:
                pass
        
        # Fallback
        return "Gambar menunjukkan elemen sains fiksyen, makhluk asing atau konsep futuristik."
    
    def _generate_prehistoric_summary(self, labels: dict, caption: str, main_subject: dict, extracted_text: str, category: str) -> str:
        """Generate summary for prehistoric/dinosaur categories"""
        if OLLAMA_AVAILABLE:
            try:
                ai_summary = self._generate_ollama_summary(labels, caption, main_subject, category, extracted_text)
                if ai_summary:
                    return ai_summary
            except:
                pass
        
        # Fallback
        return "Gambar menunjukkan dinosaur, makhluk prasejarah atau elemen zaman purba."


if __name__ == "__main__":
    # Test the image analyzer
    analyzer = ImageAnalyzer()
    
    # Create a test image if needed
    test_image = "tests/samples/images/test.jpg"
    if not os.path.exists(test_image):
        os.makedirs("tests/samples/images", exist_ok=True)
        # Create a simple test image
        img = Image.new('RGB', (224, 224), color='red')
        img.save(test_image)
        
    # Analyze the test image
    results = analyzer.analyze_image(test_image)
    logger.info(f"Analysis results: {json.dumps(results, indent=2)}")