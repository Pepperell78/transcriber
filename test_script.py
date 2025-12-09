#!/usr/bin/env python3
"""
Test script to verify transcription functionality without requiring actual API calls.
"""

import os
import sys
from pathlib import Path

# Add the current directory to Python path
sys.path.insert(0, str(Path(__file__).parent))

from transcribe import (
    get_file_size_mb,
    calculate_chunks_needed,
    find_audio_files,
    aggregate_transcripts,
    SUPPORTED_FORMATS
)

def test_file_size_calculation():
    """Test file size calculation functions."""
    print("🧪 Testing file size calculations...")
    
    # Create a test file
    test_file = Path("test_dummy.txt")
    test_content = "x" * 1024 * 1024  # 1MB of data
    
    with open(test_file, 'w') as f:
        f.write(test_content)
    
    try:
        size_mb = get_file_size_mb(test_file)
        print(f"   ✅ File size: {size_mb:.2f}MB")
        
        chunks_needed = calculate_chunks_needed(test_file)
        print(f"   ✅ Chunks needed: {chunks_needed}")
        
    finally:
        test_file.unlink()  # Clean up
    
    print()

def test_file_discovery():
    """Test audio file discovery."""
    print("🧪 Testing file discovery...")
    
    # Create some test files
    input_dir = Path("input")
    input_dir.mkdir(exist_ok=True)
    
    test_files = ["test.mp3", "test.wav", "test.txt", "test.m4a"]
    created_files = []
    
    try:
        for filename in test_files:
            test_file = input_dir / filename
            test_file.write_text("dummy content")
            created_files.append(test_file)
        
        audio_files = find_audio_files(input_dir)
        print(f"   ✅ Found {len(audio_files)} audio files")
        
        expected_audio = [f for f in test_files if Path(f).suffix.lower() in SUPPORTED_FORMATS]
        assert len(audio_files) == len(expected_audio), f"Expected {len(expected_audio)}, found {len(audio_files)}"
        
    finally:
        # Clean up
        for file in created_files:
            if file.exists():
                file.unlink()
    
    print()

def test_transcript_aggregation():
    """Test transcript aggregation."""
    print("🧪 Testing transcript aggregation...")
    
    transcripts = [
        "This is the first chunk of audio.",
        "This is the second chunk of audio.",
        "And this is the final chunk."
    ]
    
    result = aggregate_transcripts(transcripts, "test_audio.mp3")
    
    assert "test_audio.mp3" in result
    assert "first chunk" in result
    assert "second chunk" in result
    assert "final chunk" in result
    
    print("   ✅ Transcript aggregation working correctly")
    print()

def test_environment_check():
    """Test environment setup."""
    print("🧪 Testing environment...")
    
    api_key = os.getenv('OPENAI_API_KEY')
    if api_key:
        print("   ✅ OPENAI_API_KEY is set")
    else:
        print("   ⚠️  OPENAI_API_KEY not set (required for actual transcription)")
    
    try:
        import openai
        print("   ✅ OpenAI library available")
    except ImportError:
        print("   ❌ OpenAI library not available")
    
    try:
        import pydub
        print("   ✅ pydub library available")
    except ImportError:
        print("   ❌ pydub library not available")
    
    print()

def main():
    """Run all tests."""
    print("🎵 Audio Transcription Tool - Test Suite")
    print("=" * 40)
    print()
    
    test_file_size_calculation()
    test_file_discovery()
    test_transcript_aggregation()
    test_environment_check()
    
    print("🎉 All tests completed!")
    print()
    print("To test the full transcription pipeline:")
    print("1. Set your OPENAI_API_KEY environment variable")
    print("2. Place an audio file in the input/ directory")
    print("3. Run: python3 transcribe.py")

if __name__ == "__main__":
    main()