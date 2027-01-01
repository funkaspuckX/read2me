import wave
import sys
from piper_tts import PiperVoice, SynthesisConfig
import random
import time
import sounddevice as sd
import soundfile as sf
from pathlib import Path
import numpy as np

from collections import deque

PRONOUN_SETS = {
    "m": ("he", "him", "his", "himself"),
    "f": ("she", "her", "her", "herself"),
    "n": ("they", "them", "their", "themself"),
}

# Each character is (identity phrase, pronoun set key)
CHARACTERS = [
    ("an exhausted detective", "m"),
    ("a rogue android", "n"),
    ("a retired wizard", "m"),
    ("a curious botanist", "f"),
    ("a night-shift archivist", "f"),
    ("a smug cartographer", "m"),
    ("a half-asleep lighthouse keeper", "m"),
    ("a disgraced clockmaker", "m"),
    ("an insomniac radio host", "f"),
    ("a retired safecracker", "m"),
    ("a teenage ghost", "n"),
    ("a meticulous forger", "f"),
    ("a sleepwalking auctioneer", "m"),
    ("a night-shift projectionist", "f"),
    ("an apologetic pickpocket", "m"),
]

SETTINGS = [
    "a neon-lit subway station",
    "a drifting space station",
    "an ancient flooded library",
    "a roadside diner during a blizzard",
    "a rooftop greenhouse above the fog",
    "an abandoned ferry terminal",
    "a quiet observatory after midnight",
    "a narrow alley lined with humming vending machines",
    "a decommissioned planetarium",
    "a laundromat open only at 3 a.m.",
    "an aquarium after closing",
    "a subway car stranded between stations",
    "a wind tunnel testing facility",
    "an old carousel in a closed amusement park",
]

OBJECTS = [
    "a glowing brass key",
    "a cracked pocket watch running backward",
    "a cassette tape labeled with tomorrow's date",
    "a damp envelope sealed in green wax",
    "a glass vial full of drifting sparks",
    "a folded transit map with an extra station",
    "a silver whistle that makes no sound",
    "a photograph that keeps changing slightly",
    "a compass that points to regret",
    "a ticket punched for a train that never arrived",
    "a reel of film with one missing frame",
    "a handwritten ledger of impossible debts",
    "a humming tuning fork wrapped in velvet",
    "a bundle of unsent letters tied with red string",
]

SENSORY_DETAILS = [
    "The air smelled faintly of ozone and wet wool.",
    "A distant siren rose, hit a flat note, and cut off mid-breath.",
    "Condensation traced slow crooked paths down the nearest window.",
    "Somewhere overhead, a loose cable tapped a steady rhythm.",
    "Every clock in sight quietly disagreed by four minutes.",
    "The floor vibrated like a train passing three stories down.",
    "A warm draft pushed dust across the tiles against the wind.",
    "The overhead light buzzed louder whenever anyone spoke.",
    "A loose hinge complained whenever the draft found it.",
    "Somewhere a radiator knocked twice, paused, and knocked again.",
    "The air tasted like pennies and old paper.",
    "A moth pressed itself flat against the nearest bulb.",
    "Footsteps echoed from a floor that wasn't there.",
]

OPENINGS = [
    "After midnight, {actor} stood waiting in {setting}.",
    "The last train had gone, and {actor} remained in {setting}.",
    "{actor} had been told the story would start in {setting}, and it had.",
    "Rain started at {setting}, and {actor} had nowhere left to go.",
]

DISCOVERIES = [
    "{actor} pried open a loose panel and spotted {obj}.",
    "Right beside {poss} boot lay {obj}, still warm to the touch.",
    "A vending slot clattered open on its own and dropped {obj} at {poss} feet.",
    "{Subj} found {obj} tucked behind a peeling poster.",
    "When the reflection blinked late, {subj} noticed {obj} resting on the ledge.",
    "A stray crow hopped in, dropped {obj}, and stared at {tobj} expectantly.",
    "{Subj} spotted {obj} glinting beneath the third stair.",
    "Something in the lost-and-found box gave a small shudder; inside was {obj}.",
    "From inside {obj}, a folded note slid out addressed to {tobj}.",
    "{Subj} pried open a loose panel and found {obj} humming faintly.",
]

ENCOUNTERS = [
    "A stranger in a gray coat nodded once at {subj} and kept walking.",
    "Two figures arguing in a dead language fell silent the moment {subj} approached.",
    "A child selling maps pressed a folded one into {poss} hand without being asked.",
    "Someone wearing {poss} own face sat reading at the corner table.",
    "A vendor called out {obj} by name before {subj} had even asked.",
    "A lost dog trotted up, looked {subj} over, and lay down across {poss} path.",
]

COMPLICATIONS = [
    "Before {subj} could pocket {obj}, heavy footsteps stopped outside.",
    "The moment {subj} touched {obj}, every exit sign pointed inward.",
    "A whisper came through the vents, calling {tobj} by name.",
    "Someone had already chalked a circle around {obj}—and the chalk was still damp.",
    "The lights dipped to amber, and {obj} began humming in answer to something far below.",
    "A second copy of {obj} slid neatly under the door.",
    "{Poss} reflection in the window kept walking two steps behind {tobj}.",
    "{Subj} heard {poss} own footsteps echoing from the wrong direction.",
]

ACTIONS = [
    "{Subj} wrapped {obj} in a sleeve and slipped toward the service stairs.",
    "Ignoring the warning sign, {subj} held {obj} up to the nearest scanner.",
    "{Subj} traded a quick look with a silent bystander and bolted for the side exit.",
    "Moving carefully, {subj} set {obj} on the counter and listened for the click.",
    "{Subj} sketched the markings from {obj} onto a receipt before moving on.",
    "With a quiet sigh, {subj} followed the faint pull of {obj} down the corridor.",
    "{Subj} pocketed {obj} and pretended not to notice the cameras tracking {tobj}.",
    "{Subj} slid {obj} into a coat pocket and checked the exits twice.",
    "Before the lights flickered again, {subj} tucked {obj} beneath {poss} jacket.",
]

REVELATIONS = [
    "The margin of {poss} ticket was scrawled with a warning dated tomorrow.",
    "{Subj} finally understood why every clock in the place ran four minutes slow.",
    "The final page of {poss} journal described this exact moment.",
    "Every photograph on the wall had {tobj} in it—taken tomorrow.",
    "The {obj} wasn't an object at all, but a key.",
    "{Subj} recognized the handwriting on the envelope: it was {poss} own, dated next week.",
]

TRANSITIONS = [
    "Three minutes later, the shortcut emptied straight into {setting}.",
    "Behind the unlocked hatch waited a narrow ramp leading into {setting}.",
    "When the elevator doors finally parted, {subj} was standing in {setting}.",
    "A gust of cold air slammed the door shut, and the corridor opened into {setting}.",
    "Following the chalk arrows carried {subj} directly into {setting}.",
    "One turn past the stairwell, the walls gave way to {setting}.",
    "The stairwell exhaled a draft that smelled of rain, opening into {setting}.",
    "{Subj} pushed through a curtain of beads into {setting}.",
    "Past the last turnstile, {subj} stepped into {setting}.",
]

def type_line(line: str, char_delay: float = 0.03, line_pause: float = 0.8) -> None:
    """Prints a single line character by character, then pauses."""
    for char in line:
        print(char, end="", flush=True)
        time.sleep(char_delay)
    print()
    time.sleep(line_pause)


def pick_fresh(pool: list[str], recent: deque[str]) -> str:
    choices = [item for item in pool if item not in recent] or pool
    chosen = random.choice(choices)
    recent.append(chosen)
    return chosen


def apply_actor(state: dict, entry: tuple) -> None:
    phrase, pronoun_key = entry
    subj, tobj, poss, selfp = PRONOUN_SETS[pronoun_key]
    state.update(
        actor=phrase,
        subj=subj,
        Subj=subj.capitalize(),
        tobj=tobj,
        Tobj=tobj.capitalize(),
        poss=poss,
        Poss=poss.capitalize(),
        self=selfp,
    )


_voice = None
_syn_config = SynthesisConfig(
        volume=0.8,
        normalize_audio=False,
        )


def speak(text: str) -> None:
    """Speaks text aloud using the Piper voice, loading it lazily on first call."""
    global _voice
    if _voice is None:
        _voice = PiperVoice.load("en_US-lessac-medium.onnx")
    with sd.RawOutputStream(
            samplerate=_voice.config.sample_rate,
            channels=1,
            dtype="int16"
    ) as stream:
        if hasattr(_voice, "synthesize_stream_raw"):
            chunks = _voice.synthesize_stream_raw(text)
        else:
            chunks = _voice.synthesize(text, syn_config=_syn_config)
        for chunk in chunks:
            raw = chunk if isinstance(chunk, (bytes, bytearray)) else chunk.audio_int16_bytes
            stream.write(raw)


def run_endless_phrase_story() -> None:
    recent: deque[str] = deque(maxlen=16)
    state = {
        "setting": pick_fresh(SETTINGS, recent),
        "obj": pick_fresh(OBJECTS, recent),
    }
    apply_actor(state, pick_fresh(CHARACTERS, recent))

    # Rotating cycle of story beats so the plot keeps moving without concluding
    beats = ["discovery", "atmosphere", "encounter", "complication",
             "action", "revelation", "transition"]
    step = 0

    opening = pick_fresh(OPENINGS, recent).format(**state)
    type_line(opening)
    speak(opening)

    while True:
        beat = beats[step % len(beats)]
        step += 1

        if beat == "discovery":
            state["obj"] = pick_fresh(OBJECTS, recent)
            template = pick_fresh(DISCOVERIES, recent)
        elif beat == "atmosphere":
            template = pick_fresh(SENSORY_DETAILS, recent)
        elif beat == "encounter":
            template = pick_fresh(ENCOUNTERS, recent)
        elif beat == "complication":
            template = pick_fresh(COMPLICATIONS, recent)
        elif beat == "action":
            template = pick_fresh(ACTIONS, recent)
        elif beat == "revelation":
            template = pick_fresh(REVELATIONS, recent)
        else:
            state["setting"] = pick_fresh(SETTINGS, recent)
            if random.random() < 0.35:
                apply_actor(state, pick_fresh(CHARACTERS, recent))
            template = pick_fresh(TRANSITIONS, recent)

        readme = template.format(**state)
        type_line(readme)
        speak(readme)


if __name__ == "__main__":
    run_endless_phrase_story()
