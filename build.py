#!/usr/bin/env python3
"""
modSynth Build Script
====================

Generates all required files for the modSynth DecentSampler library:
- Audio samples (via generate_samples.py)
- UI graphics (via generate_panel.py)
- Validates the complete library structure

Run this script to rebuild the entire modSynth library from scratch.
"""

import os
import sys
import subprocess
import time
from pathlib import Path

# Fix Windows console encoding issues
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except:
        pass

def print_header(title):
    """Print a formatted header"""
    print(f"\n{'='*60}")
    print(f"🔺 {title}")
    print(f"{'='*60}")

def print_step(step_name):
    """Print a formatted step"""
    print(f"\n📋 {step_name}...")

def print_success(message):
    """Print a success message"""
    print(f"✅ {message}")

def print_error(message):
    """Print an error message"""
    print(f"❌ {message}")

def run_script(script_name, description):
    """Run a Python script and handle errors"""
    print_step(f"Running {description}")
    
    try:
        result = subprocess.run([sys.executable, script_name], 
                              capture_output=True, text=True, check=True)
        
        if result.stdout:
            print(result.stdout)
        
        print_success(f"{description} completed successfully")
        return True
        
    except subprocess.CalledProcessError as e:
        print_error(f"{description} failed with exit code {e.returncode}")
        if e.stdout:
            print("STDOUT:", e.stdout)
        if e.stderr:
            print("STDERR:", e.stderr)
        return False
    except FileNotFoundError:
        print_error(f"Script {script_name} not found")
        return False

def check_dependencies():
    """Check if required Python packages are installed"""
    print_step("Checking dependencies")
    
    required_packages = ['numpy', 'scipy', 'PIL']
    missing_packages = []
    
    for package in required_packages:
        try:
            if package == 'PIL':
                import PIL
            else:
                __import__(package)
            print(f"   ✅ {package}")
        except ImportError:
            missing_packages.append(package)
            print(f"   ❌ {package}")
    
    if missing_packages:
        print_error("Missing required packages. Install with:")
        print(f"   pip install -r requirements.txt")
        return False
    
    print_success("All dependencies available")
    return True

def validate_library_structure():
    """Validate that the library structure is correct"""
    print_step("Validating library structure")
    
    base_path = Path("modSynth")
    required_files = [
        "modSynth.dspreset",
        "DSLibraryInfo.xml"
    ]
    
    required_dirs = [
        "Samples",
        "Resources"
    ]
    
    # Check files in modSynth directory
    for file_name in required_files:
        file_path = base_path / file_name
        if file_path.exists():
            print(f"   ✅ {file_name}")
        else:
            print(f"   ❌ {file_name} (missing)")
            return False
    
    # Check directories in modSynth directory
    for dir_name in required_dirs:
        dir_path = base_path / dir_name
        if dir_path.exists() and dir_path.is_dir():
            file_count = len(list(dir_path.glob("*")))
            print(f"   ✅ {dir_name}/ ({file_count} files)")
        else:
            print(f"   ❌ {dir_name}/ (missing or empty)")
            return False
    
    # Check files in root directory
    root_files = ["README.md", "modSynth_v1.jpg"]
    for file_name in root_files:
        file_path = Path(file_name)
        if file_path.exists():
            print(f"   ✅ {file_name} (root)")
        else:
            print(f"   ❌ {file_name} (missing from root)")
            return False
    
    print_success("Library structure is valid")
    return True

def get_library_stats():
    """Get statistics about the generated library"""
    print_step("Gathering library statistics")
    
    base_path = Path("modSynth")
    
    # Count files and calculate sizes
    sample_files = list(base_path.glob("Samples/*.wav"))
    resource_files = list(base_path.glob("Resources/*"))
    
    sample_size = sum(f.stat().st_size for f in sample_files)
    resource_size = sum(f.stat().st_size for f in resource_files)
    
    print(f"   📊 Audio Samples: {len(sample_files)} files ({sample_size/1024/1024:.1f} MB)")
    print(f"   📊 UI Resources: {len(resource_files)} files ({resource_size/1024:.1f} KB)")
    print(f"   📊 Total Library Size: {(sample_size + resource_size)/1024/1024:.1f} MB")
    
    return {
        'sample_count': len(sample_files),
        'resource_count': len(resource_files),
        'total_size_mb': (sample_size + resource_size) / 1024 / 1024
    }

def main():
    """Main build process"""
    start_time = time.time()
    
    print_header("modSynth Library Builder")
    print("🎵 Building complete DecentSampler library from source")
    
    # Check dependencies first
    if not check_dependencies():
        print_error("Build failed: Missing dependencies")
        return 1
    
    # Step 1: Generate audio samples
    if not run_script("generate_samples.py", "Audio Sample Generation"):
        print_error("Build failed: Could not generate audio samples")
        return 1
    
    # Step 2: Generate UI graphics
    if not run_script("generate_panel.py", "UI Graphics Generation"):
        print_error("Build failed: Could not generate UI graphics")
        return 1
    
    # Step 3: Validate library structure
    if not validate_library_structure():
        print_error("Build failed: Invalid library structure")
        return 1
    
    # Step 4: Get statistics
    stats = get_library_stats()
    
    # Build completion
    build_time = time.time() - start_time
    
    print_header("Build Complete!")
    print(f"✅ modSynth library built successfully in {build_time:.1f} seconds")
    print(f"📁 Output: modSynth/")
    print(f"🎹 Ready to load in DecentSampler")
    
    print(f"\n📈 Final Statistics:")
    print(f"   • {stats['sample_count']} audio samples generated")
    print(f"   • {stats['resource_count']} UI graphics created")
    print(f"   • {stats['total_size_mb']:.1f} MB total library size")
    
    print(f"\n🚀 Next Steps:")
    print(f"   1. Load 'modSynth/' in DecentSampler")
    print(f"   2. Test the synthesizer")
    print(f"   3. Share your music!")
    
    return 0

if __name__ == "__main__":
    sys.exit(main()) 