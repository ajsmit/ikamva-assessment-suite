#!/usr/bin/env python3
"""
Create macOS icns file from the application icon.
"""
import os
import base64
from PIL import Image
from io import BytesIO

from app_icon import ICON_DATA

def create_icns():
    """Create icns file from the base64 encoded PNG data."""
    try:
        # Decode base64 icon data
        icon_data = base64.b64decode(ICON_DATA)
        
        # Create image from data
        img = Image.open(BytesIO(icon_data))
        
        # Create icons directory if it doesn't exist
        if not os.path.exists('icons'):
            os.makedirs('icons')
        
        # Save as PNG for icns conversion
        png_path = os.path.join('icons', 'AppIcon.png')
        img.save(png_path, 'PNG')
        
        # Create icns directory if needed
        icns_dir = os.path.join('icons', 'AppIcon.iconset')
        if not os.path.exists(icns_dir):
            os.makedirs(icns_dir)
        
        # Generate different sizes
        sizes = [16, 32, 64, 128, 256, 512]
        for size in sizes:
            # Normal resolution
            resized = img.resize((size, size), Image.Resampling.LANCZOS)
            resized.save(os.path.join(icns_dir, f'icon_{size}x{size}.png'))
            
            # High resolution (2x)
            if size * 2 <= 512:  # Don't exceed max size
                resized = img.resize((size * 2, size * 2), Image.Resampling.LANCZOS)
                resized.save(os.path.join(icns_dir, f'icon_{size}x{size}@2x.png'))
        
        # Convert to icns using iconutil (macOS only)
        os.system(f'iconutil -c icns {icns_dir} -o icons/AppIcon.icns')
        
        print('Successfully created AppIcon.icns')
        
    except Exception as e:
        print(f'Error creating icns file: {str(e)}')

if __name__ == '__main__':
    create_icns() 