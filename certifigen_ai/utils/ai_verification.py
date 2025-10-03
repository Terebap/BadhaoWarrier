import re
import logging
from typing import Dict, List
import pandas as pd

class AIVerification:
    """AI-powered name verification and validation"""
    
    # Common name patterns and validation rules
    SUSPICIOUS_PATTERNS = [
        r'.*\d+.*',  # Contains numbers
        r'^[a-z]{1,2}$',  # Too short (1-2 letters)
        r'^[a-z]{51,}$',  # Too long (50+ letters)
        r'.*test.*',  # Contains "test"
        r'.*xxx.*',  # Suspicious patterns
        r'.*admin.*',  # Admin related
        r'.*fake.*',  # Fake indicators
        r'^[aeiou]{5,}$',  # Only vowels (5+)
        r'^[bcdfghjklmnpqrstvwxyz]{5,}$',  # Only consonants (5+)
        r'.*@.*',  # Contains email characters
        r'.*http.*',  # Contains URL
    ]
    
    # Common name titles and suffixes
    TITLES = {'mr', 'mrs', 'ms', 'miss', 'dr', 'prof', 'rev', 'fr'}
    SUFFIXES = {'jr', 'sr', 'ii', 'iii', 'iv', 'v'}
    
    # Common invalid names
    INVALID_NAMES = {
        'test', 'admin', 'user', 'unknown', 'na', 'n/a', 'null', 'undefined',
        'example', 'sample', 'demo', 'temp', 'temporary'
    }
    
    @classmethod
    def verify_name(cls, raw_name: str) -> Dict:
        """
        Verify and format a participant name using AI-like validation
        
        Args:
            raw_name (str): The raw name input
            
        Returns:
            Dict: Verification results with suggested name and confidence
        """
        if not raw_name or not isinstance(raw_name, str):
            return cls._create_result(raw_name, "", False, ["Empty or invalid name"])
        
        original_name = raw_name.strip()
        cleaned_name = cls._clean_name(original_name)
        
        # Run validation checks
        issues = cls._validate_name(cleaned_name)
        is_valid = len(issues) == 0
        
        # Format the name properly
        suggested_name = cls._format_name(cleaned_name) if is_valid else cleaned_name
        
        # Calculate confidence score
        confidence = cls._calculate_confidence(cleaned_name, issues)
        
        return cls._create_result(original_name, suggested_name, is_valid, issues, confidence)
    
    @classmethod
    def verify_batch_names(cls, names: List[str]) -> List[Dict]:
        """
        Verify multiple names in batch
        
        Args:
            names (List[str]): List of names to verify
            
        Returns:
            List[Dict]: List of verification results
        """
        return [cls.verify_name(name) for name in names]
    
    @classmethod
    def verify_csv_file(cls, file_path: str) -> pd.DataFrame:
        """
        Verify names from a CSV file
        
        Args:
            file_path (str): Path to CSV file
            
        Returns:
            pd.DataFrame: DataFrame with verification results
        """
        try:
            df = pd.read_csv(file_path)
            
            if 'Name' not in df.columns:
                raise ValueError("CSV file must contain 'Name' column")
            
            # Verify all names
            verification_results = cls.verify_batch_names(df['Name'].tolist())
            
            # Add results to DataFrame
            result_df = df.copy()
            result_df['Verified_Name'] = [r['suggested_name'] for r in verification_results]
            result_df['Is_Valid'] = [r['is_valid'] for r in verification_results]
            result_df['Confidence'] = [r['confidence'] for r in verification_results]
            result_df['Issues'] = [', '.join(r['issues']) for r in verification_results]
            
            return result_df
            
        except Exception as e:
            logging.error(f"CSV verification error: {str(e)}")
            raise
    
    @classmethod
    def _clean_name(cls, name: str) -> str:
        """Clean and normalize the name"""
        # Remove extra whitespace
        cleaned = ' '.join(name.split())
        
        # Remove special characters (keep letters, spaces, hyphens, apostrophes)
        cleaned = re.sub(r'[^a-zA-Z\s\-\'\.]', '', cleaned)
        
        return cleaned.strip()
    
    @classmethod
    def _validate_name(cls, name: str) -> List[str]:
        """Validate name and return list of issues"""
        issues = []
        
        if not name:
            return ["Name is empty"]
        
        name_lower = name.lower()
        
        # Check for invalid names
        if name_lower in cls.INVALID_NAMES:
            issues.append("Name appears to be invalid or placeholder")
        
        # Check suspicious patterns
        for pattern in cls.SUSPICIOUS_PATTERNS:
            if re.match(pattern, name_lower):
                issues.append("Name contains suspicious patterns")
                break
        
        # Check length
        if len(name) < 2:
            issues.append("Name is too short (minimum 2 characters)")
        elif len(name) > 50:
            issues.append("Name is too long (maximum 50 characters)")
        
        # Check for reasonable structure
        parts = name.split()
        if len(parts) < 1:
            issues.append("Name must contain at least one part")
        elif len(parts) > 5:
            issues.append("Name has too many parts (maximum 5)")
        
        # Check individual part lengths
        for part in parts:
            if len(part) < 1:
                issues.append("Name contains empty parts")
            elif len(part) > 25:
                issues.append(f"Part '{part}' is too long")
        
        return issues
    
    @classmethod
    def _format_name(cls, name: str) -> str:
        """Format name with proper capitalization"""
        parts = name.split()
        formatted_parts = []
        
        for part in parts:
            # Handle special cases like McDonald, O'Neil, etc.
            if '-' in part:
                # Capitalize each part of hyphenated names
                hyphen_parts = [cls._capitalize_word(p) for p in part.split('-')]
                formatted_parts.append('-'.join(hyphen_parts))
            elif "'" in part:
                # Handle apostrophes in names
                apostrophe_parts = [cls._capitalize_word(p) for p in part.split("'")]
                formatted_parts.append("'".join(apostrophe_parts))
            else:
                formatted_parts.append(cls._capitalize_word(part))
        
        return ' '.join(formatted_parts)
    
    @classmethod
    def _capitalize_word(cls, word: str) -> str:
        """Capitalize a single word with special handling"""
        if not word:
            return word
        
        word_lower = word.lower()
        
        # Handle common prefixes and special cases
        if word_lower in cls.TITLES:
            return word_lower.capitalize()
        elif word_lower in cls.SUFFIXES:
            return word_lower.upper()
        elif len(word) == 1:
            return word.upper() + '.'  # Single letter like J. for John
        
        # Standard capitalization
        return word[0].upper() + word[1:].lower()
    
    @classmethod
    def _calculate_confidence(cls, name: str, issues: List[str]) -> str:
        """Calculate confidence level based on name quality"""
        if not issues:
            return "high"
        
        # Simple confidence calculation
        issue_count = len(issues)
        name_length = len(name)
        
        if issue_count == 0:
            return "high"
        elif issue_count == 1 and name_length > 3:
            return "medium"
        else:
            return "low"
    
    @classmethod
    def _create_result(cls, original: str, suggested: str, is_valid: bool, 
                      issues: List[str], confidence: str = "medium") -> Dict:
        """Create standardized result dictionary"""
        return {
            'original_name': original,
            'suggested_name': suggested,
            'is_valid': is_valid,
            'issues': issues,
            'confidence': confidence
        }
    
    # Advanced validation methods
    @classmethod
    def suggest_corrections(cls, name: str) -> List[str]:
        """Suggest possible corrections for invalid names"""
        suggestions = []
        cleaned = cls._clean_name(name)
        
        if not cleaned:
            return suggestions
        
        # Basic capitalization suggestion
        capitalized = cls._format_name(cleaned)
        if capitalized != name:
            suggestions.append(capitalized)
        
        # Remove extra spaces suggestion
        space_fixed = ' '.join(cleaned.split())
        if space_fixed != name:
            suggestions.append(space_fixed)
        
        return suggestions
    
    @classmethod
    def calculate_name_quality_score(cls, name: str) -> float:
        """
        Calculate a quality score for the name (0.0 to 1.0)
        
        Higher scores indicate better quality names
        """
        if not name:
            return 0.0
        
        score = 1.0
        issues = cls._validate_name(name)
        
        # Deduct points for each issue
        score -= len(issues) * 0.2
        
        # Bonus for reasonable length
        name_length = len(name)
        if 3 <= name_length <= 30:
            score += 0.1
        
        # Bonus for having 2-3 parts (first and last name)
        parts = name.split()
        if 2 <= len(parts) <= 3:
            score += 0.1
        
        return max(0.0, min(1.0, score))