import os
import re
import sys
import subprocess
import argparse
import tempfile
import unicodedata

def clean_captions(text, timestamps=False):
    """Clean YouTube captions by removing HTML tags and consecutive duplicate lines.

    Timestamp cue lines (e.g., "00:01:23.456 --> 00:01:25.789") are always removed.
    When timestamps is True, each caption line is prefixed with its start time as
    "[HH:MM:SS]" instead of dropping the timing information entirely.
    """
    # Matches a VTT cue line and captures the start time down to the second.
    cue_pattern = re.compile(r'^(\d{2}:\d{2}:\d{2})\.\d{3} -->')

    lines = text.split("\n")
    cleaned_lines = []
    prev_line = None
    current_ts = None
    for line in lines:
        line = line.strip()

        # Handle cue timing lines: capture the start time, then drop the line.
        cue_match = cue_pattern.match(line)
        if cue_match:
            current_ts = cue_match.group(1)
            continue

        # Remove HTML/inline tags (e.g., "<i>text</i>" → "text")
        line = re.sub(r'<[^>]*>', '', line).strip()

        if line and line != prev_line:  # Remove empty & consecutive duplicate lines
            if timestamps and current_ts:
                cleaned_lines.append(f"[{current_ts}] {line}")
            else:
                cleaned_lines.append(line)
            prev_line = line

    return "\n".join(cleaned_lines)

# Common YouTube caption language codes shown in --help. This is only a hint:
# yt-dlp accepts any language code, and availability depends on the video.
COMMON_LANGUAGES = [
    ("en", "English"), ("ja", "Japanese"), ("es", "Spanish"),
    ("fr", "French"), ("de", "German"), ("it", "Italian"),
    ("pt", "Portuguese"), ("ru", "Russian"), ("ko", "Korean"),
    ("hi", "Hindi"), ("ar", "Arabic"),
    ("zh-Hans", "Chinese (Simplified)"), ("zh-Hant", "Chinese (Traditional)"),
]

def language_help_epilog():
    """Build the --help epilog listing common language codes, three per row."""
    lines = ["Common --lang codes (any yt-dlp --sub-lang value is accepted):"]
    row = []
    for code, name in COMMON_LANGUAGES:
        row.append(f"{code:<8}{name}")
        if len(row) == 3:
            lines.append("  " + "".join(f"{cell:<26}" for cell in row).rstrip())
            row = []
    if row:
        lines.append("  " + "".join(f"{cell:<26}" for cell in row).rstrip())
    lines.append("")
    lines.append("Tip: run with --list-langs to see the languages actually")
    lines.append("available for a specific video.")
    return "\n".join(lines)

def ensure_yt_dlp():
    """Exit with a helpful message if yt-dlp is not available."""
    try:
        subprocess.run(["yt-dlp", "--version"], check=True, stdout=subprocess.DEVNULL)
    except FileNotFoundError:
        print("Error: yt-dlp is not available. Run this script with `uv run get_captions.py ...`, or install the dependencies with `uv sync`.")
        sys.exit(1)

def list_languages(url):
    """List the caption languages available for a video via yt-dlp --list-subs."""
    ensure_yt_dlp()
    print("Available caption languages (use a code from the 'Language' column with --lang):\n")
    try:
        subprocess.run(["yt-dlp", "--list-subs", "--skip-download", url], check=True)
    except subprocess.CalledProcessError:
        print("\nError: could not list caption languages. Check that the URL is correct and the video is available.")
        sys.exit(1)

def sanitize_filename(name):
    """Sanitize filename to avoid unsafe characters, allowing safe Unicode characters."""
    name = unicodedata.normalize('NFKC', name)
    name = re.sub(r'[^\w\d\u4E00-\u9FFF._-]', '_', name)  # Allow alphanumeric, CJK, dot, underscore, and hyphen
    return name.strip("._-")  # Remove leading/trailing dots, underscores, or hyphens

def download_captions(url, lang="en", shorten=False, name=None, timestamps=False):
    """Download and clean YouTube captions, save in ./output."""
    output_dir = "./output"
    os.makedirs(output_dir, exist_ok=True)

    # Check if yt-dlp is installed
    ensure_yt_dlp()

    # Use a temporary directory within output_dir.
    with tempfile.TemporaryDirectory(dir=output_dir) as temp_dir:
        current_dir = os.getcwd()
        os.chdir(temp_dir)

        # Set output options based on user input
        if name:
            output_opts = ["-o", f"{sanitize_filename(name)}.%(ext)s"]
        elif shorten:
            output_opts = ["-o", "%(id)s.%(ext)s"]
        else:
            output_opts = []

        # Download subtitles
        subprocess.run([
            "yt-dlp", "--write-auto-sub", "--sub-lang", lang, "--skip-download"
        ] + output_opts + [url], check=True)

        os.chdir(current_dir)

        # Process downloaded .vtt files in temp_dir
        for filename in os.listdir(temp_dir):
            if filename.endswith(".vtt"):
                input_path = os.path.join(temp_dir, filename)
                output_path = os.path.join(output_dir, filename.replace(".vtt", ".txt"))
                with open(input_path, "r", encoding="utf-8") as f:
                    raw_text = f.read()
                cleaned_text = clean_captions(raw_text, timestamps=timestamps)
                # Save the cleaned captions to output_path
                with open(output_path, "w", encoding="utf-8") as f:
                    f.write(cleaned_text)

    print(f"Captions have been saved to {output_path}.")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="YouTube Caption Downloader",
        epilog=language_help_epilog(),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("url", help="YouTube video URL")
    parser.add_argument("--lang", default="en", help="Caption language code (default: en). See common codes below, or use --list-langs to list a video's available languages.")
    parser.add_argument("--list-langs", action="store_true", help="List the caption languages available for the given video and exit")
    parser.add_argument("--shorten", action="store_true", help="Use short file names")
    parser.add_argument("--name", help="Custom filename (without extension)")
    parser.add_argument("--timestamps", action="store_true", help="Prefix each caption line with its start time [HH:MM:SS]")
    args = parser.parse_args()

    if args.list_langs:
        list_languages(args.url)
        sys.exit(0)

    download_captions(args.url, args.lang, args.shorten, args.name, args.timestamps)