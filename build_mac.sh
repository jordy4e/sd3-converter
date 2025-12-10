#!/bin/bash
# Build script for macOS
# Creates a standalone application bundle

echo "======================================"
echo "  SD3 Converter - macOS Build Script"
echo "======================================"
echo ""

# Check if pyinstaller is installed
if ! command -v pyinstaller &> /dev/null; then
    echo "PyInstaller not found. Installing..."
    pip3 install pyinstaller
fi

# Check if eel is installed
python3 -c "import eel" 2>/dev/null
if [ $? -ne 0 ]; then
    echo "Eel not found. Installing dependencies..."
    pip3 install -r requirements.txt
fi

echo "Building SD3-Converter..."
echo ""

# Clean previous builds
rm -rf build dist

# Build the application
pyinstaller \
    --onedir \
    --windowed \
    --name "SD3-Converter" \
    --add-data "web:web" \
    --add-data "converter_core.py:." \
    --hidden-import "bottle_websocket" \
    --noconfirm \
    --clean \
    app.py

echo ""
echo "======================================"

if [ -d "dist/SD3-Converter.app" ]; then
    echo "Build successful!"
    echo ""
    echo "Output: dist/SD3-Converter.app"
    echo ""
    echo "To run: open dist/SD3-Converter.app"
    echo ""
    echo "To distribute, zip the SD3-Converter.app folder."
elif [ -d "dist/SD3-Converter" ]; then
    echo "Build successful!"
    echo ""
    echo "Output: dist/SD3-Converter/"
    echo ""
    echo "To run: ./dist/SD3-Converter/SD3-Converter"
else
    echo "Build may have failed. Check the output above."
fi

echo "======================================"
