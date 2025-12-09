# Audio Transcriber

A Python tool for transcribing long-form audio files using the OpenAI Whisper API. Handles files of any length by intelligently chunking audio to work within the API's 25MB limit.

## Features

- **Long-form audio support**: Automatically chunks files that exceed the 25MB limit
- **Multiple formats**: Supports .mp3, .m4a, .wav, .ogg, .flac, .webm, .mp4
- **Rate limit handling**: Exponential backoff for API rate limits
- **Automatic cleanup**: Temporary chunk files are removed after processing
- **UK English output**: Transcripts formatted in UK English

## Prerequisites

1. **Python 3.11+**
2. **ffmpeg** installed on your system:
   - macOS: `brew install ffmpeg`
   - Ubuntu/Debian: `sudo apt-get install ffmpeg`
   - Windows: Download from [ffmpeg.org](https://ffmpeg.org/download.html)
3. **OpenAI API key**: Get one from [platform.openai.com](https://platform.openai.com)

## Installation

```bash
# Clone or download this project
cd audio-transcriber

# Install Python dependencies
pip install -r requirements.txt

# Set your OpenAI API key
export OPENAI_API_KEY='your-api-key-here'
```

## Usage

### Process all files in input folder

```bash
# Place audio files in the input/ folder
python transcribe.py
```

### Process a specific file

```bash
python transcribe.py --file path/to/your/audio.mp3
```

## Directory Structure

```
audio-transcriber/
├── input/          # Place audio files here
├── output/         # Transcripts will appear here
├── transcribe.py   # Main script
├── requirements.txt
└── CLAUDE.md       # Context for Claude Code
```

## Output

Transcripts are saved to the `output/` folder with the naming convention:
```
{original_filename}_transcript_{YYYYMMDD_HHMMSS}.txt
```

## Technical Details

- **Chunk size**: Files are split into ~20MB chunks (safety margin from 25MB limit)
- **Processing**: Chunks are processed sequentially to avoid rate limits
- **Retry logic**: Failed API calls retry up to 5 times with exponential backoff
- **Format**: Chunks are converted to MP3 at 128kbps for consistent processing

## Troubleshooting

### "OPENAI_API_KEY environment variable not set"
```bash
export OPENAI_API_KEY='sk-...'
```

### "No audio files found"
Place audio files in the `input/` folder with supported extensions.

### Rate limit errors
The script handles rate limits automatically with exponential backoff. If you're hitting limits frequently, consider waiting between large files.

## Licence

MIT
