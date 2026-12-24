"""楽器の一覧。どれも録音された本物の楽器 (権利は CREDITS.md)。"""
from engine import Hits, Inst, S, V

I = V / "Idiophones/Struck Idiophones"
M = V / "Membranophones/Struck Membranophones"
A = V / "Aerophones/Edge-blown Aerophones"
N = r"(?P<n>[A-G]#?-?\d)"
V3 = {"v1": 0.4, "v2": 0.7, "v3": 0.95}
V2 = {"v1": 0.5, "v2": 0.9}

INST = {
    "marimba": lambda: Inst(I / "Marimba", rf"_{N}_(?P<v>loud|med|soft)", {"soft": 0.35, "med": 0.65, "loud": 0.95}, pan=0.1, rev=0.22),
    "glock": lambda: Inst(I / "Glockenspiel", rf"glock_(?P<v>\w+)_{N}_", {"soft": 0.35, "medium": 0.65, "loud": 0.95}, pan=0.3, gain=0.5, rev=0.35),
    "chimes": lambda: Inst(I / "Hand Chimes", rf"sus_{N}_", pan=-0.15, rev=0.4),
    "xylo": lambda: Inst(I / "Xylophone/Medium Mallets", rf"Medium_{N}_(?P<v>ff|pp)", {"pp": 0.4, "ff": 0.9}, pan=0.25, gain=0.7),
    "kalimba": lambda: Inst(V / "Idiophones/Plucked Idiophones/Kalimba, Tanzania", rf"Main_{N}_k", loose=True, pan=-0.12, rev=0.28),
    "strum": lambda: Inst(V / "Chordophones/Composite Chordophones/Strumstick/Finger", rf"Main_{N}_(?P<v>vl\d)", {"vl1": 0.4, "vl2": 0.7, "vl3": 0.95}, pan=-0.35, gain=0.8, rev=0.16),
    "koto": lambda: Inst(V / "Chordophones/Zithers/Dan Tranh/Normal", rf"^{N}_(?P<v>mf|f|ff)_", {"mf": 0.45, "f": 0.7, "ff": 0.95}, loose=True, pan=-0.3, rev=0.25),
    "kotovib": lambda: Inst(V / "Chordophones/Zithers/Dan Tranh/Vibrato", rf"^{N}_vib_(?P<v>mf|ff)", {"mf": 0.5, "ff": 0.9}, loose=True, pan=-0.3, rev=0.3),
    "piano": lambda: Inst(V / "Chordophones/Zithers/Upright Piano, Knight/Sustains", rf"Player_(?P<v>vl\d)_rr1_{N}\.", {"vl1": 0.4, "vl2": 0.7, "vl3": 0.95}, pan=-0.2, ring=False, release=0.16, rev=0.16),
    "harp": lambda: Inst(S / "Strings/Harp", rf"KSHarp_{N}_", pan=-0.3, rev=0.35),
    "bass": lambda: Inst(S / "Strings/Solo Contrabass/Pizz", rf"Pizz_{N}_(?P<v>v\d)", {"v1": 0.5, "v3": 0.9}, pan=0.0, ring=False, release=0.12, rev=0.08),
    "vlnpizz": lambda: Inst(S / "Strings/Violin Section/Pizz", rf"Pizz_{N}_(?P<v>v\d)", V2, pan=-0.4, rev=0.28),
    "vlapizz": lambda: Inst(S / "Strings/Viola Section/pizz", rf"pizz_{N}_(?P<v>v\d)", V2, pan=0.35, rev=0.28),
    "vcpizz": lambda: Inst(S / "Strings/Cello Section/pizzT", rf"pizzT_{N}_(?P<v>v\d)", V2, pan=0.25, rev=0.25),
    "violins": lambda: Inst(S / "Strings/Violin Section/susVib", rf"susVib_{N}_(?P<v>v\d)", V2, pan=-0.35, ring=False, attack=0.09, release=0.35, rev=0.4),
    "violas": lambda: Inst(S / "Strings/Viola Section/susvib", rf"susvib_{N}_(?P<v>v\d)", V2, pan=0.3, ring=False, attack=0.1, release=0.35, rev=0.4),
    "cellos": lambda: Inst(S / "Strings/Cello Section/susvib", rf"susvib_{N}_(?P<v>v\d)", {"v1": 0.5, "v3": 0.9}, pan=0.4, ring=False, attack=0.1, release=0.35, rev=0.35),
    "flute": lambda: Inst(S / "Woodwinds/Flute/susvib", rf"susvib_{N}_", pan=0.12, ring=False, attack=0.02, release=0.1, rev=0.35),
    "flutestac": lambda: Inst(S / "Woodwinds/Flute/stac", rf"stac_{N}_(?P<v>v\d)", V3, pan=0.12, rev=0.3),
    "clarinet": lambda: Inst(S / "Woodwinds/Clarinet/susLong", rf"susLong_{N}_(?P<v>v\d)", V3, pan=0.15, ring=False, attack=0.015, release=0.09, rev=0.24),
    "clarstac": lambda: Inst(S / "Woodwinds/Clarinet/stac", rf"stac_{N}_(?P<v>v\d)", V3, pan=0.15, rev=0.24),
    "trumpet": lambda: Inst(S / "Brass/Trumpet/susvib", rf"susvib_{N}_(?P<v>v\d)", V2, pan=0.25, ring=False, attack=0.012, release=0.1, rev=0.25),
    "trumpstac": lambda: Inst(S / "Brass/Trumpet/stac", rf"stac_{N}_(?P<v>v\d)", V3, pan=0.25, rev=0.25),
    "bonestac": lambda: Inst(S / "Brass/Tenor Trombone/stac", rf"stac_{N}_(?P<v>v\d)", V3, pan=-0.25, rev=0.22),
    "bonefall": lambda: Inst(S / "Brass/OldTrombone/Fall", rf"Fall_{N}_", pan=-0.1, rev=0.25),
    "recorder": lambda: Inst(A / "Baroque Soprano Recorder/Sustain", rf"Sus_{N}_", pan=0.1, ring=False, attack=0.012, release=0.08, rev=0.32),
    "recstac": lambda: Inst(A / "Baroque Soprano Recorder/Staccato", rf"Stac_{N}_", pan=0.1, rev=0.32),
    "altorec": lambda: Inst(A / "Baroque Alto Recorder/SusVib", rf"SusVib_{N}_", pan=0.3, ring=False, attack=0.02, release=0.1, rev=0.35),
    "ocarina": lambda: Inst(A / "Ocarina, Typical/Sustains/SusVib", rf"SusVib_{N}\.", pan=0.1, ring=False, attack=0.02, release=0.1, rev=0.3),
    "ocastac": lambda: Inst(A / "Ocarina, Small/Staccato", rf"ocarina_{N}_", pan=0.1, rev=0.25),
}

HITS = {
    "bongo": lambda: Hits(M / "Bongos", {"h": (r"BongoH_Hit1_v[23]", 0.8), "hm": (r"BongoH_HitMuted1_v[23]", 0.6), "l": (r"BongoL_Hit1_v[23]", 0.9), "roll": (r"BongoH_Roll_v3", 0.7)}, pan=-0.35, gain=0.5),
    "conga": lambda: Hits(M / "Conga", {"o": (r"^Conga_HitN_v[23]", 0.9), "m": (r"^Conga_HitFM_v2", 0.6), "t": (r"^Tumba_", 0.9)}, pan=0.35, gain=0.55),
    "cajon": lambda: Hits(I / "Cajon", {"b": (r"hit1_f+_", 1.0), "s": (r"hit2_(f|mp)", 0.7), "t": (r"hit3_(mp|p)", 0.5)}, gain=0.6, rev=0.1),
    "shaker": lambda: Hits(I / "Shaker, Small", {"d": (r"HighFaster_Down", 0.8), "u": (r"HighFaster_Up", 0.6), "slap": (r"Slap", 0.8), "roll": (r"Roll_Fast", 0.7)}, pan=0.45, gain=0.42, rev=0.1),
    "clave": lambda: Hits(I / "Claves", {"x": (r"Claves1_Hit_v[23]", 0.8)}, pan=-0.5, gain=0.4, rev=0.25),
    "clap": lambda: Hits(I / "Claps", {"x": (r"^Clap_rr", 0.9), "solo": (r"SoloClap", 0.8)}, gain=0.42, rev=0.25),
    "wood": lambda: Hits(I / "Woodblock", {"x": (r"click_f_", 0.8), "p": (r"click_pp", 0.5), "ff": (r"click_ff", 0.9)}, pan=0.3, gain=0.35, rev=0.2),
    "hat": lambda: Hits(I / "Hi-Hat Cymbal", {"c": (r"HitC_v[23]", 0.6), "o": (r"HitLoose", 0.6), "foot": (r"Close", 0.6)}, pan=0.3, gain=0.42, rev=0.08),
    "snare": lambda: Hits(M / "Snare Drum, Modern 1", {"x": (r"HitSN_v[567]_", 0.9), "g": (r"HitSN_v3_", 0.35), "roll": (r"rollSN_v[34]|rollNS_v[34]", 0.6)}, pan=-0.08, gain=0.36, rev=0.14),
    "kick": lambda: Hits(M / "Bass Drum 1", {"x": (r"hit_v5", 1.0), "p": (r"hit_v3", 0.8), "f": (r"hit_v7", 1.0)}, gain=0.6, rev=0.06),
    "tom": lambda: Hits(M / "Tom 1/Stick", {"h": (r"HitS_v[34]", 0.9)}, pan=-0.25, gain=0.5),
    "tomlow": lambda: Hits(M / "Tom 2/Stick", {"l": (r"HitS_v[34]", 0.9)}, pan=0.25, gain=0.5),
    "taiko": lambda: Hits(S / "VSCO 1 Percussion/drums/other/ethnic/giant", {"don": (r"Mallet_hit_.*(f|mf)|Large.*allet.*", 1.0), "hand": (r"Hand_hit_ff", 1.0), "ka": (r"rimshot", 0.7), "stick": (r"Stick_hit|Stick.*_(f|ff|mf)_", 0.9)}, gain=0.8, rev=0.3),
    "agogo": lambda: Hits(I / "Agogo Bells", {"h": (r"^Agogo_High_v[23]", 0.7), "l": (r"^Agogo_Low_v[12]", 0.7)}, pan=0.45, gain=0.24, rev=0.2),
    "tamb": lambda: Hits(I / "Tambourine 1", {"x": (r"Hit_v2|Hit_v1", 0.8), "sh": (r"Shake", 0.6), "roll": (r"Roll_v2", 0.7)}, pan=-0.45, gain=0.26, rev=0.15),
    "sleigh": lambda: Hits(I / "Sleigh Bells", {"x": (r"Sleighbells_Hit", 0.8), "sh": (r"sleighbell1_shake1", 0.7)}, pan=0.4, gain=0.38, rev=0.25),
    "tri": lambda: Hits(I / "Triangles/Legacy/2", {"x": (r"hit_(mp|p)", 0.7), "roll": (r"roll", 0.6)}, pan=0.5, gain=0.2, rev=0.35),
    "cym": lambda: Hits(I / "Suspended Cymbal 1", {"x": (r"hit_f1", 0.8), "p": (r"hit_mp1", 0.6), "cresc": (r"cresc_1\.5s", 0.7), "cresc2": (r"cresc_2s", 0.7), "scrape": (r"scrape", 0.6)}, pan=-0.3, gain=0.3, rev=0.25),
    "fingercym": lambda: Hits(I / "Finger Cymbals", {"x": (r".", 0.7)}, pan=0.3, gain=0.25, rev=0.4),
    "belltree": lambda: Hits(I / "Bell Tree/Stroke", {"x": (r".", 0.7)}, pan=0.2, gain=0.3, rev=0.4),
    "wind": lambda: Hits(I / "Mark Trees/Legacy", {"up": (r"fastAsc|asc1", 0.7), "down": (r"desc1", 0.7)}, pan=0.0, gain=0.35, rev=0.4),
    "slap": lambda: Hits(I / "Slapstick", {"x": (r"slapstick_rr", 1.0), "p": (r"quiet", 0.7)}, gain=0.6, rev=0.2),
    "cow": lambda: Hits(I / "Cowbells", {"x": (r"Cowbell2_Normal_v3", 0.8), "m": (r"Cowbell1_Muted", 0.7)}, pan=0.35, gain=0.25, rev=0.2),
    "guiro": lambda: Hits(I / "Guiro", {"s": (r"Guiro_Fast", 0.7), "x": (r"Guiro_Hit", 0.6)}, pan=-0.45, gain=0.24, rev=0.15),
    "flexa": lambda: Hits(I / "Flexatone", {"x": (r"flexatone1|flexatone2", 0.8), "long": (r"flexatone_long", 0.8), "fast": (r"fast", 0.8)}, gain=0.4, rev=0.25),
    "vibraslap": lambda: Hits(I / "Vibraslap", {"x": (r".", 0.8)}, pan=0.3, gain=0.3, rev=0.2),
    "ratchet": lambda: Hits(I / "Ratchet", {"x": (r"Crank", 0.8)}, gain=0.4, rev=0.1),
    "frame": lambda: Hits(M / "Frame Drum", {"l": (r"HDrumL_Hit_v[23]", 1.0), "s": (r"HDrumS_Hit_v[23]", 0.9), "m": (r"HDrumS_HitMuted", 0.8), "hand": (r"HDrumL_Hand", 0.9)}, gain=0.55, rev=0.2),
    "timp": lambda: Hits(M / "Timpani 1/Hit", {"lo": (r"Timpani1_Hit_v[34]", 1.0), "hi": (r"Timpani3_Hit_v[34]", 1.0)}, gain=0.6, rev=0.3),
    "handbell": lambda: Hits(I / "Hand Bells, Nepalese", {"x": (r"HB_", 0.8)}, pan=0.3, gain=0.3, rev=0.4),
    "bubbles": lambda: Hits(S / "Miscellania Raw/Misc 1", {"x": (r"bubbles", 0.9)}, gain=0.6, rev=0.1),
    "whistle": lambda: Hits(A / "Ball Whistle", {"x": (r"Short", 0.7)}, gain=0.2, rev=0.2),
}

_made = {}


def get(name):
    if name not in _made:
        _made[name] = (INST.get(name) or HITS[name])()
    return _made[name]
