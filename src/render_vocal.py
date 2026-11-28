"""
Open-Source Non-Diffusion Korean Singing Voice Renderer
Uses:
  - edge-tts (ko-KR-SunHiNeural) for crisp, natural Korean syllable phonetic bases (zero diffusion)
  - pyworld (WORLD Vocoder) for F0 pitch-contour re-synthesis, vowel-nucleus time-stretching,
    formant brightening, and breathy BOL4-style airiness
  - Spotify pedalboard for studio vocal compression, EQ, stereo doubling, delay, and plate reverb

Runs concurrently for `lead_vocal` and `harmony_vocal` in GitHub Actions!
"""

import argparse
import asyncio
import json
import math
import subprocess
from pathlib import Path
import edge_tts
import numpy as np
import pyworld as pw
import soundfile as sf
from scipy.interpolate import interp1d
from scipy.signal import butter, filtfilt
from pedalboard import (
    Chorus,
    Compressor,
    Delay,
    HighShelfFilter,
    HighpassFilter,
    Limiter,
    PeakFilter,
    Pedalboard,
    Reverb,
)

SAMPLE_RATE = 44100
FRAME_PERIOD_MS = 5.0
VOICE_ID = "ko-KR-SunHiNeural"


def midi_to_hz(midi_note: float) -> float:
    return 440.0 * (2.0 ** ((midi_note - 69.0) / 12.0))


def has_korean_batchim(ch: str) -> bool:
    """Return True if a Hangul syllable block has a final consonant (받침)."""
    if not ch:
        return False
    code = ord(ch[0])
    if 0xAC00 <= code <= 0xD7A3:
        return ((code - 0xAC00) % 28) != 0
    return False


async def fetch_syllable_wav(syllable: str, cache_dir: Path, sem: asyncio.Semaphore) -> Path:
    """Synthesize a clean single Korean syllable with edge-tts and convert to 44.1kHz mono WAV."""
    out_wav = cache_dir / f"syl_{ord(syllable[0]):x}.wav"
    if out_wav.exists() and out_wav.stat().st_size > 1000:
        return out_wav

    mp3_path = cache_dir / f"syl_{ord(syllable[0]):x}.mp3"
    async with sem:
        for attempt in range(4):
            try:
                comm = edge_tts.Communicate(syllable, voice=VOICE_ID, rate="-18%", pitch="+2Hz")
                await comm.save(str(mp3_path))
                break
            except Exception as exc:
                if attempt == 3:
                    raise RuntimeError(f"Failed to fetch syllable '{syllable}': {exc}") from exc
                await asyncio.sleep(1.0 * (attempt + 1))

    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-i", str(mp3_path), "-ac", "1", "-ar", str(SAMPLE_RATE), str(out_wav)],
        check=True,
    )
    if mp3_path.exists():
        mp3_path.unlink()
    return out_wav


async def prepare_all_syllables(syllables: list[str], cache_dir: Path) -> dict[str, Path]:
    cache_dir.mkdir(parents=True, exist_ok=True)
    sem = asyncio.Semaphore(6)
    unique = sorted(set(syllables))
    tasks = [fetch_syllable_wav(s, cache_dir, sem) for s in unique]
    paths = await asyncio.gather(*tasks)
    return dict(zip(unique, paths))


def trim_silence(x: np.ndarray, threshold_ratio: float = 0.025) -> np.ndarray:
    peak = np.max(np.abs(x))
    if peak < 1e-6:
        return x
    thr = peak * threshold_ratio
    idx = np.where(np.abs(x) > thr)[0]
    if len(idx) == 0:
        return x
    pad = int(0.012 * SAMPLE_RATE)
    start = max(0, idx[0] - pad)
    end = min(len(x), idx[-1] + pad)
    return x[start:end]


def analyze_syllable(wav_path: Path):
    """Extract WORLD vocoder parameters (f0, sp, ap) from a clean syllable WAV."""
    x, sr = sf.read(str(wav_path), dtype="float64")
    if x.ndim > 1:
        x = x.mean(axis=1)
    x = trim_silence(x)
    # Normalize input RMS so every syllable has consistent singing loudness
    rms = float(np.sqrt(np.mean(x ** 2) + 1e-12))
    x = x * (0.18 / rms)

    f0, t = pw.dio(x, sr, frame_period=FRAME_PERIOD_MS, f0_floor=110.0, f0_ceil=650.0)
    f0 = pw.stonemask(x, f0, t, sr)
    sp = pw.cheaptrick(x, f0, t, sr)
    ap = pw.d4c(x, f0, t, sr)
    return f0, sp, ap


def warp_spectral_envelope(sp: np.ndarray, formant_shift: float) -> np.ndarray:
    """Subtle vocal tract formant brightening (e.g. 1.03x for sweet youthful BOL4 timbre)."""
    if abs(formant_shift - 1.0) < 1e-4:
        return sp
    n_frames, n_bins = sp.shape
    freqs = np.linspace(0.0, 1.0, n_bins)
    warped_freqs = np.clip(freqs / formant_shift, 0.0, 1.0)
    out = np.empty_like(sp)
    for i in range(n_frames):
        out[i] = np.interp(warped_freqs, freqs, sp[i])
    return out


def resample_2d(mat: np.ndarray, new_len: int) -> np.ndarray:
    if new_len <= 0:
        return np.zeros((0, mat.shape[1]), dtype=mat.dtype)
    if len(mat) == 0:
        return np.zeros((new_len, mat.shape[1]), dtype=mat.dtype)
    if len(mat) == 1:
        return np.repeat(mat, new_len, axis=0)
    old_x = np.linspace(0.0, 1.0, len(mat))
    new_x = np.linspace(0.0, 1.0, new_len)
    f = interp1d(old_x, mat, axis=0, kind="linear", fill_value="extrapolate")
    return f(new_x)


def resample_1d(arr: np.ndarray, new_len: int) -> np.ndarray:
    if new_len <= 0:
        return np.zeros((0,), dtype=arr.dtype)
    if len(arr) == 0:
        return np.zeros((new_len,), dtype=arr.dtype)
    if len(arr) == 1:
        return np.repeat(arr, new_len)
    old_x = np.linspace(0.0, 1.0, len(arr))
    new_x = np.linspace(0.0, 1.0, new_len)
    return np.interp(new_x, old_x, arr)


def synthesize_sung_note(
    syllable: str,
    f0_src: np.ndarray,
    sp_src: np.ndarray,
    ap_src: np.ndarray,
    target_midi: float,
    prev_midi: float | None,
    dur_sec: float,
    is_harmony: bool = False,
) -> np.ndarray:
    """
    Re-synthesize a single Korean syllable onto an exact musical note & duration:
      - Keeps initial consonant attack natural
      - Stretches only the voiced vowel nucleus to match note duration
      - Preserves Korean batchim coda cleanly
      - Applies BOL4-style expressive F0 curve (scoop/portamento + delayed vibrato)
      - Adds subtle breathy airiness & youthful formant brightening
    """
    n_src = len(f0_src)
    target_frames = max(14, int(round(dur_sec * 1000.0 / FRAME_PERIOD_MS)))

    voiced_idx = np.where(f0_src > 0)[0]
    if len(voiced_idx) >= 4:
        v_start = int(voiced_idx[0])
        v_end = int(voiced_idx[-1]) + 1
    else:
        v_start = min(4, n_src // 4)
        v_end = max(v_start + 2, int(n_src * 0.85))

    # Split into consonant onset, vowel nucleus, and optional batchim coda
    onset_frames = min(v_start + 2, max(2, n_src // 3))
    coda_len_src = min(10, max(0, n_src - v_end + 3)) if has_korean_batchim(syllable) else min(4, max(0, n_src - v_end))
    coda_start = max(onset_frames + 2, n_src - coda_len_src)

    # Target frame allocation (keep consonant crisp, stretch vowel nucleus)
    t_onset = min(onset_frames, max(2, int(target_frames * 0.28)))
    t_coda = min(coda_len_src, max(0, int(target_frames * 0.16)))
    t_vowel = max(4, target_frames - t_onset - t_coda)

    # Stretch spectral envelope & aperiodicity piecewise
    sp_parts = [
        resample_2d(sp_src[:onset_frames], t_onset),
        resample_2d(sp_src[onset_frames:coda_start], t_vowel),
    ]
    ap_parts = [
        resample_2d(ap_src[:onset_frames], t_onset),
        resample_2d(ap_src[onset_frames:coda_start], t_vowel),
    ]
    voiced_mask_parts = [
        resample_1d((f0_src[:onset_frames] > 0).astype(np.float64), t_onset),
        np.ones(t_vowel, dtype=np.float64),
    ]
    if t_coda > 0:
        sp_parts.append(resample_2d(sp_src[coda_start:], t_coda))
        ap_parts.append(resample_2d(ap_src[coda_start:], t_coda))
        voiced_mask_parts.append(resample_1d((f0_src[coda_start:] > 0).astype(np.float64), t_coda))

    sp_new = np.vstack(sp_parts)
    ap_new = np.clip(np.vstack(ap_parts), 0.0, 1.0)
    voiced_mask = np.concatenate(voiced_mask_parts)

    # Subtle BOL4 formant brightening + high-frequency breathy airiness
    formant_shift = 1.045 if is_harmony else 1.028
    sp_new = warp_spectral_envelope(sp_new, formant_shift)
    n_bins = sp_new.shape[1]
    air_start_bin = int(n_bins * (3800.0 / (SAMPLE_RATE / 2.0)))
    air_boost = 0.08 if is_harmony else 0.055
    ap_new[:, air_start_bin:] = np.clip(ap_new[:, air_start_bin:] + air_boost, 0.0, 0.98)

    # Build expressive BOL4 F0 pitch contour
    target_hz = midi_to_hz(target_midi)
    f0_new = np.zeros(target_frames, dtype=np.float64)
    times_sec = np.arange(target_frames) * (FRAME_PERIOD_MS / 1000.0)

    # Pitch scoop or legato portamento at onset
    if prev_midi is not None:
        start_midi = prev_midi + (target_midi - prev_midi) * 0.45
        glide_sec = 0.055
    else:
        start_midi = target_midi - 0.95  # Gentle upward scoop
        glide_sec = 0.048

    for i in range(target_frames):
        if voiced_mask[i] < 0.35:
            f0_new[i] = 0.0
            continue
        t_s = times_sec[i]
        # Smooth glide into target note
        if t_s < glide_sec:
            alpha = 0.5 - 0.5 * math.cos(math.pi * (t_s / glide_sec))
            cur_midi = start_midi + (target_midi - start_midi) * alpha
        else:
            cur_midi = target_midi

        # Delayed gentle vibrato on sustained notes (> 220ms)
        if dur_sec >= 0.32 and t_s > 0.18:
            vib_env = min(1.0, (t_s - 0.18) / 0.16)
            vib_semitones = 0.16 * vib_env * math.sin(2.0 * math.pi * 5.3 * (t_s - 0.18))
            cur_midi += vib_semitones

        f0_new[i] = midi_to_hz(cur_midi)

    # Synthesize waveform with WORLD vocoder
    y = pw.synthesize(f0_new, sp_new, ap_new, SAMPLE_RATE, frame_period=FRAME_PERIOD_MS)

    # Smooth note envelope (tiny fade-in + natural release)
    fade_in = min(int(0.008 * SAMPLE_RATE), len(y) // 4)
    fade_out = min(int(0.028 * SAMPLE_RATE), len(y) // 3)
    if fade_in > 1:
        y[:fade_in] *= np.linspace(0.0, 1.0, fade_in)
    if fade_out > 1:
        y[-fade_out:] *= np.linspace(1.0, 0.0, fade_out)

    return y.astype(np.float32)


def get_vocal_fx(role: str) -> Pedalboard:
    if role == "lead_vocal":
        return Pedalboard([
            HighpassFilter(cutoff_frequency_hz=100.0),
            PeakFilter(cutoff_frequency_hz=320.0, gain_db=-2.0, q=1.2),   # Clean low-mid
            PeakFilter(cutoff_frequency_hz=3200.0, gain_db=3.0, q=1.0),   # Vocal presence
            HighShelfFilter(cutoff_frequency_hz=9000.0, gain_db=2.8),     # Silky BOL4 air
            Compressor(threshold_db=-18.0, ratio=3.5, attack_ms=8.0, release_ms=75.0),
            Delay(delay_seconds=0.268, feedback=0.14, mix=0.09),          # Subtle 8th-note slap/space
            Reverb(room_size=0.45, damping=0.50, wet_level=0.22, dry_level=0.92, width=0.90),
            Limiter(threshold_db=-1.0),
        ])
    # Harmony vocal: wider, softer, lush double-tracked studio feel
    return Pedalboard([
        HighpassFilter(cutoff_frequency_hz=140.0),
        PeakFilter(cutoff_frequency_hz=2800.0, gain_db=1.5, q=0.9),
        HighShelfFilter(cutoff_frequency_hz=8500.0, gain_db=3.2),
        Chorus(rate_hz=1.1, depth=0.30, mix=0.38),
        Compressor(threshold_db=-20.0, ratio=3.5, attack_ms=10.0, release_ms=90.0),
        Reverb(room_size=0.58, damping=0.45, wet_level=0.34, dry_level=0.80, width=1.0),
        Limiter(threshold_db=-1.0),
    ])


def render_vocal_role(role: str, score_path: Path, out_wav: Path, cache_dir: Path):
    score = json.loads(score_path.read_text(encoding="utf-8"))
    notes = score["lead_notes"] if role == "lead_vocal" else score["harmony_notes"]
    total_dur = float(score["total_duration_sec"])
    is_harmony = role == "harmony_vocal"

    print(f"[{role}] Preparing {len(notes)} Korean vocal notes...")
    syl_map = asyncio.run(prepare_all_syllables([x["syllable"] for x in notes], cache_dir))

    # Analyze each unique syllable once with WORLD vocoder
    analyzed = {}
    for syl, path in syl_map.items():
        analyzed[syl] = analyze_syllable(path)
    print(f"[{role}] Analyzed {len(analyzed)} unique Korean syllables with WORLD Vocoder")

    total_samples = int(round(total_dur * SAMPLE_RATE))
    mono = np.zeros(total_samples, dtype=np.float32)

    prev_end_sec = -10.0
    prev_midi = None
    for idx, item in enumerate(notes):
        syl = item["syllable"]
        start_sec = float(item["start_sec"])
        dur_sec = float(item["dur_sec"])
        midi_val = float(item["midi"])

        # Legato portamento if immediately following previous syllable
        use_prev = prev_midi if (start_sec - prev_end_sec) < 0.08 else None
        f0_s, sp_s, ap_s = analyzed[syl]

        # Slight extra tail for smooth legato crossfading
        render_dur = dur_sec + 0.025
        y = synthesize_sung_note(syl, f0_s, sp_s, ap_s, midi_val, use_prev, render_dur, is_harmony=is_harmony)

        start_sample = int(round(start_sec * SAMPLE_RATE))
        end_sample = min(total_samples, start_sample + len(y))
        if start_sample < total_samples and end_sample > start_sample:
            mono[start_sample:end_sample] += y[: end_sample - start_sample]

        prev_end_sec = start_sec + dur_sec
        prev_midi = midi_val

    # Gentle high-pass cleanup
    b, a = butter(2, 85.0 / (SAMPLE_RATE / 2.0), btype="high")
    mono = filtfilt(b, a, mono).astype(np.float32)

    # Create stereo track (for harmony, add subtle L/R Haas doubling for wide chorus bloom)
    if is_harmony:
        delay_samp = int(0.011 * SAMPLE_RATE)
        left = mono.copy()
        right = np.roll(mono, delay_samp)
        right[:delay_samp] = 0.0
        stereo = np.stack([left, right], axis=-1)
    else:
        stereo = np.stack([mono, mono], axis=-1)

    # Apply Spotify Pedalboard studio vocal FX
    board = get_vocal_fx(role)
    processed = board(stereo.T, SAMPLE_RATE).T

    # Peak normalize to -2.5 dBFS
    peak = float(np.max(np.abs(processed)))
    if peak > 1e-6:
        processed = processed * (0.7498 / peak)

    out_wav.parent.mkdir(parents=True, exist_ok=True)
    sf.write(str(out_wav), processed, SAMPLE_RATE, subtype="PCM_24")
    print(f"[{role}] Saved vocal stem -> {out_wav} ({len(processed)/SAMPLE_RATE:.2f}s)")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--role", choices=["lead_vocal", "harmony_vocal"], required=True)
    parser.add_argument("--score", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--cache-dir", default="build/tts_cache")
    args = parser.parse_args()
    render_vocal_role(args.role, Path(args.score), Path(args.out), Path(args.cache_dir))


if __name__ == "__main__":
    main()
