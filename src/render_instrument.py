"""
Single-Stem Instrumental Renderer (runs concurrently in GitHub Actions matrix)
Pipeline: MIDI -> FluidSynth (44.1kHz stereo WAV) -> Spotify Pedalboard Studio FX -> Normalized Stem WAV
"""

import argparse
import os
import subprocess
from pathlib import Path
import numpy as np
import soundfile as sf
from pedalboard import (
    Chorus,
    Compressor,
    Gain,
    HighShelfFilter,
    HighpassFilter,
    Limiter,
    LowShelfFilter,
    LowpassFilter,
    PeakFilter,
    Pedalboard,
    Reverb,
)

SAMPLE_RATE = 44100


def find_soundfont() -> str:
    candidates = [
        os.environ.get("SOUNDFONT_PATH", ""),
        "/usr/share/sounds/sf2/FluidR3_GM.sf2",
        "/usr/share/soundfonts/FluidR3_GM.sf2",
        "/usr/share/sounds/sf2/MuseScore_General.sf2",
        "/usr/share/sounds/sf2/default.sf2",
    ]
    for path in candidates:
        if path and Path(path).exists():
            return path
    raise FileNotFoundError(f"No SoundFont found in: {candidates}")


def get_fx_chain(stem_name: str) -> Pedalboard:
    """Instrument-specific studio mixing FX tailored for warm, bright BOL4 indie pop."""
    if stem_name == "acoustic_guitar":
        return Pedalboard([
            HighpassFilter(cutoff_frequency_hz=95.0),
            PeakFilter(cutoff_frequency_hz=260.0, gain_db=-2.0, q=1.2),   # Remove mud
            HighShelfFilter(cutoff_frequency_hz=5500.0, gain_db=3.0),      # Crisp string pick air
            Compressor(threshold_db=-18.0, ratio=3.0, attack_ms=12.0, release_ms=90.0),
            Reverb(room_size=0.35, damping=0.55, wet_level=0.18, dry_level=0.90, width=0.85),
            Limiter(threshold_db=-1.0),
        ])
    if stem_name == "electric_piano":
        return Pedalboard([
            HighpassFilter(cutoff_frequency_hz=120.0),
            LowShelfFilter(cutoff_frequency_hz=300.0, gain_db=-1.5),
            PeakFilter(cutoff_frequency_hz=1800.0, gain_db=1.5, q=0.9),
            Chorus(rate_hz=0.8, depth=0.22, mix=0.25),
            Compressor(threshold_db=-20.0, ratio=2.5, attack_ms=20.0, release_ms=120.0),
            Reverb(room_size=0.48, damping=0.60, wet_level=0.26, dry_level=0.85, width=0.95),
            Limiter(threshold_db=-1.0),
        ])
    if stem_name == "indie_bass":
        return Pedalboard([
            HighpassFilter(cutoff_frequency_hz=38.0),
            LowShelfFilter(cutoff_frequency_hz=95.0, gain_db=2.5),
            PeakFilter(cutoff_frequency_hz=750.0, gain_db=1.8, q=1.1),     # Finger pluck definition
            LowpassFilter(cutoff_frequency_hz=4500.0),
            Compressor(threshold_db=-16.0, ratio=4.0, attack_ms=10.0, release_ms=80.0),
            Limiter(threshold_db=-1.0),
        ])
    if stem_name == "indie_drums":
        return Pedalboard([
            HighpassFilter(cutoff_frequency_hz=35.0),
            LowShelfFilter(cutoff_frequency_hz=85.0, gain_db=2.0),
            HighShelfFilter(cutoff_frequency_hz=8000.0, gain_db=2.0),      # Tambourine & shaker shimmer
            Compressor(threshold_db=-14.0, ratio=3.2, attack_ms=8.0, release_ms=70.0),
            Reverb(room_size=0.25, damping=0.65, wet_level=0.10, dry_level=0.95, width=0.75),
            Limiter(threshold_db=-1.0),
        ])
    if stem_name == "sparkle_strings":
        return Pedalboard([
            HighpassFilter(cutoff_frequency_hz=220.0),
            HighShelfFilter(cutoff_frequency_hz=4500.0, gain_db=2.5),
            Chorus(rate_hz=0.6, depth=0.18, mix=0.20),
            Reverb(room_size=0.62, damping=0.45, wet_level=0.35, dry_level=0.80, width=1.0),
            Limiter(threshold_db=-1.0),
        ])
    return Pedalboard([Gain(gain_db=0.0)])


def render_stem(stem_name: str, midi_path: Path, out_wav: Path, target_duration_sec: float):
    sf2 = find_soundfont()
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    raw_wav = out_wav.with_suffix(".raw.wav")
    cmd = [
        "fluidsynth",
        "-ni",
        "-g", "1.0",
        "-r", str(SAMPLE_RATE),
        "-o", "synth.reverb.active=0",
        "-o", "synth.chorus.active=0",
        "-F", str(raw_wav),
        sf2,
        str(midi_path),
    ]
    print(f"[{stem_name}] Rendering with FluidSynth ({sf2})...")
    subprocess.run(cmd, check=True)

    audio, sr = sf.read(str(raw_wav), dtype="float32")
    if audio.ndim == 1:
        audio = np.stack([audio, audio], axis=-1)

    # Pad or trim to exact song length for sample-accurate multi-stem mixing
    target_samples = int(round(target_duration_sec * sr))
    if len(audio) < target_samples:
        pad = np.zeros((target_samples - len(audio), 2), dtype=np.float32)
        audio = np.vstack([audio, pad])
    else:
        audio = audio[:target_samples]

    # Apply studio FX chain via Spotify Pedalboard (expects channels x samples)
    board = get_fx_chain(stem_name)
    processed = board(audio.T, sr).T

    # Gentle peak normalize to -3 dBFS so mixer has clean headroom
    peak = float(np.max(np.abs(processed)))
    if peak > 1e-6:
        processed = processed * (0.7079 / peak)

    out_wav.parent.mkdir(parents=True, exist_ok=True)
    sf.write(str(out_wav), processed, sr, subtype="PCM_24")
    if raw_wav.exists():
        raw_wav.unlink()
    print(f"[{stem_name}] Saved studio stem -> {out_wav} ({len(processed)/sr:.2f}s)")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--stem", required=True)
    parser.add_argument("--midi", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--duration", type=float, default=149.214)
    args = parser.parse_args()
    render_stem(args.stem, Path(args.midi), Path(args.out), args.duration)


if __name__ == "__main__":
    main()
