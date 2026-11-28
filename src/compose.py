"""
Multi-track BOL4 (볼빨간사춘기) Indie Folk-Pop Composer & Arranger
Generates:
  - 5 separate instrumental MIDI tracks (for parallel cloud rendering)
  - 1 combined full-band MIDI (with vocal guide track for DAW inspection)
  - vocal_score.json (exact note-by-note Korean syllable timing & pitch for lead + harmony)
  - lyrics.lrc (time-synced bilingual Korean/Chinese lyrics)
"""

import json
import os
import random
from pathlib import Path
import mido
from mido import Message, MetaMessage, MidiFile, MidiTrack

from song_data import (
    BPM,
    BEATS_PER_BAR,
    CHORD_PROGRESSION,
    SEC_PER_BAR,
    SEC_PER_BEAT,
    TOTAL_BARS,
    VOCAL_PHRASES,
    n,
)

TICKS_PER_BEAT = 480
RNG = random.Random(20261128)  # Deterministic musical humanization

# Rich K-indie / BOL4 chord voicings (Guitar low-to-high, Rhodes mid register, Bass root)
CHORD_VOICINGS = {
    "Fmaj7":  {"guitar": ["F2", "C3", "F3", "A3", "C4", "E4"], "rhodes": ["F3", "A3", "C4", "E4", "G4"], "bass": "F2",  "fifth": "C3"},
    "Fmaj9":  {"guitar": ["F2", "C3", "G3", "A3", "C4", "E4"], "rhodes": ["F3", "A3", "C4", "E4", "G4"], "bass": "F2",  "fifth": "C3"},
    "F/A":    {"guitar": ["A2", "C3", "F3", "A3", "C4", "F4"], "rhodes": ["A3", "C4", "F4", "G4"],       "bass": "A2",  "fifth": "F2"},
    "Am7":    {"guitar": ["A2", "E3", "G3", "C4", "E4", "G4"], "rhodes": ["A3", "C4", "E4", "G4"],       "bass": "A2",  "fifth": "E2"},
    "Bbmaj7": {"guitar": ["Bb2", "F3", "A3", "D4", "F4"],      "rhodes": ["Bb3", "D4", "F4", "A4"],      "bass": "Bb2", "fifth": "F2"},
    "C7":     {"guitar": ["C3", "E3", "Bb3", "C4", "E4"],      "rhodes": ["Bb3", "C4", "E4", "G4"],      "bass": "C3",  "fifth": "G2"},
    "C7sus4": {"guitar": ["C3", "F3", "Bb3", "C4", "G4"],      "rhodes": ["Bb3", "C4", "F4", "G4"],      "bass": "C3",  "fifth": "G2"},
    "C/E":    {"guitar": ["E2", "C3", "E3", "G3", "C4", "E4"], "rhodes": ["E3", "G3", "C4", "D4"],       "bass": "E2",  "fifth": "C3"},
    "C/Bb":   {"guitar": ["Bb2", "C3", "E3", "G3", "C4"],      "rhodes": ["Bb3", "C4", "E4", "G4"],      "bass": "Bb2", "fifth": "G2"},
    "Dm7":    {"guitar": ["D3", "A3", "C4", "F4", "A4"],       "rhodes": ["D3", "F3", "A3", "C4", "E4"], "bass": "D3",  "fifth": "A2"},
    "Gm7":    {"guitar": ["G2", "D3", "F3", "Bb3", "D4", "F4"],"rhodes": ["G3", "Bb3", "D4", "F4"],      "bass": "G2",  "fifth": "D3"},
}


def section_of(bar: int) -> str:
    if bar < 4:
        return "intro"
    if bar < 12:
        return "verse1"
    if bar < 16:
        return "prechorus1"
    if bar < 24:
        return "chorus1"
    if bar < 28:
        return "interlude"
    if bar < 36:
        return "verse2"
    if bar < 40:
        return "prechorus2"
    if bar < 48:
        return "chorus2"
    if bar < 56:
        return "bridge"
    if bar < 64:
        return "final_chorus"
    return "outro"


def bar_chords(bar: int):
    """Return list of (start_beat, dur_beats, chord_name) within a bar."""
    entry = CHORD_PROGRESSION[bar]
    if isinstance(entry, tuple):
        return [(0.0, 2.0, entry[0]), (2.0, 2.0, entry[1])]
    return [(0.0, 4.0, entry)]


class EventBuilder:
    """Collects (tick, note, velocity, dur_ticks, channel) and converts to MidiTrack."""

    def __init__(self, name: str, program: int = 0, channel: int = 0, volume: int = 100, pan: int = 64):
        self.name = name
        self.program = program
        self.channel = channel
        self.volume = volume
        self.pan = pan
        self.notes = []  # (start_tick, dur_ticks, pitch, vel)

    def add(self, beat: float, dur_beats: float, pitch: int, vel: int, humanize_ticks: int = 6):
        start_tick = max(0, int(round(beat * TICKS_PER_BEAT)) + RNG.randint(-humanize_ticks, humanize_ticks))
        dur_tick = max(20, int(round(dur_beats * TICKS_PER_BEAT)))
        vel_h = max(20, min(127, vel + RNG.randint(-4, 4)))
        self.notes.append((start_tick, dur_tick, pitch, vel_h))

    def to_track(self) -> MidiTrack:
        track = MidiTrack()
        track.append(MetaMessage("track_name", name=self.name, time=0))
        track.append(MetaMessage("set_tempo", tempo=mido.bpm2tempo(BPM), time=0))
        if self.channel != 9:
            track.append(Message("program_change", program=self.program, channel=self.channel, time=0))
        track.append(Message("control_change", control=7, value=self.volume, channel=self.channel, time=0))
        track.append(Message("control_change", control=10, value=self.pan, channel=self.channel, time=0))

        raw_events = []
        for st, dur, pitch, vel in self.notes:
            raw_events.append((st, 1, Message("note_on", note=pitch, velocity=vel, channel=self.channel)))
            raw_events.append((st + dur, 0, Message("note_off", note=pitch, velocity=0, channel=self.channel)))

        raw_events.sort(key=lambda x: (x[0], x[1]))
        prev_tick = 0
        for tick, _, msg in raw_events:
            msg.time = max(0, tick - prev_tick)
            track.append(msg)
            prev_tick = tick
        track.append(MetaMessage("end_of_track", time=TICKS_PER_BEAT * 4))
        return track


def build_acoustic_guitar() -> EventBuilder:
    """Steel-string acoustic guitar: fingerpicking in verses/intro/bridge, bouncy BOL4 strumming in choruses."""
    eb = EventBuilder("Acoustic Guitar", program=25, channel=0, volume=112, pan=56)

    for bar in range(TOTAL_BARS):
        sec = section_of(bar)
        base_beat = bar * 4.0
        for c_off, c_dur, cname in bar_chords(bar):
            voicing = [n(p) for p in CHORD_VOICINGS[cname]["guitar"]]
            b0 = base_beat + c_off

            if sec in ("intro", "verse1", "outro") or (sec == "bridge" and bar < 52):
                # Delicate BOL4 fingerpicking arpeggio
                if sec == "outro" and bar == TOTAL_BARS - 1:
                    # Final warm rolled Fmaj9 chord
                    for idx, p in enumerate(voicing):
                        eb.add(b0 + idx * 0.06, 3.8 - idx * 0.06, p, 78 + idx * 3, humanize_ticks=2)
                    continue

                pattern = [0, 2, 3, 4, 2, 3, 4, 3] if c_dur == 4.0 else [0, 2, 3, 4]
                for step_i, v_idx in enumerate(pattern):
                    pitch = voicing[min(v_idx, len(voicing) - 1)]
                    vel = 82 if step_i % 4 == 0 else (72 if step_i % 2 == 0 else 64)
                    eb.add(b0 + step_i * 0.5, 0.9, pitch, vel, humanize_ticks=7)
                    # Gentle bass + treble pinch on downbeat
                    if step_i == 0 and len(voicing) >= 4:
                        eb.add(b0, 1.5, voicing[-1], 76, humanize_ticks=6)

            elif sec in ("verse2", "prechorus1", "prechorus2") or (sec == "bridge" and bar >= 52):
                # Rhythmic indie-pop pick-strum build
                steps = [0.0, 0.75, 1.5, 2.0, 2.5, 3.0, 3.5] if c_dur == 4.0 else [0.0, 0.75, 1.5]
                for s_i, st in enumerate(steps):
                    direction = 1 if s_i % 2 == 0 else -1
                    notes_to_play = voicing if direction == 1 else voicing[-4:]
                    if direction == -1:
                        notes_to_play = list(reversed(notes_to_play))
                    vel_base = 86 if st in (0.0, 2.0) else 72
                    if sec.startswith("prechorus") or sec == "bridge":
                        vel_base += 6
                    for idx, p in enumerate(notes_to_play):
                        strum_delay = idx * (0.025 if direction == 1 else 0.018)
                        eb.add(b0 + st + strum_delay, 0.45, p, vel_base - idx * 2, humanize_ticks=5)

            else:
                # Chorus / Interlude / Final Chorus: bright bouncy 16th-feel acoustic strumming
                # Classic K-indie pattern: D . D U . U D U
                strum_hits = [
                    (0.0,  1, 96, 0.7),
                    (1.0,  1, 88, 0.45),
                    (1.5, -1, 76, 0.45),
                    (2.5, -1, 80, 0.45),
                    (3.0,  1, 90, 0.45),
                    (3.5, -1, 78, 0.45),
                ] if c_dur == 4.0 else [
                    (0.0,  1, 94, 0.65),
                    (1.0,  1, 84, 0.45),
                    (1.5, -1, 76, 0.45),
                ]
                boost = 6 if sec == "final_chorus" else 0
                for st, direction, vel_base, dur in strum_hits:
                    notes_to_play = voicing if direction == 1 else list(reversed(voicing[-4:]))
                    for idx, p in enumerate(notes_to_play):
                        strum_delay = idx * (0.024 if direction == 1 else 0.016)
                        eb.add(b0 + st + strum_delay, dur, p, vel_base + boost - idx * 2, humanize_ticks=5)

    return eb


def build_electric_piano() -> EventBuilder:
    """Warm Rhodes Electric Piano (GM 4) providing lush 7th/9th cushions and gentle syncopation."""
    eb = EventBuilder("Electric Piano", program=4, channel=1, volume=92, pan=74)

    for bar in range(TOTAL_BARS):
        sec = section_of(bar)
        base_beat = bar * 4.0
        for c_off, c_dur, cname in bar_chords(bar):
            voicing = [n(p) for p in CHORD_VOICINGS[cname]["rhodes"]]
            b0 = base_beat + c_off

            if sec == "intro":
                if bar >= 2:
                    for idx, p in enumerate(voicing):
                        eb.add(b0 + idx * 0.03, c_dur - 0.15, p, 62, humanize_ticks=4)
            elif sec in ("verse1", "verse2", "outro"):
                # Warm sustained chord with soft beat-2.5 echo
                for idx, p in enumerate(voicing):
                    eb.add(b0 + idx * 0.025, min(2.2, c_dur - 0.1), p, 66, humanize_ticks=5)
                if c_dur == 4.0 and bar < TOTAL_BARS - 1:
                    for p in voicing[1:]:
                        eb.add(b0 + 2.5, 1.2, p, 56, humanize_ticks=6)
            elif sec in ("prechorus1", "prechorus2", "bridge"):
                # Lush emotive block chords
                for idx, p in enumerate(voicing):
                    eb.add(b0 + idx * 0.02, c_dur - 0.1, p, 78, humanize_ticks=4)
            else:
                # Chorus / Interlude: bouncy off-beat Rhodes comping
                hits = [(0.0, 1.4, 80), (1.5, 0.9, 68), (2.5, 1.3, 76)] if c_dur == 4.0 else [(0.0, 1.8, 80)]
                for st, dur, vel in hits:
                    for idx, p in enumerate(voicing):
                        eb.add(b0 + st + idx * 0.015, dur, p, vel, humanize_ticks=5)

    return eb


def build_indie_bass() -> EventBuilder:
    """Bouncy fingered electric bass (GM 33) driving the moving-forward indie groove."""
    eb = EventBuilder("Indie Bass", program=33, channel=2, volume=106, pan=64)

    for bar in range(TOTAL_BARS):
        sec = section_of(bar)
        base_beat = bar * 4.0

        # Bass rests in Intro and first half of Verse 1 for intimacy
        if sec == "intro" or (sec == "verse1" and bar < 8):
            continue
        if sec == "outro" and bar == TOTAL_BARS - 1:
            root = n(CHORD_VOICINGS["Fmaj9"]["bass"])
            eb.add(base_beat, 3.6, root, 78, humanize_ticks=3)
            continue

        for c_off, c_dur, cname in bar_chords(bar):
            root = n(CHORD_VOICINGS[cname]["bass"])
            fifth = n(CHORD_VOICINGS[cname]["fifth"])
            b0 = base_beat + c_off

            if sec in ("verse1", "bridge", "outro") and bar < 52:
                # Warm held bass notes
                eb.add(b0, c_dur - 0.15, root, 82, humanize_ticks=5)
            elif sec in ("prechorus1", "prechorus2") or (sec == "bridge" and bar >= 52):
                # Driving 8th-note push into chorus
                steps = [0.0, 1.0, 2.0, 2.5, 3.0, 3.5] if c_dur == 4.0 else [0.0, 1.0, 1.5]
                for i, st in enumerate(steps):
                    pitch = fifth if i == len(steps) - 1 else root
                    eb.add(b0 + st, 0.45, pitch, 86 + (4 if i % 2 == 0 else 0), humanize_ticks=4)
            else:
                # Bouncy K-indie pop syncopated bass (Verse 2, Choruses, Interlude)
                if c_dur == 4.0:
                    eb.add(b0 + 0.0,  0.9,  root,  96, humanize_ticks=4)
                    eb.add(b0 + 1.5,  0.45, root,  84, humanize_ticks=5)
                    eb.add(b0 + 2.0,  0.85, fifth, 88, humanize_ticks=4)
                    eb.add(b0 + 3.0,  0.45, root + 12 if root < 45 else root, 86, humanize_ticks=5)
                    eb.add(b0 + 3.5,  0.45, fifth, 82, humanize_ticks=5)
                else:
                    eb.add(b0 + 0.0, 0.9, root, 94, humanize_ticks=4)
                    eb.add(b0 + 1.0, 0.85, fifth, 86, humanize_ticks=4)

    return eb


def build_indie_drums() -> EventBuilder:
    """Acoustic indie pop drum kit (Channel 9): rimshot + shaker in verses, snare + tambourine in choruses."""
    eb = EventBuilder("Indie Drums", program=0, channel=9, volume=104, pan=64)
    KICK = 36
    RIM = 37
    SNARE = 38
    CHH = 42
    OHH = 46
    TOM_MID = 47
    TOM_LOW = 45
    CRASH = 49
    RIDE = 51
    TAMB = 54
    SHAKER = 82

    for bar in range(TOTAL_BARS):
        sec = section_of(bar)
        b0 = bar * 4.0

        if sec == "intro":
            # Soft shaker pulse
            for i in range(8):
                eb.add(b0 + i * 0.5, 0.2, SHAKER, 52 if i % 2 == 0 else 38, humanize_ticks=6)
            if bar == 3:
                eb.add(b0 + 3.5, 0.25, RIM, 68, humanize_ticks=4)

        elif sec == "verse1":
            # Intimate rimshot + soft kick + shaker
            eb.add(b0 + 0.0, 0.3, KICK, 78, humanize_ticks=4)
            eb.add(b0 + 1.0, 0.25, RIM, 74, humanize_ticks=4)
            eb.add(b0 + 2.5, 0.3, KICK, 70, humanize_ticks=5)
            eb.add(b0 + 3.0, 0.25, RIM, 76, humanize_ticks=4)
            for i in range(8):
                eb.add(b0 + i * 0.5, 0.2, SHAKER, 54 if i % 2 == 0 else 40, humanize_ticks=6)
                if bar >= 8:
                    eb.add(b0 + i * 0.5, 0.2, CHH, 50 if i % 2 == 0 else 38, humanize_ticks=5)

        elif sec in ("prechorus1", "prechorus2"):
            eb.add(b0 + 0.0, 0.3, KICK, 86, humanize_ticks=4)
            eb.add(b0 + 1.0, 0.25, SNARE, 82, humanize_ticks=4)
            eb.add(b0 + 2.0, 0.3, KICK, 84, humanize_ticks=4)
            eb.add(b0 + 3.0, 0.25, SNARE, 86, humanize_ticks=4)
            for i in range(8):
                eb.add(b0 + i * 0.5, 0.2, CHH, 62 if i % 2 == 0 else 46, humanize_ticks=5)
            # Snare/tom fill on last bar before Chorus
            if bar in (15, 39):
                eb.add(b0 + 3.0, 0.2, SNARE, 92, humanize_ticks=3)
                eb.add(b0 + 3.25, 0.2, SNARE, 84, humanize_ticks=3)
                eb.add(b0 + 3.5, 0.2, TOM_MID, 90, humanize_ticks=3)
                eb.add(b0 + 3.75, 0.2, TOM_LOW, 94, humanize_ticks=3)

        elif sec in ("chorus1", "chorus2", "final_chorus", "interlude"):
            is_final = sec == "final_chorus"
            boost = 7 if is_final else 0
            # Crash on section downbeats
            if bar in (16, 20, 24, 40, 44, 56, 60):
                eb.add(b0 + 0.0, 0.8, CRASH, 88 + boost, humanize_ticks=3)
            # Bouncy indie pop kick-snare groove
            eb.add(b0 + 0.0, 0.3, KICK, 96 + boost, humanize_ticks=3)
            eb.add(b0 + 1.0, 0.25, SNARE, 92 + boost, humanize_ticks=3)
            eb.add(b0 + 1.75, 0.25, KICK, 78 + boost, humanize_ticks=4)
            eb.add(b0 + 2.5, 0.3, KICK, 90 + boost, humanize_ticks=4)
            eb.add(b0 + 3.0, 0.25, SNARE, 94 + boost, humanize_ticks=3)
            for i in range(8):
                hat = OHH if i == 7 else CHH
                eb.add(b0 + i * 0.5, 0.22, hat, 68 + boost if i % 2 == 0 else 52 + boost, humanize_ticks=4)
                # Signature BOL4 bright tambourine on off-beats & 8ths
                if sec != "interlude":
                    eb.add(b0 + i * 0.5, 0.2, TAMB, 66 + boost if i in (2, 6) else 46, humanize_ticks=5)

        elif sec == "verse2":
            # Tighter groovy Verse 2 drums
            eb.add(b0 + 0.0, 0.3, KICK, 88, humanize_ticks=4)
            eb.add(b0 + 1.0, 0.25, SNARE, 80, humanize_ticks=4)
            eb.add(b0 + 2.5, 0.3, KICK, 84, humanize_ticks=4)
            eb.add(b0 + 3.0, 0.25, SNARE, 84, humanize_ticks=4)
            for i in range(8):
                eb.add(b0 + i * 0.5, 0.2, CHH, 60 if i % 2 == 0 else 44, humanize_ticks=5)
                eb.add(b0 + i * 0.5, 0.2, SHAKER, 50 if i % 2 == 0 else 36, humanize_ticks=6)

        elif sec == "bridge":
            if bar < 52:
                # Emotional breakdown: soft kick + gentle ride cymbal
                eb.add(b0 + 0.0, 0.3, KICK, 72, humanize_ticks=4)
                for i in range(4):
                    eb.add(b0 + i * 1.0, 0.4, RIDE, 56 if i % 2 == 0 else 46, humanize_ticks=5)
            else:
                # Building intensity toward Final Chorus
                eb.add(b0 + 0.0, 0.3, KICK, 88, humanize_ticks=4)
                eb.add(b0 + 1.0, 0.25, SNARE, 86, humanize_ticks=4)
                eb.add(b0 + 2.0, 0.3, KICK, 90, humanize_ticks=4)
                eb.add(b0 + 3.0, 0.25, SNARE, 90, humanize_ticks=4)
                for i in range(8):
                    eb.add(b0 + i * 0.5, 0.25, RIDE, 64, humanize_ticks=4)
                if bar == 55:
                    # Big emotional fill into Final Chorus
                    for step in range(8):
                        eb.add(b0 + 2.0 + step * 0.25, 0.2, SNARE if step < 6 else TOM_LOW, 74 + step * 5, humanize_ticks=2)

        elif sec == "outro":
            if bar < 66:
                eb.add(b0 + 0.0, 0.3, KICK, 70, humanize_ticks=4)
                eb.add(b0 + 2.0, 0.25, RIM, 62, humanize_ticks=4)
                for i in range(8):
                    eb.add(b0 + i * 0.5, 0.2, SHAKER, 44 if i % 2 == 0 else 32, humanize_ticks=6)

    return eb


def build_sparkle_and_strings() -> tuple[EventBuilder, EventBuilder]:
    """Glockenspiel (GM 9) sweet BOL4 chime hooks + Warm Strings Pad (GM 49) in Bridge/Final Chorus."""
    glock = EventBuilder("Glockenspiel", program=9, channel=3, volume=86, pan=84)
    strings = EventBuilder("Warm Strings", program=49, channel=4, volume=76, pan=44)

    # Signature 4-bar BOL4-style crystalline Glockenspiel motif for Intro & Interlude
    hook_motif = [
        # bar +0 (Fmaj7)
        (0.0, 0.5, "C6"), (0.5, 0.5, "A5"), (1.0, 0.75, "F5"), (2.0, 0.5, "G5"), (2.5, 1.0, "A5"),
        # bar +1 (Am7)
        (4.0, 0.5, "C6"), (4.5, 0.5, "E6"), (5.0, 0.75, "C6"), (6.0, 1.5, "A5"),
        # bar +2 (Bbmaj7)
        (8.0, 0.5, "D6"), (8.5, 0.5, "C6"), (9.0, 0.5, "Bb5"), (9.5, 0.5, "A5"), (10.0, 1.5, "G5"),
        # bar +3 (C7sus4 -> C7)
        (12.0, 0.5, "A5"), (12.5, 0.5, "Bb5"), (13.0, 0.75, "C6"), (14.0, 1.5, "G5"),
    ]
    for start_bar in (0, 24):
        for b_off, dur, pitch in hook_motif:
            glock.add(start_bar * 4.0 + b_off, dur, n(pitch), 76, humanize_ticks=4)

    # Subtle bell sparkles on Chorus downbeats and Outro
    for c_start in (16, 40, 56):
        sparkle = [
            (0.0, 0.5, "F6"), (0.5, 0.5, "C6"), (4.0, 0.5, "E6"), (4.5, 0.5, "C6"),
            (8.0, 0.5, "D6"), (8.5, 0.5, "A5"), (12.0, 0.5, "C6"), (12.5, 0.5, "A5"),
            (16.0, 0.5, "D6"), (16.5, 0.5, "Bb5"), (20.0, 0.5, "C6"), (20.5, 0.5, "A5"),
            (24.0, 0.5, "Bb5"), (24.5, 0.5, "G5"), (28.0, 0.5, "C6"), (29.0, 1.0, "G5"),
        ]
        for b_off, dur, pitch in sparkle:
            glock.add(c_start * 4.0 + b_off, dur, n(pitch), 66, humanize_ticks=4)

    # Outro crystalline goodbye chimes
    outro_glock = [
        (64 * 4.0 + 0.0, 0.75, "D6"), (64 * 4.0 + 1.0, 0.75, "C6"), (64 * 4.0 + 2.0, 1.5, "Bb5"),
        (65 * 4.0 + 0.0, 0.75, "C6"), (65 * 4.0 + 1.0, 0.75, "Bb5"), (65 * 4.0 + 2.0, 1.5, "G5"),
        (66 * 4.0 + 0.0, 1.0, "A5"),  (66 * 4.0 + 1.5, 1.0, "C6"),
        (67 * 4.0 + 0.0, 3.5, "F6"),
    ]
    for beat, dur, pitch in outro_glock:
        glock.add(beat, dur, n(pitch), 70, humanize_ticks=3)

    # Lush Warm Strings Pad in Bridge, Final Chorus, and Outro
    for bar in range(48, TOTAL_BARS):
        sec = section_of(bar)
        base_beat = bar * 4.0
        for c_off, c_dur, cname in bar_chords(bar):
            voicing = [n(p) + 12 for p in CHORD_VOICINGS[cname]["rhodes"][:3]]
            vel = 74 if sec == "final_chorus" else (66 if sec == "bridge" else 54)
            for p in voicing:
                strings.add(base_beat + c_off, c_dur - 0.08, p, vel, humanize_ticks=3)

    return glock, strings


def build_vocal_guide_track() -> EventBuilder:
    """Flute/Synth guide track of the lead vocal melody (saved in full_song.mid for DAW reference)."""
    eb = EventBuilder("Vocal Melody Guide", program=73, channel=5, volume=95, pan=64)
    for phrase in VOCAL_PHRASES:
        bar_beat = phrase["start_bar"] * 4.0
        for b_off, dur, _syl, lead_p, _harm_p in phrase["notes"]:
            eb.add(bar_beat + b_off, max(0.2, dur - 0.04), n(lead_p), 96, humanize_ticks=2)
    return eb


def save_single_midi(tracks: list[MidiTrack], out_path: Path):
    mid = MidiFile(ticks_per_beat=TICKS_PER_BEAT)
    for t in tracks:
        mid.tracks.append(t)
    mid.save(str(out_path))


def export_vocal_score_and_lrc(out_dir: Path):
    """Export exact timestamped vocal notes JSON and bilingual LRC lyrics."""
    lead_notes = []
    harmony_notes = []
    lrc_lines = [
        "[ti:어제의 너에게 안녕 (Goodbye to Yesterday's You)]",
        "[ar:Antigravity (BOL4 Style Original)]",
        "[al:Cloud-Compiled K-Indie Original]",
        f"[by:Hand-Composed & WORLD Vocoder Rendered @ {BPM} BPM]",
        "",
    ]

    for phrase in VOCAL_PHRASES:
        bar_sec = phrase["start_bar"] * SEC_PER_BAR
        first_beat = phrase["notes"][0][0]
        line_sec = bar_sec + first_beat * SEC_PER_BEAT
        mins = int(line_sec // 60)
        secs = line_sec % 60
        lrc_lines.append(f"[{mins:02d}:{secs:05.2f}]{phrase['ko']}  ({phrase['zh']})")

        for b_off, dur_beats, syl, lead_p, harm_p in phrase["notes"]:
            start_s = bar_sec + b_off * SEC_PER_BEAT
            dur_s = dur_beats * SEC_PER_BEAT
            lead_notes.append({
                "section": phrase["section"],
                "syllable": syl,
                "start_sec": round(start_s, 4),
                "dur_sec": round(dur_s, 4),
                "midi": n(lead_p),
                "pitch": lead_p,
            })
            if harm_p is not None:
                harmony_notes.append({
                    "section": phrase["section"],
                    "syllable": syl,
                    "start_sec": round(start_s, 4),
                    "dur_sec": round(dur_s, 4),
                    "midi": n(harm_p),
                    "pitch": harm_p,
                })

    total_duration_sec = round(TOTAL_BARS * SEC_PER_BAR + 3.5, 3)
    score = {
        "title": "어제의 너에게 안녕 (Goodbye to Yesterday's You)",
        "bpm": BPM,
        "key": "F Major",
        "total_bars": TOTAL_BARS,
        "total_duration_sec": total_duration_sec,
        "lead_notes": lead_notes,
        "harmony_notes": harmony_notes,
    }
    (out_dir / "vocal_score.json").write_text(json.dumps(score, ensure_ascii=False, indent=2), encoding="utf-8")
    (out_dir / "lyrics.lrc").write_text("\n".join(lrc_lines) + "\n", encoding="utf-8")
    print(f"Exported vocal_score.json ({len(lead_notes)} lead notes, {len(harmony_notes)} harmony notes) & lyrics.lrc")


def main():
    out_dir = Path(os.environ.get("BUILD_DIR", "build/score"))
    out_dir.mkdir(parents=True, exist_ok=True)

    guitar = build_acoustic_guitar().to_track()
    rhodes = build_electric_piano().to_track()
    bass = build_indie_bass().to_track()
    drums = build_indie_drums().to_track()
    glock_eb, strings_eb = build_sparkle_and_strings()
    glock = glock_eb.to_track()
    strings = strings_eb.to_track()
    guide = build_vocal_guide_track().to_track()

    # Save 5 individual instrumental MIDI stems for 5-way parallel cloud rendering
    save_single_midi([guitar], out_dir / "acoustic_guitar.mid")
    save_single_midi([rhodes], out_dir / "electric_piano.mid")
    save_single_midi([bass], out_dir / "indie_bass.mid")
    save_single_midi([drums], out_dir / "indie_drums.mid")
    save_single_midi([glock, strings], out_dir / "sparkle_strings.mid")

    # Save complete multi-track MIDI for reference/DAW import
    save_single_midi([guitar, rhodes, bass, drums, glock, strings, guide], out_dir / "full_song.mid")

    export_vocal_score_and_lrc(out_dir)
    print(f"Composed all 5 instrumental MIDI stems + full_song.mid in {out_dir}")


if __name__ == "__main__":
    main()
