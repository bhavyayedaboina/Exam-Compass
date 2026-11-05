# Global extensions and helpers
import re

def validate_email(email):
    """Simple robust regex check for email format."""
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return bool(re.match(pattern, email))

def sanitize_filename_str(filename):
    """Sanitize filename to prevent directory traversal."""
    import os
    clean = os.path.basename(filename)
    clean = re.sub(r'[^a-zA-Z0-9._-]', '_', clean)
    return clean
