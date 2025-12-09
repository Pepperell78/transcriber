# TASK.md - Audio Transcription Script

## Objective

Create a Python script that transcribes long-form audio files (potentially multiple hours) using the OpenAI Whisper API, handling the 25MB file size limit through intelligent chunking.

## Requirements

### Input
- [ ] Accept audio files from `./input/` folder
- [ ] Support formats: .mp3, .m4a, .wav, .ogg, .flac
- [ ] Handle files of any length (multi-hour recordings)

### Processing
- [ ] Calculate required chunks based on 25MB limit
- [ ] Split audio into appropriately-sized chunks
- [ ] Store chunks in a temporary directory
- [ ] Process chunks sequentially (not concurrently)
- [ ] Implement exponential backoff for rate limits
- [ ] Maximum 5 retry attempts per chunk
- [ ] Log progress throughout processing

### Output
- [ ] Aggregate all chunk transcripts into single document
- [ ] Ensure readable, well-formatted output
- [ ] Use UK English in transcript (via Whisper language parameter)
- [ ] Save to `./output/` folder with timestamp
- [ ] Clean up all temporary chunk files

### Error Handling
- [ ] Handle OpenAI rate limits (429 errors) gracefully
- [ ] Retry failed chunks with exponential backoff
- [ ] Log errors with full context
- [ ] Ensure temp files cleaned even on failure

## Implementation Steps

1. **Setup & Configuration**
   - Load environment variables (OPENAI_API_KEY)
   - Configure logging
   - Define constants (chunk size, retry settings)

2. **Audio Analysis**
   - Load audio file with pydub
   - Calculate file size
   - Determine number of chunks needed

3. **Chunking Function**
   - Split audio into chunks by duration
   - Export chunks to temp directory
   - Return list of chunk file paths

4. **Transcription Function**
   - Send chunk to Whisper API
   - Handle rate limit errors with backoff
   - Return transcript text

5. **Aggregation Function**
   - Combine all chunk transcripts
   - Ensure proper ordering
   - Format output nicely

6. **Cleanup Function**
   - Delete all temporary chunk files
   - Delete temp directory
   - Run on success AND failure

7. **Main Orchestration**
   - Scan input folder for audio files
   - Process each file through pipeline
   - Save results to output folder

## Technical Notes

### Chunk Size Calculation
- Target chunk size: ~20MB (safety margin from 25MB limit)
- Calculate duration based on audio bitrate
- Err on side of smaller chunks

### Rate Limit Handling
```python
# Exponential backoff pattern
delays = [1, 2, 4, 8, 16]  # seconds
for attempt, delay in enumerate(delays):
    try:
        result = call_whisper_api(chunk)
        break
    except RateLimitError:
        time.sleep(delay)
```

### File Naming Convention
- Temp chunks: `{original_name}_chunk_{n:03d}.mp3`
- Output: `{original_name}_transcript_{timestamp}.txt`

## Acceptance Criteria

- [ ] Successfully transcribes a 2+ hour audio file
- [ ] Handles rate limits without crashing
- [ ] Produces readable, complete transcript
- [ ] Cleans up all temp files
- [ ] Logs progress clearly
- [ ] Works with .mp3 and .m4a formats
