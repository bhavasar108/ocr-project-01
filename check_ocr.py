import json
import os
import requests
import base64
import re

import cv2
import numpy as np

def enhance_image_for_vision(image_path):
    """Slightly enhance image contrast/brightness to help vision models."""
    img = cv2.imread(image_path)
    if img is None:
        return None
    
    # Scale up more significantly
    h, w = img.shape[:2]
    scale = 2.0
    enhanced = cv2.resize(img, (None, None), fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
    
    # Boost contrast
    enhanced = cv2.convertScaleAbs(enhanced, alpha=1.3, beta=5)
    
    _, buffer = cv2.imencode('.jpg', enhanced)
    return base64.b64encode(buffer).decode('utf-8')

def sanitize_response(text):
    """Clean up common model hallucinations or infinite loops (like repeated &amp;)."""
    if not text:
        return ""
    
    # Remove repeated HTML entity loops which break JSON
    text = re.sub(r'(&amp;){3,}', '&', text)
    text = re.sub(r'(&){3,}', '&', text)
    
    return text

def extract_with_vision(image_path, model="llama3.2-vision:11b"):
    """Send image directly to a vision LLM with cross-verification intent."""
    img_b64 = enhance_image_for_vision(image_path)
    
    # Prompt emphasizing the match between written and numeric amount, plus payer info
    prompt = """
    Analyze this bank check image. Follow these location rules strictly:
    1. PAYER: Look at the name at the very top (usually top-left or top-middle). This is the account holder/payer.
    2. PAYEE: Look ONLY at the name after the words 'Pay to the order of'. This is the recipient/payee.
    3. DATE: Top right.
    4. AMOUNT NUMERIC: In the box on the right with a $.
    5. AMOUNT WRITTEN: On the long line across the middle.
    6. MEMO: Bottom left.

    CRITICAL INSTRUCTIONS:
    - Comparison: The 'amount_numeric' and 'amount_written' represent the same value. If they differ, check the written amount again.
    - Payer vs Payee: Do NOT confuse these. Payer is at the top; Payee is on the 'Order of' line.
    
    Return ONLY valid JSON in this format:
    {
      "payer": "...",
      "date": "...",
      "amount": "...",
      "written_amount": "...",
      "payee": "...",
      "memo": "...",
      "verification": "match/mismatch"
    }
    """

    url = "http://localhost:11434/api/generate"
    data = {
        "model": model,
        "prompt": prompt,
        "images": [img_b64],
        "stream": False,
        "options": {
            "num_predict": 768, # Increased to handle descriptive responses
            "temperature": 0
        }
    }

    try:
        response = requests.post(url, json=data, timeout=900)
        response.raise_for_status()
        result = response.json()
        response_text = result.get("response", "").strip()
        
        # Sanitize before parsing
        response_text = sanitize_response(response_text)
        extracted = {"raw_response": response_text}
        
        # 1. Clean response
        clean = response_text.replace("```json", "").replace("```", "").strip()
        
        # 2. JSON mapping and repair
        if "{" in clean:
            try:
                start = clean.find("{")
                # Find the LAST closing brace to handle malformed trailing content
                end = clean.rfind("}") + 1
                json_part = clean[start:end]
                
                # Basic repair for cutoffs
                if json_part.count("{") > json_part.count("}"):
                    json_part += "}" * (json_part.count("{") - json_part.count("}"))

                data = json.loads(json_part)
                if isinstance(data, list) and len(data) > 0:
                    data = data[0]
                
                if isinstance(data, dict):
                    # Standardize keys
                    mapping = {
                        "payer": ["payer", "account_holder", "issuer"],
                        "date": ["date"],
                        "amount": ["amount", "amount_numeric", "numeric_amount", "amt"],
                        "written_amount": ["written_amount", "amount_written", "words_amount"],
                        "payee": ["payee"],
                        "memo": ["memo"]
                    }
                    for target, sources in mapping.items():
                        for src in sources:
                            if src in data and data[src] and data[src] != "...":
                                val = data[src]
                                # Map 'Not provided' or similar to null/empty if needed, but keeping for now
                                extracted[target] = val
                                break
                    
                    return extracted
            except: pass

        # 3. Regex Fallback (Improved)
        for field in ["payer", "date", "amount", "payee", "memo", "written_amount"]:
            # Pattern 1: JSON-like "field": "value"
            p1 = rf'"{field}"\s*:\s*"([^"]+)"'
            # Pattern 2: Bullet points **Field:** Value or * Field: Value
            p2 = rf'(?:\*|\d+\.|\-)?\s*(?:\*\*)?{field}(?:\*\*)?[:\s-]+([^.\n\(\[}}]+)'
            
            for p in [p1, p2]:
                match = re.search(p, clean, re.IGNORECASE)
                if match:
                    val = match.group(1).strip().strip('"').strip("'").strip(':').strip()
                    if val and val.lower() not in ["not specified", "none provided", "none"]:
                        extracted[field] = val
                        break
        
        return extracted
    except Exception as e:
        print(f"    Error in vision extraction: {e}")
        return {"error": str(e)}

def process_checks_vision(directory_path="checks", output_json="all_ocr_results.json", model="llama3.2-vision:11b"):
    """Modern vision-based check processing."""
    if not os.path.exists(directory_path):
        print(f"Directory '{directory_path}' not found.")
        return

    image_extensions = {".jpg", ".jpeg", ".png", ".bmp", ".tiff", ".jfif"}
    files = [f for f in os.listdir(directory_path) if os.path.splitext(f)[1].lower() in image_extensions and not f.startswith("result_")]
    
    if not files:
        print(f"No image files found in {directory_path}.")
        return

    all_results = {}
    print(f"Processing {len(files)} checks using Vision LLM ({model})...")

    for filename in files:
        image_path = os.path.join(directory_path, filename)
        print(f"  Analyzing {filename}...")
        
        extracted_data = extract_with_vision(image_path, model=model)
        all_results[filename] = extracted_data
        
        # Incremental save
        with open(output_json, 'w', encoding='utf-8') as f:
            json.dump(all_results, f, indent=4, ensure_ascii=False)

    print(f"\nProcessing complete. Results saved to {output_json}")

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Check Vision Parser (Moondream).")
    parser.add_argument("--dir", default="checks", help="Directory of check images.")
    parser.add_argument("--json", default="all_ocr_results.json", help="Output JSON file.")
    parser.add_argument("--model", default="moondream", help="Ollama vision model to use.")
    
    args = parser.parse_args()
    process_checks_vision(args.dir, args.json, args.model)
