__version__ = "0.2.0"
__version_date__ = "2026-02-27"
__plugin_name__ = "Skip to next relevant frame (CSV)"
__author__ = "BORIS"


def run(media_paths: list, current_time: float = 0.0) -> float | str:
    """
    Reads <video_basename>.csv alongside the first media file.
    CSV must have columns: frame_number (int), relevant (0/1).
    Returns the timestamp (float) of the next relevant frame after
    current_time, or a descriptive str on error/not-found.
    """
    import csv
    import json
    import pathlib
    import subprocess

    if not media_paths:
        return "No media files found for this observation."

    video_path = pathlib.Path(media_paths[0])
    csv_path = video_path.with_suffix(".csv")
    if not csv_path.exists():
        return f"CSV not found: {csv_path}"

    # --- parse CSV ---
    try:
        rows = []
        with csv_path.open() as f:
            reader = csv.DictReader(f)
            if not {"frame_number", "relevant"}.issubset(reader.fieldnames or []):
                return "CSV must have columns: frame_number, relevant"
            for row in reader:
                rows.append((int(row["frame_number"]), int(row["relevant"])))
    except Exception as e:
        return f"CSV parse error: {e}"

    # --- get fps from video via ffprobe (stdlib only, no cv2 required) ---
    def _get_fps(path) -> float:
        try:
            result = subprocess.run(
                ["ffprobe", "-v", "quiet", "-print_format", "json", "-show_streams", str(path)],
                capture_output=True,
                text=True,
                timeout=5,
            )
            for stream in json.loads(result.stdout).get("streams", []):
                if stream.get("codec_type") == "video":
                    num, _, den = stream.get("r_frame_rate", "").partition("/")
                    if den and int(den):
                        return int(num) / int(den)
        except Exception:
            pass
        return 25.0

    fps = _get_fps(video_path)

    current_frame = int(current_time * fps)
    for frame_number, relevant in rows:
        if relevant == 1 and frame_number > current_frame:
            return frame_number / fps  # float → plugins.py seeks here

    return "No more relevant frames after current position."
