"""
7-Stem Studio Mixer & Mastering Engine
Combines all 7 concurrently rendered stems:
  1. acoustic_guitar
  2. electric_piano
  3. indie_bass
  4. indie_drums
  5. sparkle_strings
  6. lead_vocal
  7. harmony_vocal

Outputs:
  - full_mix.wav & full_mix.mp3 (320kbps, mastered to -14 LUFS)
  - instrumental.wav & instrumental.mp3 (karaoke / pure arrangement)
  - acapella.wav & acapella.mp3 (lead + harmony vocals)
"""

import argparse
import subprocess
from pathlib import Path
import numpy as np
import soundfile as sf
from pedalboard import (
    Compressor,
    HighShelfFilter,
    HighpassFilter,
    Limiter,
    LowShelfFilter,
    Pedalboard,
)

SAMPLE_RATE = 44100

# Studio mix balance: (gain_db, pan [-1.0 Left .. +1.0 Right])
MIX_SETTINGS = {
    "acoustic_guitar": (-4.5, -0.22),
    "electric_piano":  (-9.5,  0.26),
    "indie_bass":      (-6.0,  0.00),
    "indie_drums":     (-5.5,  0.00),
    "sparkle_strings": (-10.5, 0.30),
    "lead_vocal":      (-0.5,  0.00),
    "harmony_vocal":   (-6.5,  0.00),
}


def db_to_lin(db: float) -> float:
    return 10.0 ** (db / 20.0)


def apply_pan(stereo: np.ndarray, pan: float) -> np.ndarray:
    """Constant-power stereo balance adjustment."""
    angle = (pan + 1.0) * (np.pi / 4.0)
    l_gain = np.cos(angle) * np.sqrt(2.0)
    r_gain = np.sin(angle) * np.sqrt(2.0)
    out = stereo.copy()
    out[:, 0] *= l_gain
    out[:, 1] *= r_gain
    return out


def load_stem(path: Path, target_len: int | None = None) -> np.ndarray:
    audio, sr = sf.read(str(path), dtype="float32")
    if sr != SAMPLE_RATE:
        raise ValueError(f"Expected {SAMPLE_RATE}Hz, got {sr}Hz in {path}")
    if audio.ndim == 1:
        audio = np.stack([audio, audio], axis=-1)
    if target_len is not None:
        if len(audio) < target_len:
            audio = np.vstack([audio, np.zeros((target_len - len(audio), 2), dtype=np.float32)])
        else:
            audio = audio[:target_len]
    return audio


def master_bus(audio: np.ndarray) -> np.ndarray:
    """Gentle warm indie-pop mastering chain."""
    board = Pedalboard([
        HighpassFilter(cutoff_frequency_hz=30.0),
        LowShelfFilter(cutoff_frequency_hz=110.0, gain_db=1.2),
        HighShelfFilter(cutoff_frequency_hz=10000.0, gain_db=1.5),
        Compressor(threshold_db=-12.0, ratio=2.0, attack_ms=25.0, release_ms=140.0),
        Limiter(threshold_db=-0.8),
    ])
    mastered = board(audio.T, SAMPLE_RATE).T

    # Smooth 2.5s fade-out at the very end for clean silence
    fade_len = min(int(2.2 * SAMPLE_RATE), len(mastered) // 8)
    mastered[-fade_len:, 0] *= np.linspace(1.0, 0.0, fade_len)
    mastered[-fade_len:, 1] *= np.linspace(1.0, 0.0, fade_len)
    return mastered


def save_wav_and_mp3(audio: np.ndarray, out_base: Path, title: str):
    raw_wav = out_base.with_suffix(".pre.wav")
    final_wav = out_base.with_suffix(".wav")
    final_mp3 = out_base.with_suffix(".mp3")

    sf.write(str(raw_wav), audio, SAMPLE_RATE, subtype="PCM_24")

    # Loudness-normalize to -14 LUFS (Spotify / Apple Music streaming standard) via ffmpeg loudnorm
    subprocess.run(
        [
            "ffmpeg", "-y", "-loglevel", "error",
            "-i", str(raw_wav),
            "-af", "loudnorm=I=-14:TP=-1.0:LRA=9",
            "-ar", str(SAMPLE_RATE),
            str(final_wav),
        ],
        check=True,
    )
    subprocess.run(
        [
            "ffmpeg", "-y", "-loglevel", "error",
            "-i", str(final_wav),
            "-b:a", "320k",
            "-metadata", f"title={title}",
            "-metadata", "artist=Antigravity (BOL4 Style Original)",
            "-metadata", "album=어제의 너에게 안녕 (Goodbye to Yesterday's You)",
            "-metadata", "genre=Korean Indie Pop",
            str(final_mp3),
        ],
        check=True,
    )
    if raw_wav.exists():
        raw_wav.unlink()
    print(f"Exported {final_wav.name} & {final_mp3.name}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--stems-dir", required=True)
    parser.add_argument("--out-dir", required=True)
    args = parser.parse_args()

    stems_dir = Path(args.stems_dir)
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    # Determine canonical length from lead_vocal or acoustic_guitar
    ref = load_stem(stems_dir / "acoustic_guitar.wav")
    target_len = len(ref)

    inst_mix = np.zeros((target_len, 2), dtype=np.float32)
    vocal_mix = np.zeros((target_len, 2), dtype=np.float32)

    for stem_name, (gain_db, pan) in MIX_SETTINGS.items():
        stem_path = stems_dir / f"{stem_name}.wav"
        if not stem_path.exists():
            raise FileNotFoundError(f"Missing rendered stem: {stem_path}")
        audio = load_stem(stem_path, target_len)
        audio = apply_pan(audio * db_to_lin(gain_db), pan)
        if "vocal" in stem_name:
            vocal_mix += audio
        else:
            inst_mix += audio

    # Subtle vocal-presence ducking on instrumental bus (-1.5 dB when vocal sings)
    vocal_env = np.mean(np.abs(vocal_mix), axis=1)
    # Smooth envelope with 100ms moving average
    win = int(0.10 * SAMPLE_RATE)
    kernel = np.ones(win, dtype=np.float32) / win
    smooth_env = np.convolve(vocal_env, kernel, mode="same")
    duck_factor = np.clip(1.0 - 0.16 * np.clip(smooth_env * 8.0, 0.0, 1.0), 0.84, 1.0)
    ducked_inst = inst_mix * duck_factor[:, None]

    full_mix = master_bus(ducked_inst + vocal_mix)
    inst_master = master_bus(inst_mix)
    acapella_master = master_bus(vocal_mix)

    save_wav_and_mp3(full_mix, out_dir / "bol4_goodbye_to_yesterdays_you_full", "어제의 너에게 안녕 (Goodbye to Yesterday's You)")
    save_wav_and_mp3(inst_master, out_dir / "bol4_goodbye_to_yesterdays_you_instrumental", "어제의 너에게 안녕 (Instrumental)")
    save_wav_and_mp3(acapella_master, out_dir / "bol4_goodbye_to_yesterdays_you_acapella", "어제의 너에게 안녕 (Acapella)")
    print(f"All mastered tracks exported to {out_dir}")


if __name__ == "__main__":
    main()
