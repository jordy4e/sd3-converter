#!/bin/bash
# Script to set up GitHub repository for SD3 Converter

echo "🦩 SD3 Converter - GitHub Setup"
echo "================================"
echo ""

cd "$(dirname "$0")"

# Check if git is initialized
if [ ! -d ".git" ]; then
    echo "📁 Initializing git repository..."
    git init
fi

# Add all files
echo "📦 Adding files..."
git add .

# Commit
echo "💾 Creating initial commit..."
git commit -m "Initial commit - SD3 Converter for שחייני הנגב"

echo ""
echo "================================"
echo "✅ Local setup complete!"
echo ""
echo "Now you need to:"
echo ""
echo "1. Create a new repository on GitHub:"
echo "   https://github.com/new"
echo "   Name: sd3-converter"
echo ""
echo "2. Then run these commands (replace YOUR_USERNAME):"
echo ""
echo "   git remote add origin https://github.com/YOUR_USERNAME/sd3-converter.git"
echo "   git branch -M main"
echo "   git push -u origin main"
echo ""
echo "================================"

