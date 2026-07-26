# YouTube Caption Extractor

This tool allows you to download YouTube captions (including auto-generated ones) and convert them into a readable format.

This project uses [uv](https://docs.astral.sh/uv/) for dependency management.

## Installation

Install [uv](https://docs.astral.sh/uv/getting-started/installation/), then sync the dependencies:

```sh
uv sync
```

## Usage

Run the script with `uv run` (uv resolves and provides `yt-dlp` automatically):

```sh
uv run get_captions.py "https://www.youtube.com/watch?v=XXXXXXXXXXX" --lang en --shorten --name "custom_filename"
```

- `--lang en` : Specifies the caption language code (default: en). Common codes are listed in `--help`, and any `yt-dlp --sub-lang` value is accepted.
- `--list-langs` : Lists the caption languages actually available for the given video, then exits (e.g. `uv run get_captions.py "URL" --list-langs`).
- `--shorten` : Uses shortened file name (video ID).
- `--name "custom_filename"` : Saves the file with the specified name (sanitized for safety). If not specified, the default name is used.
- `--timestamps` : Prefixes each caption line with its start time as `[HH:MM:SS]`.

Captions are always saved in the `./output/` directory.

## License

This script is released under the MIT License.
Additionally, this tool utilizes [yt-dlp](https://github.com/yt-dlp/yt-dlp).
