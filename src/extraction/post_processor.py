"""Post-processing for Marker output to improve quality"""
import re
from pathlib import Path
from typing import Dict, List
import logging

logger = logging.getLogger(__name__)

class MarkdownPostProcessor:
    """Post-process Marker output to fix common issues"""
    
    def __init__(self):
        self.table_fixes = 0
        self.latex_fixes = 0
        self.image_fixes = 0
    
    def process(self, markdown_text: str, doc_name: str) -> str:
        """Apply all post-processing steps"""
        logger.info(f"Post-processing {doc_name}...")
        
        text = markdown_text
        text = self.clean_watermarks(text)
        text = self.normalize_tables(text)
        text = self.validate_latex(text)
        text = self.fix_image_placeholders(text)
        text = self.normalize_headings(text)
        text = self.clean_extra_whitespace(text)
        
        logger.info(f"✓ Post-processing complete: {self.table_fixes} tables, "
                   f"{self.latex_fixes} LaTeX, {self.image_fixes} images fixed")
        
        return text
    
    def clean_watermarks(self, text: str) -> str:
        """Remove common watermark patterns"""
        # Common Vietnamese watermarks
        watermark_patterns = [
            r'(?i)bản quyền.*?\n',
            r'(?i)confidential.*?\n',
            r'(?i)draft.*?\n',
            r'(?i)internal use.*?\n',
            r'Page \d+ of \d+\n',
            r'\d+/\d+/\d+\s+\d+:\d+\n',  # Timestamps
        ]
        
        for pattern in watermark_patterns:
            text = re.sub(pattern, '', text)
        
        return text
    
    def normalize_tables(self, text: str) -> str:
        """Normalize HTML table formatting"""
        # Find all HTML tables
        table_pattern = r'<table[^>]*>.*?</table>'
        tables = re.findall(table_pattern, text, re.DOTALL)
        
        for table in tables:
            # Fix common table issues
            fixed_table = table
            
            # Ensure proper rowspan/colspan format
            fixed_table = re.sub(r'rowspan\s*=\s*["\'](\d+)["\']', 
                                r'rowspan="\1"', fixed_table)
            fixed_table = re.sub(r'colspan\s*=\s*["\'](\d+)["\']', 
                                r'colspan="\1"', fixed_table)
            
            # Remove empty rows
            fixed_table = re.sub(r'<tr>\s*</tr>', '', fixed_table)
            
            # Ensure table has proper structure
            if '<thead>' not in fixed_table and '<tbody>' not in fixed_table:
                # Try to add thead/tbody
                rows = re.findall(r'<tr>.*?</tr>', fixed_table, re.DOTALL)
                if len(rows) > 1:
                    thead = f'<thead>\n{rows[0]}\n</thead>'
                    tbody = f'<tbody>\n{"".join(rows[1:])}\n</tbody>'
                    fixed_table = re.sub(r'<table([^>]*)>.*?</table>',
                                        f'<table\\1>\n{thead}\n{tbody}\n</table>',
                                        table, flags=re.DOTALL)
            
            if fixed_table != table:
                text = text.replace(table, fixed_table)
                self.table_fixes += 1
        
        return text
    
    def validate_latex(self, text: str) -> str:
        """Validate and fix LaTeX formulas"""
        # Find inline math: $...$
        inline_pattern = r'\$([^\$]+)\$'
        
        for match in re.finditer(inline_pattern, text):
            formula = match.group(1)
            
            # Check for common issues
            fixed_formula = formula
            
            # Fix unescaped underscores outside of subscripts
            # (Simple heuristic - can be improved)
            if '\\' not in fixed_formula:
                fixed_formula = fixed_formula.replace('_', '\\_')
            
            # Fix missing braces
            fixed_formula = re.sub(r'\\frac([^\{])', r'\\frac{\1}', fixed_formula)
            
            if fixed_formula != formula:
                text = text.replace(f'${formula}$', f'${fixed_formula}$')
                self.latex_fixes += 1
        
        # Find display math: $$...$$
        display_pattern = r'\$\$([^\$]+)\$\$'
        
        for match in re.finditer(display_pattern, text):
            formula = match.group(1)
            # Similar fixes as inline
            fixed_formula = formula.strip()
            
            if fixed_formula != formula:
                text = text.replace(f'$${formula}$$', f'$${fixed_formula}$$')
                self.latex_fixes += 1
        
        return text
    
    def fix_image_placeholders(self, text: str) -> str:
        """Ensure image placeholders are properly formatted"""
        # Expected format: |<image_n>|
        
        # Fix broken placeholders
        broken_patterns = [
            (r'\|\s*<\s*image_(\d+)\s*>\s*\|', r'|<image_\1>|'),
            (r'<\s*image_(\d+)\s*>', r'|<image_\1>|'),
            (r'\[image_(\d+)\]', r'|<image_\1>|'),
        ]
        
        for pattern, replacement in broken_patterns:
            if re.search(pattern, text):
                text = re.sub(pattern, replacement, text)
                self.image_fixes += 1
        
        return text
    
    def normalize_headings(self, text: str) -> str:
        """Ensure consistent heading format"""
        lines = text.split('\n')
        fixed_lines = []
        
        for line in lines:
            # Ensure space after # for headings
            if re.match(r'^#{1,6}[^#\s]', line):
                line = re.sub(r'^(#{1,6})([^#\s])', r'\1 \2', line)
            
            fixed_lines.append(line)
        
        return '\n'.join(fixed_lines)
    
    def clean_extra_whitespace(self, text: str) -> str:
        """Remove excessive whitespace while preserving structure"""
        # Remove trailing whitespace
        text = re.sub(r'[ \t]+$', '', text, flags=re.MULTILINE)
        
        # Normalize multiple blank lines to max 2
        text = re.sub(r'\n{4,}', '\n\n\n', text)
        
        # Remove spaces before punctuation
        text = re.sub(r'\s+([,.:;!?])', r'\1', text)
        
        return text.strip()
    
    def process_file(self, input_path: Path, output_path: Path = None):
        """Process a markdown file"""
        if output_path is None:
            output_path = input_path
        
        with open(input_path, 'r', encoding='utf-8') as f:
            text = f.read()
        
        processed_text = self.process(text, input_path.stem)
        
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(processed_text)
        
        logger.info(f"✓ Saved processed file to {output_path}")


if __name__ == "__main__":
    import sys
    logging.basicConfig(level=logging.INFO)
    
    # Test post-processor
    if len(sys.argv) > 1:
        input_file = Path(sys.argv[1])
        processor = MarkdownPostProcessor()
        processor.process_file(input_file)
    else:
        print("Usage: python post_processor.py <markdown_file>")
