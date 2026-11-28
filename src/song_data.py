"""
Original Korean Lyrics & Note-by-Note Vocal Melody + Harmony Score
Song: 어제의 너에게 안녕 (Goodbye to Yesterday's You)
Style: BOL4 (볼빨간사춘기) Indie Folk-Pop
Key: F Major | Tempo: 112 BPM | Time Signature: 4/4 | Length: 68 Bars
"""

BPM = 112
BEATS_PER_BAR = 4
TOTAL_BARS = 68
SEC_PER_BEAT = 60.0 / BPM
SEC_PER_BAR = SEC_PER_BEAT * BEATS_PER_BAR

# Note name to MIDI number helper
NOTE_MAP = {
    "C": 0, "C#": 1, "Db": 1, "D": 2, "D#": 3, "Eb": 3,
    "E": 4, "F": 5, "F#": 6, "Gb": 6, "G": 7, "G#": 8,
    "Ab": 8, "A": 9, "A#": 10, "Bb": 10, "B": 11,
}

def n(note_str: str) -> int:
    """Convert pitch like 'F4', 'Bb4', 'C5' to MIDI note number."""
    if len(note_str) >= 3 and note_str[1] in ("#", "b"):
        pitch, octave = note_str[:2], int(note_str[2:])
    else:
        pitch, octave = note_str[0], int(note_str[1:])
    return (octave + 1) * 12 + NOTE_MAP[pitch]


# Full chord progression (68 bars, 1 chord per bar, or tuple of (beat_offset, chord_name))
CHORD_PROGRESSION = [
    # Intro (bars 0-3)
    "Fmaj7", "Am7", "Bbmaj7", ("C7sus4", "C7"),
    # Verse 1 (bars 4-11)
    "Fmaj7", "Am7", "Bbmaj7", "C7",
    "Dm7", "Am7", "Bbmaj7", ("C7sus4", "C7"),
    # Pre-Chorus 1 (bars 12-15)
    "Gm7", "Am7", "Bbmaj7", "C7",
    # Chorus 1 (bars 16-23)
    "Fmaj7", "C/E", "Dm7", "Am7",
    "Bbmaj7", "F/A", "Gm7", "C7",
    # Interlude (bars 24-27)
    "Fmaj7", "Am7", "Bbmaj7", ("C7sus4", "C7"),
    # Verse 2 (bars 28-35)
    "Fmaj7", "Am7", "Bbmaj7", "C7",
    "Dm7", "Am7", "Bbmaj7", ("C7sus4", "C7"),
    # Pre-Chorus 2 (bars 36-39)
    "Gm7", "Am7", "Bbmaj7", "C7",
    # Chorus 2 (bars 40-47)
    "Fmaj7", "C/E", "Dm7", "Am7",
    "Bbmaj7", "F/A", "Gm7", "C7",
    # Bridge (bars 48-55)
    "Bbmaj7", "C/Bb", "Am7", "Dm7",
    "Gm7", "Am7", "Bbmaj7", ("C7sus4", "C7"),
    # Final Chorus (bars 56-63)
    "Fmaj7", "C/E", "Dm7", "Am7",
    "Bbmaj7", "F/A", "Gm7", "C7",
    # Outro (bars 64-67)
    "Bbmaj7", "C7", "Fmaj7", "Fmaj9",
]

assert len(CHORD_PROGRESSION) == TOTAL_BARS


def _chorus_phrases(start_bar: int, is_final: bool = False):
    """Build Chorus vocal phrases with BOL4-style bouncy syncopation and soaring hook."""
    # Phrase 1 (2 bars): 어제의 너에게 안녕 (8 syllables)
    p1 = {
        "section": "Final Chorus" if is_final else "Chorus",
        "ko": "어제의 너에게 안녕",
        "zh": "向昨天的你道别",
        "start_bar": start_bar,
        "notes": [
            # (beat_offset_from_start_bar, duration_beats, syllable, lead_pitch, harmony_pitch_or_None)
            (0.0,  0.5,  "어", "C5", "A4"),
            (0.5,  0.5,  "제", "D5", "Bb4"),
            (1.0,  0.5,  "의", "C5", "A4"),
            (1.5,  0.5,  "너", "A4", "F4"),
            (2.0,  0.5,  "에", "G4", "E4"),
            (2.5,  1.0,  "게", "A4", "F4"),
            (4.0,  1.0,  "안", "C5", "G4"),
            (5.0,  2.25, "녕", "D5" if is_final else "C5", "A4" if is_final else "G4"),
        ],
    }
    # Phrase 2 (2 bars): 아팠던 기억은 바람에 날려 (11 syllables)
    p2 = {
        "section": "Final Chorus" if is_final else "Chorus",
        "ko": "아팠던 기억은 바람에 날려",
        "zh": "把疼痛的回忆交给微风吹散",
        "start_bar": start_bar + 2,
        "notes": [
            (0.0,  0.5,  "아", "A4", "F4"),
            (0.5,  0.5,  "팠", "C5", "A4"),
            (1.0,  0.5,  "던", "D5", "Bb4"),
            (1.5,  0.5,  "기", "C5", "A4"),
            (2.0,  0.5,  "억", "A4", "F4"),
            (2.5,  1.0,  "은", "G4", "E4"),
            (4.0,  0.5,  "바", "A4", "F4"),
            (4.5,  0.5,  "람", "G4", "E4"),
            (5.0,  0.5,  "에", "F4", "D4"),
            (5.5,  0.75, "날", "A4", "F4"),
            (6.25, 1.25, "려", "G4", "E4"),
        ],
    }
    # Phrase 3 (2 bars): 눈물 닦고 다시 시작해 (9 syllables)
    p3 = {
        "section": "Final Chorus" if is_final else "Chorus",
        "ko": "눈물 닦고 다시 시작해",
        "zh": "擦干眼泪重新开始吧",
        "start_bar": start_bar + 4,
        "notes": [
            (0.0,  0.5,  "눈", "D5", "Bb4"),
            (0.5,  0.5,  "물", "C5", "A4"),
            (1.0,  0.75, "닦", "Bb4", "G4"),
            (1.75, 0.75, "고", "A4", "F4"),
            (2.5,  1.0,  "다", "G4", "E4"),
            (4.0,  0.5,  "시", "A4", "F4"),
            (4.5,  0.5,  "시", "C5", "A4"),
            (5.0,  0.75, "작", "D5", "Bb4"),
            (5.75, 1.75, "해", "C5", "A4"),
        ],
    }
    # Phrase 4 (2 bars): 오늘의 나를 더 사랑할래 (10 syllables)
    p4 = {
        "section": "Final Chorus" if is_final else "Chorus",
        "ko": "오늘의 나를 더 사랑할래",
        "zh": "我要更加爱今天的自己",
        "start_bar": start_bar + 6,
        "notes": [
            (0.0,  0.5,  "오", "Bb4", "G4"),
            (0.5,  0.5,  "늘", "A4", "F4"),
            (1.0,  0.5,  "의", "G4", "E4"),
            (1.5,  0.5,  "나", "A4", "F4"),
            (2.0,  0.75, "를", "Bb4", "G4"),
            (2.75, 0.75, "더", "C5", "A4"),
            (4.0,  0.5,  "사", "D5", "Bb4"),
            (4.5,  0.5,  "랑", "C5", "A4"),
            (5.0,  0.75, "할", "G4", "E4"),
            (5.75, 1.75, "래", "A4" if not is_final else "F5", "F4" if not is_final else "C5"),
        ],
    }
    return [p1, p2, p3, p4]


VOCAL_PHRASES = [
    # ================= VERSE 1 (Bars 4-11) =================
    {
        "section": "Verse 1",
        "ko": "창가에 번진 아침 햇살에",
        "zh": "窗边漫开的晨光里",
        "start_bar": 4,
        "notes": [
            (0.5,  0.5,  "창", "A4", None),
            (1.0,  0.5,  "가", "G4", None),
            (1.5,  0.5,  "에", "F4", None),
            (2.0,  0.75, "번", "A4", None),
            (2.75, 0.75, "진", "G4", None),
            (4.0,  0.5,  "아", "E4", None),
            (4.5,  0.5,  "침", "G4", None),
            (5.0,  0.5,  "햇", "A4", None),
            (5.5,  0.75, "살", "C5", None),
            (6.25, 1.25, "에", "A4", None),
        ],
    },
    {
        "section": "Verse 1",
        "ko": "식은 커피를 혼자 마셔요",
        "zh": "独自喝着微凉的咖啡",
        "start_bar": 6,
        "notes": [
            (0.5,  0.5,  "식", "Bb4", None),
            (1.0,  0.5,  "은", "A4", None),
            (1.5,  0.5,  "커", "G4", None),
            (2.0,  0.5,  "피", "F4", None),
            (2.5,  1.0,  "를", "A4", None),
            (4.0,  0.5,  "혼", "G4", None),
            (4.5,  0.5,  "자", "A4", None),
            (5.0,  0.5,  "마", "Bb4", None),
            (5.5,  0.75, "셔", "A4", None),
            (6.25, 1.25, "요", "G4", None),
        ],
    },
    {
        "section": "Verse 1",
        "ko": "어젯밤까지 울던 내 맘도",
        "zh": "直到昨晚还在哭泣的心",
        "start_bar": 8,
        "notes": [
            (0.5,  0.5,  "어", "F4", None),
            (1.0,  0.5,  "젯", "G4", None),
            (1.5,  0.5,  "밤", "A4", None),
            (2.0,  0.5,  "까", "C5", None),
            (2.5,  1.0,  "지", "A4", None),
            (4.0,  0.5,  "울", "G4", None),
            (4.5,  0.5,  "던", "A4", None),
            (5.0,  0.75, "내", "C5", None),
            (5.75, 0.75, "맘", "A4", None),
            (6.5,  1.0,  "도", "G4", None),
        ],
    },
    {
        "section": "Verse 1",
        "ko": "조금씩 가벼워지네요",
        "zh": "也一点一点变得轻盈起来",
        "start_bar": 10,
        "notes": [
            (0.5,  0.5,  "조", "D4", None),
            (1.0,  0.5,  "금", "F4", None),
            (1.5,  1.0,  "씩", "A4", None),
            (2.5,  0.5,  "가", "G4", None),
            (3.0,  0.5,  "벼", "F4", None),
            (4.0,  0.5,  "워", "G4", None),
            (4.5,  0.5,  "지", "A4", None),
            (5.0,  0.75, "네", "Bb4", None),
            (5.75, 1.75, "요", "G4", None),
        ],
    },

    # ================= PRE-CHORUS 1 (Bars 12-15) =================
    {
        "section": "Pre-Chorus 1",
        "ko": "아직은 조금 어색하지만",
        "zh": "虽然现在还有些陌生不习惯",
        "start_bar": 12,
        "notes": [
            (0.0,  0.5,  "아", "G4", None),
            (0.5,  0.5,  "직", "A4", None),
            (1.0,  0.5,  "은", "Bb4", None),
            (1.5,  0.5,  "조", "A4", None),
            (2.0,  1.0,  "금", "G4", None),
            (4.0,  0.5,  "어", "A4", None),
            (4.5,  0.5,  "색", "Bb4", None),
            (5.0,  0.5,  "하", "C5", None),
            (5.5,  0.75, "지", "A4", None),
            (6.25, 1.25, "만", "G4", None),
        ],
    },
    {
        "section": "Pre-Chorus 1",
        "ko": "이젠 웃으며 걸어갈래요",
        "zh": "但从今往后我要微笑着向前走",
        "start_bar": 14,
        "notes": [
            (0.0,  0.5,  "이", "Bb4", "G4"),
            (0.5,  0.5,  "젠", "C5", "A4"),
            (1.0,  0.5,  "웃", "D5", "Bb4"),
            (1.5,  0.5,  "으", "C5", "A4"),
            (2.0,  1.0,  "며", "Bb4", "G4"),
            (4.0,  0.5,  "걸", "A4", "F4"),
            (4.5,  0.5,  "어", "Bb4", "G4"),
            (5.0,  0.75, "갈", "C5", "A4"),
            (5.75, 0.75, "래", "D5", "Bb4"),
            (6.5,  1.25, "요", "C5", "G4"),
        ],
    },

    # ================= CHORUS 1 (Bars 16-23) =================
    *_chorus_phrases(16, is_final=False),

    # ================= VERSE 2 (Bars 28-35) =================
    {
        "section": "Verse 2",
        "ko": "하얀 운동화 끈을 묶고서",
        "zh": "系好白色运动鞋的鞋带",
        "start_bar": 28,
        "notes": [
            (0.5,  0.5,  "하", "A4", None),
            (1.0,  0.5,  "얀", "G4", None),
            (1.5,  0.5,  "운", "F4", None),
            (2.0,  0.75, "동", "A4", None),
            (2.75, 0.75, "화", "G4", None),
            (4.0,  0.5,  "끈", "E4", None),
            (4.5,  0.5,  "을", "G4", None),
            (5.0,  0.5,  "묶", "A4", None),
            (5.5,  0.75, "고", "C5", None),
            (6.25, 1.25, "서", "A4", None),
        ],
    },
    {
        "section": "Verse 2",
        "ko": "익숙한 거릴 새로 걸어요",
        "zh": "在熟悉的街道走出全新的步伐",
        "start_bar": 30,
        "notes": [
            (0.5,  0.5,  "익", "Bb4", None),
            (1.0,  0.5,  "숙", "A4", None),
            (1.5,  0.5,  "한", "G4", None),
            (2.0,  0.5,  "거", "F4", None),
            (2.5,  1.0,  "릴", "A4", None),
            (4.0,  0.5,  "새", "G4", None),
            (4.5,  0.5,  "로", "A4", None),
            (5.0,  0.5,  "걸", "Bb4", None),
            (5.5,  0.75, "어", "A4", None),
            (6.25, 1.25, "요", "G4", None),
        ],
    },
    {
        "section": "Verse 2",
        "ko": "너와 찍었던 사진 한 장도",
        "zh": "连和你一起拍下的那张照片",
        "start_bar": 32,
        "notes": [
            (0.5,  0.5,  "너", "F4", None),
            (1.0,  0.5,  "와", "G4", None),
            (1.5,  0.5,  "찍", "A4", None),
            (2.0,  0.5,  "었", "C5", None),
            (2.5,  1.0,  "던", "A4", None),
            (4.0,  0.5,  "사", "G4", None),
            (4.5,  0.5,  "진", "A4", None),
            (5.0,  0.75, "한", "C5", None),
            (5.75, 0.75, "장", "A4", None),
            (6.5,  1.0,  "도", "G4", None),
        ],
    },
    {
        "section": "Verse 2",
        "ko": "미소로 접어둘 수 있어",
        "zh": "如今也能微笑着轻轻收好",
        "start_bar": 34,
        "notes": [
            (0.5,  0.5,  "미", "D4", None),
            (1.0,  0.5,  "소", "F4", None),
            (1.5,  1.0,  "로", "A4", None),
            (2.5,  0.5,  "접", "G4", None),
            (3.0,  0.5,  "어", "F4", None),
            (4.0,  0.5,  "둘", "G4", None),
            (4.5,  0.5,  "수", "A4", None),
            (5.0,  0.75, "있", "Bb4", None),
            (5.75, 1.75, "어", "G4", None),
        ],
    },

    # ================= PRE-CHORUS 2 (Bars 36-39) =================
    {
        "section": "Pre-Chorus 2",
        "ko": "계절이 바뀌듯 내 마음도",
        "zh": "就像季节更替一样，我的心也",
        "start_bar": 36,
        "notes": [
            (0.0,  0.5,  "계", "G4", None),
            (0.5,  0.5,  "절", "A4", None),
            (1.0,  0.5,  "이", "Bb4", None),
            (1.5,  0.5,  "바", "A4", None),
            (2.0,  1.0,  "뀌", "G4", None),
            (4.0,  0.5,  "듯", "A4", None),
            (4.5,  0.5,  "내", "Bb4", None),
            (5.0,  0.5,  "마", "C5", None),
            (5.5,  0.75, "음", "A4", None),
            (6.25, 1.25, "도", "G4", None),
        ],
    },
    {
        "section": "Pre-Chorus 2",
        "ko": "새로운 봄을 맞이할래요",
        "zh": "准备迎接崭新的春天",
        "start_bar": 38,
        "notes": [
            (0.0,  0.5,  "새", "Bb4", "G4"),
            (0.5,  0.5,  "로", "C5", "A4"),
            (1.0,  0.5,  "운", "D5", "Bb4"),
            (1.5,  0.5,  "봄", "C5", "A4"),
            (2.0,  1.0,  "을", "Bb4", "G4"),
            (4.0,  0.5,  "맞", "A4", "F4"),
            (4.5,  0.5,  "이", "Bb4", "G4"),
            (5.0,  0.75, "할", "C5", "A4"),
            (5.75, 0.75, "래", "D5", "Bb4"),
            (6.5,  1.25, "요", "C5", "G4"),
        ],
    },

    # ================= CHORUS 2 (Bars 40-47) =================
    *_chorus_phrases(40, is_final=False),

    # ================= BRIDGE (Bars 48-55) =================
    {
        "section": "Bridge",
        "ko": "고마웠어 함께한 계절들",
        "zh": "谢谢你，一起走过的那些季节",
        "start_bar": 48,
        "notes": [
            (0.0,  0.5,  "고", "D5", None),
            (0.5,  0.5,  "마", "C5", None),
            (1.0,  0.75, "웠", "Bb4", None),
            (1.75, 0.75, "어", "A4", None),
            (4.0,  0.5,  "함", "G4", None),
            (4.5,  0.5,  "께", "A4", None),
            (5.0,  0.5,  "한", "Bb4", None),
            (5.5,  0.5,  "계", "C5", None),
            (6.0,  0.5,  "절", "A4", None),
            (6.5,  1.0,  "들", "G4", None),
        ],
    },
    {
        "section": "Bridge",
        "ko": "빛나던 순간은 간직할게",
        "zh": "闪耀的瞬间我会好好珍藏",
        "start_bar": 50,
        "notes": [
            (0.0,  0.5,  "빛", "C5", None),
            (0.5,  0.5,  "나", "Bb4", None),
            (1.0,  0.75, "던", "A4", None),
            (1.75, 0.75, "순", "G4", None),
            (2.5,  1.0,  "간", "A4", None),
            (4.0,  0.5,  "은", "F4", None),
            (4.5,  0.5,  "간", "G4", None),
            (5.0,  0.75, "직", "A4", None),
            (5.75, 0.75, "할", "G4", None),
            (6.5,  1.0,  "게", "F4", None),
        ],
    },
    {
        "section": "Bridge",
        "ko": "하지만 이제 뒤돌지 않아",
        "zh": "但现在我不会再回头张望",
        "start_bar": 52,
        "notes": [
            (0.0,  0.5,  "하", "G4", "E4"),
            (0.5,  0.5,  "지", "A4", "F4"),
            (1.0,  0.5,  "만", "Bb4", "G4"),
            (1.5,  0.5,  "이", "A4", "F4"),
            (2.0,  1.0,  "제", "G4", "E4"),
            (4.0,  0.5,  "뒤", "A4", "F4"),
            (4.5,  0.5,  "돌", "Bb4", "G4"),
            (5.0,  0.75, "지", "C5", "A4"),
            (5.75, 0.75, "않", "A4", "F4"),
            (6.5,  1.0,  "아", "G4", "E4"),
        ],
    },
    {
        "section": "Bridge",
        "ko": "내일의 하늘이 날 부르니까",
        "zh": "因为明天的天空正在呼唤我",
        "start_bar": 54,
        "notes": [
            (0.0,  0.5,  "내", "Bb4", "G4"),
            (0.5,  0.5,  "일", "C5", "A4"),
            (1.0,  0.5,  "의", "D5", "Bb4"),
            (1.5,  0.5,  "하", "C5", "A4"),
            (2.0,  0.5,  "늘", "Bb4", "G4"),
            (2.5,  1.0,  "이", "A4", "F4"),
            (4.0,  0.5,  "날", "G4", "E4"),
            (4.5,  0.5,  "부", "A4", "F4"),
            (5.0,  0.5,  "르", "Bb4", "G4"),
            (5.5,  0.75, "니", "C5", "A4"),
            (6.25, 1.5,  "까", "D5", "Bb4"),
        ],
    },

    # ================= FINAL CHORUS (Bars 56-63) =================
    *_chorus_phrases(56, is_final=True),

    # ================= OUTRO (Bars 64-67) =================
    {
        "section": "Outro",
        "ko": "찬란한 내일로 걸어가",
        "zh": "迈向灿烂的明天",
        "start_bar": 64,
        "notes": [
            (0.0,  0.5,  "찬", "D5", "Bb4"),
            (0.5,  0.5,  "란", "C5", "A4"),
            (1.0,  0.5,  "한", "Bb4", "G4"),
            (1.5,  0.5,  "내", "A4", "F4"),
            (2.0,  1.0,  "일", "G4", "E4"),
            (4.0,  0.5,  "로", "A4", "F4"),
            (4.5,  0.5,  "걸", "Bb4", "G4"),
            (5.0,  0.75, "어", "A4", "F4"),
            (5.75, 1.75, "가", "G4", "E4"),
        ],
    },
    {
        "section": "Outro",
        "ko": "어제의 너에게 안녕",
        "zh": "向昨天的你道别",
        "start_bar": 66,
        "notes": [
            (0.0,  0.5,  "어", "A4", "F4"),
            (0.5,  0.5,  "제", "C5", "A4"),
            (1.0,  0.5,  "의", "A4", "F4"),
            (1.5,  0.5,  "너", "G4", "E4"),
            (2.0,  0.75, "에", "F4", "D4"),
            (2.75, 0.75, "게", "G4", "E4"),
            (4.0,  1.25, "안", "A4", "F4"),
            (5.25, 2.5,  "녕", "F4", "C4"),
        ],
    },
]
