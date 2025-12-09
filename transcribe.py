#!/usr/bin/env python3
"""
Audio Transcription Script using OpenAI Whisper API.

Handles long-form audio files by chunking them into segments under 25MB,
processing sequentially with exponential backoff for rate limits,
and aggregating the results into a single transcript.

Usage:
    python transcribe.py                    # Process all files in input/
    python transcribe.py --file input/x.mp3 # Process single file
"""

import os
import sys
import time
import shutil
import logging
import argparse
from pathlib import Path
from datetime import datetime
from typing import Optional

from openai import OpenAI, RateLimitError, APIError
from pydub import AudioSegment


def load_env_file(env_path: Path = Path('.env')) -> None:
    """Load environment variables from .env file if it exists."""
    if env_path.exists():
        with open(env_path, 'r') as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#') and '=' in line:
                    key, value = line.split('=', 1)
                    key = key.strip()
                    value = value.strip()
                    if key and value and not os.getenv(key):
                        os.environ[key] = value

# ============================================================================
# CONFIGURATION
# ============================================================================

# Maximum file size for Whisper API (25MB, using 20MB for safety margin)
MAX_CHUNK_SIZE_MB = 20
MAX_CHUNK_SIZE_BYTES = MAX_CHUNK_SIZE_MB * 1024 * 1024

# Retry configuration for rate limits
MAX_RETRIES = 5
BASE_DELAY_SECONDS = 1  # Exponential backoff: 1, 2, 4, 8, 16 seconds

# Supported audio formats
SUPPORTED_FORMATS = {'.mp3', '.m4a', '.wav', '.ogg', '.flac', '.webm', '.mp4'}

# Directories
INPUT_DIR = Path('input')
OUTPUT_DIR = Path('output')
TEMP_DIR = Path('.temp_chunks')

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler('transcription.log', encoding='utf-8')
    ]
)
logger = logging.getLogger(__name__)


# ============================================================================
# AUDIO ANALYSIS & CHUNKING
# ============================================================================

def get_file_size_mb(file_path: Path) -> float:
    """Return file size in megabytes."""
    return file_path.stat().st_size / (1024 * 1024)


def calculate_chunks_needed(file_path: Path) -> int:
    """
    Calculate the number of chunks needed based on file size.
    
    Args:
        file_path: Path to the audio file
        
    Returns:
        Number of chunks required
    """
    file_size_mb = get_file_size_mb(file_path)
    chunks = int(file_size_mb / MAX_CHUNK_SIZE_MB) + 1
    return max(1, chunks)


def load_audio(file_path: Path) -> AudioSegment:
    """
    Load an audio file using pydub.
    
    Args:
        file_path: Path to the audio file
        
    Returns:
        AudioSegment object
    """
    logger.info(f"Loading audio file: {file_path.name}")
    
    extension = file_path.suffix.lower()
    
    if extension == '.mp3':
        audio = AudioSegment.from_mp3(file_path)
    elif extension == '.m4a':
        audio = AudioSegment.from_file(file_path, format='m4a')
    elif extension == '.wav':
        audio = AudioSegment.from_wav(file_path)
    elif extension == '.ogg':
        audio = AudioSegment.from_ogg(file_path)
    elif extension == '.flac':
        audio = AudioSegment.from_file(file_path, format='flac')
    elif extension in {'.webm', '.mp4'}:
        audio = AudioSegment.from_file(file_path, format=extension[1:])
    else:
        raise ValueError(f"Unsupported audio format: {extension}")
    
    duration_minutes = len(audio) / 60000
    logger.info(f"Audio loaded: {duration_minutes:.1f} minutes")
    
    return audio


def split_audio_into_chunks(
    audio: AudioSegment,
    original_name: str,
    num_chunks: int,
    temp_dir: Path
) -> list[Path]:
    """
    Split audio into chunks and save to temporary directory.
    
    Args:
        audio: AudioSegment to split
        original_name: Name of original file (for naming chunks)
        num_chunks: Number of chunks to create
        temp_dir: Directory to save chunks
        
    Returns:
        List of paths to chunk files
    """
    temp_dir.mkdir(parents=True, exist_ok=True)
    
    total_duration = len(audio)
    chunk_duration = total_duration // num_chunks
    
    chunk_paths = []
    
    logger.info(f"Splitting audio into {num_chunks} chunks...")
    
    for i in range(num_chunks):
        start_time = i * chunk_duration
        
        # For the last chunk, go all the way to the end
        if i == num_chunks - 1:
            end_time = total_duration
        else:
            end_time = (i + 1) * chunk_duration
        
        chunk = audio[start_time:end_time]
        
        # Export as MP3 for consistent handling
        chunk_filename = f"{original_name}_chunk_{i:03d}.mp3"
        chunk_path = temp_dir / chunk_filename
        
        chunk.export(
            chunk_path,
            format='mp3',
            bitrate='128k'  # Reasonable quality while keeping size down
        )
        
        chunk_size_mb = get_file_size_mb(chunk_path)
        logger.info(f"  Created chunk {i+1}/{num_chunks}: {chunk_size_mb:.1f}MB")
        
        chunk_paths.append(chunk_path)
    
    return chunk_paths


# ============================================================================
# TRANSCRIPTION WITH RATE LIMIT HANDLING
# ============================================================================

def transcribe_chunk_with_retry(
    client: OpenAI,
    chunk_path: Path,
    chunk_index: int,
    total_chunks: int
) -> str:
    """
    Transcribe a single audio chunk using Whisper API with retry logic.
    
    Args:
        client: OpenAI client
        chunk_path: Path to the audio chunk
        chunk_index: Index of current chunk (for logging)
        total_chunks: Total number of chunks (for logging)
        
    Returns:
        Transcribed text
        
    Raises:
        Exception: If all retries are exhausted
    """
    logger.info(f"Transcribing chunk {chunk_index + 1}/{total_chunks}...")
    
    for attempt in range(MAX_RETRIES):
        try:
            with open(chunk_path, 'rb') as audio_file:
                transcript = client.audio.transcriptions.create(
                    model="whisper-1",
                    file=audio_file,
                    language="en",  # English - Whisper will produce standard spelling
                    response_format="text"
                )
            
            logger.info(f"  Chunk {chunk_index + 1} transcribed successfully")
            return transcript
            
        except RateLimitError as e:
            delay = BASE_DELAY_SECONDS * (2 ** attempt)
            logger.warning(
                f"  Rate limit hit on chunk {chunk_index + 1}, "
                f"attempt {attempt + 1}/{MAX_RETRIES}. "
                f"Waiting {delay} seconds..."
            )
            
            if attempt < MAX_RETRIES - 1:
                time.sleep(delay)
            else:
                logger.error(f"  Max retries exhausted for chunk {chunk_index + 1}")
                raise
                
        except APIError as e:
            logger.error(f"  API error on chunk {chunk_index + 1}: {e}")
            
            if attempt < MAX_RETRIES - 1:
                delay = BASE_DELAY_SECONDS * (2 ** attempt)
                logger.info(f"  Retrying in {delay} seconds...")
                time.sleep(delay)
            else:
                raise
    
    raise Exception(f"Failed to transcribe chunk {chunk_index + 1} after {MAX_RETRIES} attempts")


def transcribe_all_chunks(
    client: OpenAI,
    chunk_paths: list[Path]
) -> list[str]:
    """
    Transcribe all chunks sequentially.
    
    Args:
        client: OpenAI client
        chunk_paths: List of paths to chunk files
        
    Returns:
        List of transcribed texts in order
    """
    transcripts = []
    total_chunks = len(chunk_paths)
    
    for i, chunk_path in enumerate(chunk_paths):
        # Small delay between chunks to be respectful of rate limits
        if i > 0:
            time.sleep(0.5)
        
        transcript = transcribe_chunk_with_retry(
            client, chunk_path, i, total_chunks
        )
        transcripts.append(transcript)
    
    return transcripts


# ============================================================================
# OUTPUT AGGREGATION
# ============================================================================

def aggregate_transcripts(transcripts: list[str], original_filename: str) -> str:
    """
    Combine all chunk transcripts into a single, readable document.
    
    Args:
        transcripts: List of transcript texts
        original_filename: Name of the original audio file
        
    Returns:
        Complete, formatted transcript
    """
    # Header
    header = f"""# Transcript
## Source: {original_filename}
## Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

---

"""
    
    # Combine transcripts with proper spacing
    # Remove any leading/trailing whitespace from each chunk
    cleaned_transcripts = [t.strip() for t in transcripts if t.strip()]
    
    # Join with double newlines for readability
    body = '\n\n'.join(cleaned_transcripts)
    
    return header + body


def save_transcript(
    transcript: str,
    original_filename: str,
    output_dir: Path
) -> Path:
    """
    Save the transcript to the output directory.
    
    Args:
        transcript: The complete transcript text
        original_filename: Name of the original audio file
        output_dir: Directory to save the transcript
        
    Returns:
        Path to the saved transcript file
    """
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # Create output filename
    base_name = Path(original_filename).stem
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    output_filename = f"{base_name}_transcript_{timestamp}.txt"
    output_path = output_dir / output_filename
    
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(transcript)
    
    logger.info(f"Transcript saved to: {output_path}")
    
    return output_path


# ============================================================================
# CLEANUP
# ============================================================================

def cleanup_temp_files(temp_dir: Path) -> None:
    """
    Remove all temporary chunk files and the temp directory.
    
    Args:
        temp_dir: Path to the temporary directory
    """
    if temp_dir.exists():
        shutil.rmtree(temp_dir)
        logger.info("Temporary files cleaned up")


# ============================================================================
# MAIN ORCHESTRATION
# ============================================================================

def process_audio_file(file_path: Path, client: OpenAI) -> Optional[Path]:
    """
    Process a single audio file through the full transcription pipeline.
    
    Args:
        file_path: Path to the audio file
        client: OpenAI client
        
    Returns:
        Path to the output transcript, or None if failed
    """
    logger.info(f"\n{'='*60}")
    logger.info(f"Processing: {file_path.name}")
    logger.info(f"{'='*60}")
    
    file_size_mb = get_file_size_mb(file_path)
    logger.info(f"File size: {file_size_mb:.1f}MB")
    
    temp_dir = TEMP_DIR / file_path.stem
    chunk_paths = []
    
    try:
        # Calculate chunks needed
        num_chunks = calculate_chunks_needed(file_path)
        
        if file_size_mb <= 25:  # Whisper API limit is 25MB
            # File is within API limit - try direct processing first
            logger.info("File is within API limit - attempting direct processing")
            
            try:
                with open(file_path, 'rb') as audio_file:
                    transcript = client.audio.transcriptions.create(
                        model="whisper-1",
                        file=audio_file,
                        language="en",
                        response_format="text"
                    )
                
                transcripts = [transcript]
                logger.info("Direct processing successful - no chunking needed")
            except Exception as e:
                logger.warning(f"Direct processing failed: {e}")
                logger.info("Falling back to chunking method...")
                
                # Fall back to chunking if direct processing fails
                audio = load_audio(file_path)
                chunk_paths = split_audio_into_chunks(
                    audio, file_path.stem, num_chunks, temp_dir
                )
                
                # Transcribe all chunks
                transcripts = transcribe_all_chunks(client, chunk_paths)
        else:
            # Large file - chunk and process
            logger.info(f"File requires chunking into {num_chunks} parts")
            
            # Load and split audio
            audio = load_audio(file_path)
            chunk_paths = split_audio_into_chunks(
                audio, file_path.stem, num_chunks, temp_dir
            )
            
            # Transcribe all chunks
            transcripts = transcribe_all_chunks(client, chunk_paths)
        
        # Aggregate and save
        full_transcript = aggregate_transcripts(transcripts, file_path.name)
        output_path = save_transcript(full_transcript, file_path.name, OUTPUT_DIR)
        
        logger.info(f"Successfully transcribed: {file_path.name}")
        
        return output_path
        
    except Exception as e:
        logger.error(f"Failed to process {file_path.name}: {e}")
        return None
        
    finally:
        # Always clean up temp files
        cleanup_temp_files(temp_dir)


def find_audio_files(input_dir: Path) -> list[Path]:
    """
    Find all supported audio files in the input directory.
    
    Args:
        input_dir: Directory to search
        
    Returns:
        List of audio file paths
    """
    audio_files = []
    
    for file_path in input_dir.iterdir():
        if file_path.is_file() and file_path.suffix.lower() in SUPPORTED_FORMATS:
            audio_files.append(file_path)
    
    return sorted(audio_files)


def main():
    """Main entry point."""
    # Load environment variables from .env file if it exists
    load_env_file()
    
    parser = argparse.ArgumentParser(
        description='Transcribe audio files using OpenAI Whisper API'
    )
    parser.add_argument(
        '--file', '-f',
        type=Path,
        help='Path to a specific audio file to transcribe'
    )
    args = parser.parse_args()
    
    # Check for API key
    api_key = os.getenv('OPENAI_API_KEY')
    if not api_key:
        logger.error("OPENAI_API_KEY environment variable not set")
        logger.error("Set it with: export OPENAI_API_KEY='your-key-here'")
        sys.exit(1)
    
    # Initialise OpenAI client
    client = OpenAI(api_key=api_key)
    
    # Determine files to process
    if args.file:
        if not args.file.exists():
            logger.error(f"File not found: {args.file}")
            sys.exit(1)
        if args.file.suffix.lower() not in SUPPORTED_FORMATS:
            logger.error(f"Unsupported format: {args.file.suffix}")
            logger.error(f"Supported formats: {', '.join(SUPPORTED_FORMATS)}")
            sys.exit(1)
        files_to_process = [args.file]
    else:
        # Process all files in input directory
        INPUT_DIR.mkdir(parents=True, exist_ok=True)
        files_to_process = find_audio_files(INPUT_DIR)
        
        if not files_to_process:
            logger.info(f"No audio files found in {INPUT_DIR}/")
            logger.info(f"Supported formats: {', '.join(SUPPORTED_FORMATS)}")
            logger.info("Place audio files in the input folder and run again.")
            sys.exit(0)
    
    # Process files
    logger.info(f"\nFound {len(files_to_process)} file(s) to process")
    
    successful = 0
    failed = 0
    
    for file_path in files_to_process:
        result = process_audio_file(file_path, client)
        if result:
            successful += 1
        else:
            failed += 1
    
    # Summary
    logger.info(f"\n{'='*60}")
    logger.info("PROCESSING COMPLETE")
    logger.info(f"{'='*60}")
    logger.info(f"Successful: {successful}")
    logger.info(f"Failed: {failed}")
    logger.info(f"Output directory: {OUTPUT_DIR.absolute()}")


if __name__ == '__main__':
    main()
