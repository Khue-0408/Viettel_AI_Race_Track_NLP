"""PDF extraction using Marker"""
import os
from pathlib import Path
from typing import Dict, Optional
from marker.convert import convert_single_pdf
from marker.models import load_all_models
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class MarkerExtractor:
    def __init__(self, config: Dict):
        self.config = config
        self.models = None
        
    def load_models(self):
        """Load Marker models (lazy loading)"""
        if self.models is None:
            logger.info("Loading Marker models...")
            self.models = load_all_models()
            logger.info("Marker models loaded successfully")
        return self.models
    
    def extract_pdf(
        self, 
        pdf_path: Path, 
        output_dir: Path,
        pdf_name: Optional[str] = None
    ) -> Dict:
        """
        Extract a single PDF to Markdown format
        
        Returns:
            Dict with 'main_md', 'images_dir', 'metadata'
        """
        if pdf_name is None:
            pdf_name = pdf_path.stem
            
        # Create output structure: output_dir/pdf_name/
        doc_output_dir = output_dir / pdf_name
        doc_output_dir.mkdir(parents=True, exist_ok=True)
        
        images_dir = doc_output_dir / "images"
        images_dir.mkdir(exist_ok=True)
        
        logger.info(f"Extracting {pdf_path.name}...")
        
        try:
            # Load models
            models = self.load_models()
            
            # Convert PDF
            full_text, images, metadata = convert_single_pdf(
                str(pdf_path),
                models,
                max_pages=self.config.get('max_pages'),
                languages=self.config.get('languages', ['en']),
                batch_multiplier=self.config.get('batch_multiplier', 2),
            )
            
            # Save main markdown
            main_md_path = doc_output_dir / "main.md"
            with open(main_md_path, 'w', encoding='utf-8') as f:
                f.write(full_text)
            
            # Save images
            image_count = 0
            for img_name, img_data in images.items():
                img_path = images_dir / f"image_{image_count}.png"
                img_data.save(img_path)
                image_count += 1
            
            logger.info(f"✓ Extracted {pdf_name}: {len(full_text)} chars, {image_count} images")
            
            return {
                'main_md': str(main_md_path),
                'images_dir': str(images_dir),
                'image_count': image_count,
                'metadata': metadata,
                'success': True
            }
            
        except Exception as e:
            logger.error(f"✗ Failed to extract {pdf_name}: {str(e)}")
            return {
                'success': False,
                'error': str(e),
                'pdf_path': str(pdf_path)
            }
    
    def batch_extract(self, pdf_dir: Path, output_dir: Path):
        """Extract all PDFs in a directory"""
        pdf_files = list(pdf_dir.glob("*.pdf"))
        logger.info(f"Found {len(pdf_files)} PDFs to process")
        
        results = []
        for pdf_path in pdf_files:
            result = self.extract_pdf(pdf_path, output_dir)
            results.append(result)
        
        # Summary
        successful = sum(1 for r in results if r.get('success'))
        logger.info(f"\n=== Extraction Summary ===")
        logger.info(f"Total: {len(results)}")
        logger.info(f"Successful: {successful}")
        logger.info(f"Failed: {len(results) - successful}")
        
        return results

if __name__ == "__main__":
    from src.utils.config import MARKER_CONFIG, TRAINING_PDF_DIR, EXTRACTED_DIR
    
    extractor = MarkerExtractor(MARKER_CONFIG)
    extractor.batch_extract(TRAINING_PDF_DIR, EXTRACTED_DIR)
