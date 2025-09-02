#!/usr/bin/env python3
"""
Debug script to check what models are actually returned by Ollama
"""

import ollama
import json

try:
    print("🔍 Checking Ollama models...")
    models = ollama.list()
    
    print("📋 Raw response type:", type(models))
    print("📋 Raw response content:")
    
    # Handle ListResponse object
    if hasattr(models, 'models'):
        model_list = models.models
        print(f"Found {len(model_list)} models")
    elif hasattr(models, 'get'):
        model_list = models.get('models', [])
        print(f"Found {len(model_list)} models (dict format)")
    else:
        print("Unexpected response format:", models)
        model_list = []
    
    print("\n📝 Model names found:")
    for model in model_list:
        if hasattr(model, 'name'):
            model_name = model.name
        elif isinstance(model, dict):
            model_name = model.get('name', '')
        else:
            model_name = str(model)
            
        print(f"  - {model_name}")
        
        # Test our detection logic
        if any(model_name.lower().startswith(vm.lower()) for vm in ['llava', 'qwen2.5vl', 'minicpm-v']):
            print(f"    ✅ Would be detected as vision model")
        else:
            print(f"    ❌ Would NOT be detected")
    
    print(f"\n🧪 Testing detection patterns:")
    vision_prefixes = ['llava', 'qwen2.5vl', 'minicpm-v']
    for model in model_list:
        if hasattr(model, 'name'):
            model_name = model.name
        elif isinstance(model, dict):
            model_name = model.get('name', '')
        else:
            model_name = str(model)
            
        for prefix in vision_prefixes:
            if model_name.lower().startswith(prefix.lower()):
                print(f"  ✅ {model_name} matches prefix '{prefix}'")
                break
    
except Exception as e:
    print(f"❌ Error: {e}")
    import traceback
    print("Full traceback:")
    traceback.print_exc()