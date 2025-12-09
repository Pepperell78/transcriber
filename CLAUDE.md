# CLAUDE.md

This file provides guidance to Claude Code when working with this repository.

## Project Overview

Audio transcription tool using OpenAI Whisper API with intelligent chunking for long-form audio files.

## Tech Stack

- Python 3.11+
- OpenAI Whisper API (not local whisper)
- pydub (audio processing/chunking)
- ffmpeg (audio format handling)

## Project Structure

```
audio-transcriber/
├── CLAUDE.md           # This file - project context
├── TASK.md             # Task specification
├── transcribe.py       # Main transcription script
├── input/              # Place audio files here (.mp3, .m4a, .wav)
├── output/             # Transcripts saved here
└── requirements.txt    # Python dependencies
```

## Commands

- Install: `pip install -r requirements.txt`
- Run: `python transcribe.py`
- Test single file: `python transcribe.py --file input/myfile.mp3`

## Code Style

- Use UK English in comments and output
- Type hints on all functions
- Docstrings for public functions
- snake_case for functions/variables
- UPPER_CASE for constants
- Logging over print statements

## Key Constraints

- OpenAI Whisper API limit: 25MB per request
- Sequential API calls only (no concurrency)
- Exponential backoff for rate limits
- Clean up temporary chunk files after processing

## Environment

- Requires `OPENAI_API_KEY` environment variable
- Requires ffmpeg installed on system

## Error Handling

- Graceful handling of rate limits (429 errors)
- Retry with exponential backoff (max 5 retries)
- Log all errors with context
- Never leave orphaned temp files
