import os
import uuid
from werkzeug.utils import secure_filename
from flask import current_app

ALLOWED_EXTENSIONS = {'pdf'}

def allowed_file(filename: str) -> bool:
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def save_uploaded_pdf(file_storage) -> str:
    """
    Validates and securely saves an uploaded PDF file into the uploads folder.
    Returns the relative path under static/uploads/filename.pdf
    Raises ValueError on invalid files.
    """
    if not file_storage or file_storage.filename == '':
        raise ValueError("No file selected.")

    if not allowed_file(file_storage.filename):
        raise ValueError("Only PDF documents (.pdf) are permitted.")

    # Secure base name
    orig_name = secure_filename(file_storage.filename)
    if not orig_name.lower().endswith('.pdf'):
        raise ValueError("Invalid file extension.")

    unique_prefix = uuid.uuid4().hex[:10]
    safe_filename = f"{unique_prefix}_{orig_name}"

    upload_dir = current_app.config['UPLOAD_FOLDER']
    os.makedirs(upload_dir, exist_ok=True)

    dest_path = os.path.join(upload_dir, safe_filename)

    # Save file
    file_storage.save(dest_path)

    # Verify file actually exists and size is reasonable
    if os.path.getsize(dest_path) > current_app.config.get('MAX_CONTENT_LENGTH', 10 * 1024 * 1024):
        os.remove(dest_path)
        raise ValueError("File exceeds maximum allowed size (10 MB).")

    return f"uploads/{safe_filename}"
