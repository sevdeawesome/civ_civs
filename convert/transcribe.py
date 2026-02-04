#!/usr/bin/env python3
"""Transcribe audio using OpenAI Whisper API."""

import os
import subprocess
import tempfile
from pathlib import Path
from openai import OpenAI

# Configuration
API_KEY = os.environ.get("OPENAI_API_KEY", "YOUR_API_KEY_HERE")
INPUT_FILE = "/home/sevdeawesome/projects/civ_civs/convert/published-1765562520.mp3"
OUTPUT_FILE = "/home/sevdeawesome/projects/civ_civs/convert/transcript.txt"
CHUNK_DURATION_SECONDS = 600  # 10 minutes per chunk (keeps under 25MB limit)

def get_audio_duration(file_path: str) -> float:
    """Get duration of audio file in seconds."""
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", file_path],
        capture_output=True, text=True
    )
    return float(result.stdout.strip())

def split_audio(input_file: str, chunk_duration: int, output_dir: str) -> list[str]:
    """Split audio file into chunks."""
    duration = get_audio_duration(input_file)
    chunks = []

    start = 0
    chunk_num = 0
    while start < duration:
        output_path = os.path.join(output_dir, f"chunk_{chunk_num:03d}.mp3")
        subprocess.run([
            "ffmpeg", "-y", "-i", input_file,
            "-ss", str(start),
            "-t", str(chunk_duration),
            "-acodec", "copy",
            output_path
        ], capture_output=True)
        chunks.append(output_path)
        print(f"Created chunk {chunk_num}: {start}s - {min(start + chunk_duration, duration):.1f}s")
        start += chunk_duration
        chunk_num += 1

    return chunks

def transcribe_chunk(client: OpenAI, audio_path: str) -> str:
    """Transcribe a single audio chunk."""
    with open(audio_path, "rb") as audio_file:
        transcript = client.audio.transcriptions.create(
            model="whisper-1",
            file=audio_file,
            response_format="text"
        )
    return transcript

def main():
    client = OpenAI(api_key=API_KEY)

    print(f"Processing: {INPUT_FILE}")
    duration = get_audio_duration(INPUT_FILE)
    print(f"Total duration: {duration/60:.1f} minutes")

    # Check file size
    file_size = os.path.getsize(INPUT_FILE) / (1024 * 1024)
    print(f"File size: {file_size:.1f} MB")

    full_transcript = []

    if file_size <= 24:
        # File is small enough, transcribe directly
        print("Transcribing directly...")
        transcript = transcribe_chunk(client, INPUT_FILE)
        full_transcript.append(transcript)
    else:
        # Need to split into chunks
        print(f"Splitting into {CHUNK_DURATION_SECONDS/60:.0f}-minute chunks...")
        with tempfile.TemporaryDirectory() as temp_dir:
            chunks = split_audio(INPUT_FILE, CHUNK_DURATION_SECONDS, temp_dir)
            print(f"Created {len(chunks)} chunks")

            for i, chunk_path in enumerate(chunks):
                print(f"Transcribing chunk {i+1}/{len(chunks)}...")
                transcript = transcribe_chunk(client, chunk_path)
                full_transcript.append(transcript)
                print(f"  Done ({len(transcript)} chars)")

    # Combine and save
    final_transcript = "\n\n".join(full_transcript)
    with open(OUTPUT_FILE, "w") as f:
        f.write(final_transcript)

    print(f"\nTranscription complete!")
    print(f"Output saved to: {OUTPUT_FILE}")
    print(f"Total length: {len(final_transcript)} characters")

if __name__ == "__main__":
    main()
