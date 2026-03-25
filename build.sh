#!/bin/bash
set -e

echo "🧹 Cleaning up..."
rm -rf package package_dashboard website_monitor.zip dashboard.zip

echo "📦 Installing dependencies..."
pip install -r requirements.txt --target ./package --quiet
cp src/*.py package/

echo "🗜  Building monitor ZIP..."
cd package && zip -r ../website_monitor.zip . -x "*.pyc" -x "*/__pycache__/*" && cd ..

echo "📦 Building dashboard ZIP..."
cp -r package package_dashboard
echo "🗜  Building dashboard ZIP..."
cd package_dashboard && zip -r ../dashboard.zip . -x "*.pyc" -x "*/__pycache__/*" && cd ..

echo "✅ Built: website_monitor.zip + dashboard.zip"
