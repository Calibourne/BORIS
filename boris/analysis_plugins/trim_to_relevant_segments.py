__version__ = "0.1.0"
__version_date__ = "2026-02-27"
__plugin_name__ = "Trim video to relevant segments (CSV)"
__author__ = "BORIS"


def run(media_paths: list, current_time: float = 0.0) -> str:
    """
    Reads <video_basename>.csv alongside the first media file.
    CSV must have columns: frame_number (int), relevant (0/1).

    Groups consecutive relevant frames (merging gaps ≤ 30 frames) into
    segments, then uses ffmpeg to trim and concatenate them into a new file
    saved next to the original as <stem>_trimmed.mp4.

    Returns a summary string on success, or a descriptive error string.
    """
    import csv
    import datetime
    import json
    import pathlib
    import shutil
    import subprocess
    import tempfile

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

    # --- get fps via ffprobe ---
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

    # --- group relevant frames into segments (merge gaps ≤ 30 frames) ---
    relevant_frames = sorted(f for f, r in rows if r == 1)
    if not relevant_frames:
        return "No relevant frames found in CSV."

    segments = []
    seg_start = seg_end = relevant_frames[0]
    for f in relevant_frames[1:]:
        if f - seg_end <= 30:
            seg_end = f
        else:
            segments.append((seg_start, seg_end))
            seg_start = seg_end = f
    segments.append((seg_start, seg_end))

    time_segments = [(s / fps, e / fps) for s, e in segments]

    # --- determine output path ---
    def _output_path(vpath: pathlib.Path) -> pathlib.Path:
        candidate = vpath.with_name(vpath.stem + "_trimmed.mp4")
        if not candidate.exists():
            return candidate
        ts = datetime.datetime.now().strftime("%H%M%S")
        return vpath.with_name(f"{vpath.stem}_trimmed_{ts}.mp4")

    output = _output_path(video_path)

    # --- ffmpeg trim + concat ---
    ffmpeg = shutil.which("ffmpeg") or "ffmpeg"
    tmp = pathlib.Path(tempfile.mkdtemp())
    try:
        clips = []
        for i, (s, e) in enumerate(time_segments):
            out = tmp / f"clip_{i:04d}.mp4"
            subprocess.run(
                [ffmpeg, "-hide_banner", "-y", "-ss", str(s), "-to", str(e), "-i", str(video_path), "-c", "copy", str(out)],
                check=True,
                capture_output=True,
            )
            clips.append(out)

        list_file = tmp / "list.txt"
        list_file.write_text("\n".join(f"file '{c}'" for c in clips))

        subprocess.run(
            [ffmpeg, "-hide_banner", "-y", "-f", "concat", "-safe", "0", "-i", str(list_file), "-c", "copy", str(output)],
            check=True,
            capture_output=True,
        )
    except subprocess.CalledProcessError as e:
        shutil.rmtree(tmp, ignore_errors=True)
        stderr = e.stderr.decode(errors="replace") if e.stderr else ""
        return f"ffmpeg error: {stderr[-400:]}"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    total_s = sum(e - s for s, e in time_segments)
    return f"Saved {len(segments)} segment(s) ({total_s:.1f} s) → {output}"
