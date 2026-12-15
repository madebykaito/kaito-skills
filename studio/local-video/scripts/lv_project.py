#!/usr/bin/env python3
"""Project folder access and the motion prompt builder for local_video.py. Python 3 standard library only.

The project layout and every field name come from video-script/references/contract.md. This module changes only the
fields local-video owns in a shot (status.takes.clip, status.clip, status.stage) and keeps every other key, known or
not, as it found it.
"""
import os
import re
import unicodedata

import lv_media

CLIP_TYPES = ("generated_video", "parallax", "kenburns")
STAGES = ("planned", "still", "clip", "judged", "approved", "failed")

# The contract's camera names, worded for a video model. One move per shot.
CAMERA_WORDS = {
    "locked": "static locked-off camera, no camera movement",
    "handheld": "handheld camera with a light natural sway",
    "push_in": "the camera pushes in toward the subject",
    "pull_out": "the camera pulls back away from the subject",
    "pan_left": "the camera pans left",
    "pan_right": "the camera pans right",
    "tilt_up": "the camera tilts up",
    "tilt_down": "the camera tilts down",
    "orbit": "the camera orbits around the subject",
}
# Ken Burns and parallax moves for each contract camera name
CAMERA_MOVES = {"locked": "drift", "handheld": "drift", "push_in": "push_in", "pull_out": "pull_out",
                "pan_left": "pan_left", "pan_right": "pan_right", "tilt_up": "tilt_up", "tilt_down": "tilt_down",
                "orbit": "drift"}
SPEED_WORDS = {
    "slow": "unhurried but real-time speed, not slow motion",
    "normal": "natural real-time speed, not slow motion",
    "brisk": "brisk real-time speed, quick and decisive, not slow motion",
    "fast": "fast, energetic real-time speed, not slow motion",
}
ENERGY_WORDS = {
    "calm": "calm, gentle energy",
    "steady": "steady, purposeful energy",
    "lively": "lively energy with clear motion",
    "intense": "intense, forceful energy",
}
CAMERA_SPEED = {"slow": "slowly", "normal": "steadily", "brisk": "briskly", "fast": "quickly"}

# Lint patterns. One family per camera move; a prompt may name one family.
MOVE_FAMILIES = {
    "static": r"\b(static|locked[- ]off|locked camera|still camera|tripod)\b",
    "handheld": r"\bhand[- ]?held\b",
    "push": r"\b(push(es|ing)?[- ]in|dolly[- ]in|zoom(s|ing)?[- ]in|moves? (in )?closer)\b",
    "pull": r"\b(pull(s|ing)?[- ](out|back)|dolly[- ]out|zoom(s|ing)?[- ]out)\b",
    "pan": r"\bpan(s|ning)?\b",
    "tilt": r"\btilt(s|ing)?\b",
    "orbit": r"\b(orbit(s|ing)?|arc(s|ing)? around|circles? around)\b",
    "track": r"\b(track(s|ing)? (shot|left|right|alongside|with)|trucks?|crane(s|ing)?|jib|aerial|drone)\b",
}
TEXT_RX = re.compile(r"\b(text|caption|captions|subtitle|subtitles|title|titles|lettering|typography|headline|"
                     r"words? (on|appear)|sign (that )?(says|reads)|written|writing|logo|watermark)\b", re.I)
NEGATED_TEXT = re.compile(r"\b(no|without|free of|zero)\s+(on-screen\s+)?(text|captions?|subtitles?|titles?|lettering|"
                          r"typography|writing|logos?|watermarks?)(\s*(,|or|and)\s*(text|captions?|subtitles?|titles?|"
                          r"lettering|typography|writing|logos?|watermarks?))*", re.I)
STOP = set("a an the and or of in on at to with from into onto over under by for her his its their she he it they "
           "this that is are be as up out off just above below beside left right third center centre frame "
           "subject camera".split())


class ProjectError(Exception):
    code = 1


class Refused(ProjectError):
    code = 3


class BadUsage(ProjectError):
    code = 2


# ---------------------------------------------------------------- project

class Project:
    def __init__(self, root):
        self.root = os.path.abspath(root)
        if not os.path.isdir(self.root):
            raise BadUsage(f"no such project folder: {root}")
        self.shots_path = os.path.join(self.root, "shots.json")
        if not os.path.isfile(self.shots_path):
            raise BadUsage(f"{root} has no shots.json")

    def path(self, rel):
        """Absolute path for a project-relative path. Refuses paths that leave the project."""
        if rel is None:
            return None
        p = os.path.normpath(os.path.join(self.root, rel))
        if not (p == self.root or p.startswith(self.root + os.sep)):
            raise Refused(f"path leaves the project: {rel}")
        return p

    def rel(self, path):
        return os.path.relpath(os.path.abspath(path), self.root).replace(os.sep, "/")

    def shots_doc(self):
        return lv_media.read_json(self.shots_path)

    def brief(self):
        p = os.path.join(self.root, "brief.json")
        return lv_media.read_json(p) if os.path.isfile(p) else {}

    def shots(self, only=None):
        doc = self.shots_doc()
        shots = doc.get("shots") or []
        if only:
            hit = [s for s in shots if s.get("id") == only]
            if not hit:
                raise BadUsage(f"shots.json has no shot {only}")
            return doc, hit
        return doc, shots

    def take_budget(self):
        try:
            n = int((self.brief().get("take_budget") or {}).get("clip") or 0)
        except (TypeError, ValueError):
            n = 0
        return n if n > 0 else 2

    def update_shot(self, shot_id, fn):
        """Re-read shots.json, apply fn(shot) to one shot, write it back atomically. Other shots and keys stay."""
        doc = self.shots_doc()
        for s in doc.get("shots") or []:
            if s.get("id") == shot_id:
                fn(s)
                lv_media.write_json(self.shots_path, doc)
                return s
        raise ProjectError(f"shot {shot_id} vanished from shots.json")

    def take_dir(self, shot_id):
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,40}", str(shot_id)):
            raise BadUsage(f"bad shot id: {shot_id!r}")
        d = os.path.join(self.root, "takes", shot_id)
        os.makedirs(d, exist_ok=True)
        return d


def status(shot):
    st = shot.get("status")
    if not isinstance(st, dict):
        st = shot["status"] = {}
    return st


def add_clip_take(shot, rel_path, stage="clip"):
    st = status(shot)
    takes = st.get("takes")
    if not isinstance(takes, dict):
        takes = st["takes"] = {}
    lst = takes.get("clip")
    if not isinstance(lst, list):
        lst = takes["clip"] = []
    if rel_path not in lst:
        lst.append(rel_path)
    st["stage"] = stage


def approved_still(project, shot):
    """Project path of the shot's approved still, or raise Refused."""
    rel = status(shot).get("still")
    if not rel:
        raise Refused(f"shot {shot.get('id')} has no approved still (status.still is empty). Run keyframes and approve a still first.")
    p = project.path(rel)
    if not os.path.isfile(p):
        raise Refused(f"shot {shot.get('id')}: status.still points at {rel}, which does not exist")
    return p


def shot_seconds(shot):
    try:
        return float(shot.get("duration_ms")) / 1000.0
    except (TypeError, ValueError):
        return 0.0


# ---------------------------------------------------------------- motion prompt

def _clean_motion(text):
    t = (text or "").strip()
    t = re.sub(r"^\s*subject\s*:\s*", "", t, flags=re.I)
    return t.strip().rstrip(".")


def motion_is_none(shot):
    m = _clean_motion((shot.get("visual") or {}).get("motion"))
    return m.lower() in ("", "none", "no motion", "nothing", "still")


def build_prompt(shot, speed="normal", energy="steady"):
    """Motion-only prompt for image to video: subject motion, one camera move, speed and energy. No scene, no text."""
    if speed not in SPEED_WORDS:
        raise BadUsage(f"--speed is one of {', '.join(SPEED_WORDS)}")
    if energy not in ENERGY_WORDS:
        raise BadUsage(f"--energy is one of {', '.join(ENERGY_WORDS)}")
    v = shot.get("visual") or {}
    cam = v.get("camera") or "locked"
    if cam not in CAMERA_WORDS:
        raise BadUsage(f"shot {shot.get('id')}: camera '{cam}' is not one of {', '.join(CAMERA_WORDS)}")
    motion = _clean_motion(v.get("motion"))
    parts = []
    if motion_is_none(shot):
        parts.append("Only small natural ambient motion; the subject holds its position")
    else:
        parts.append(motion[:1].upper() + motion[1:])
    cam_text = CAMERA_WORDS[cam]
    if cam not in ("locked", "handheld"):
        cam_text = cam_text.replace("the camera ", f"the camera {CAMERA_SPEED[speed]} ", 1)
    parts.append(cam_text[:1].upper() + cam_text[1:])
    parts.append(f"Movement at {SPEED_WORDS[speed]}, {ENERGY_WORDS[energy]}")
    return ". ".join(parts) + "."


def _words(text):
    # split on spaces and punctuation only, so Bengali and Hindi words keep their vowel signs
    out = []
    for w in re.findall(r"[^\s.,;:!?()\[\]{}\"'“”«»/\\|—–\-।]+", unicodedata.normalize("NFC", text or "").lower()):
        if w.isdigit():
            continue
        if len(w) > 2 and w not in STOP:
            out.append(w)
    return out


def lint(prompt, shot):
    """Problems with a motion prompt, as a list of plain sentences. Empty when it passes."""
    problems = []
    p = prompt or ""
    if not p.strip():
        return ["the prompt is empty"]
    v = shot.get("visual") or {}
    # 1. on-screen text: text goes in the edit, never in the generation
    scrubbed = NEGATED_TEXT.sub(" ", p)
    m = TEXT_RX.search(scrubbed)
    if m:
        problems.append(f"asks for on-screen text ('{m.group(0)}'); text is added in the edit, never generated")
    if re.search(r"[\"“”«»„]", scrubbed) or re.search(r"(^|\s)'[^']{2,}'", scrubbed):
        problems.append("contains quoted words, which a model may render as text; remove the quotes")
    ost = (shot.get("on_screen_text") or {}).get("text") if isinstance(shot.get("on_screen_text"), dict) else None
    if ost and ost.strip() and ost.strip().lower() in p.lower():
        problems.append("contains the shot's on-screen text; it is added in the edit")
    # 2. one camera move
    fams = [f for f, rx in MOVE_FAMILIES.items() if re.search(rx, p, re.I)]
    if len(fams) > 1:
        problems.append(f"names more than one camera move ({', '.join(fams)}); keep one move per shot")
    # 3. scene re-description: the still already fixes subject, scene and style
    motion_words = set(_words(_clean_motion(v.get("motion"))))
    scene_words = set(_words(v.get("first_frame"))) | set(_words(v.get("description")))
    pw = _words(p)
    scene_hits = [w for w in pw if w in scene_words and w not in motion_words]
    motion_hits = [w for w in pw if w in motion_words]
    if len(scene_hits) > max(len(motion_hits), 3):
        problems.append(f"re-describes the scene ({len(scene_hits)} scene words against {len(motion_hits)} motion words: "
                        f"{', '.join(sorted(set(scene_hits))[:8])}); the still already fixes subject, scene and style")
    return problems
