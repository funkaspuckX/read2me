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

CHARACTERS = [
    "an exhausted detective",
    "a rogue android",
    "a retired wizard",
    "a curious botanist",
    "a night-shift archivist",
    "a smug cartographer",
    "a half-asleep lighthouse keeper",
    "a disgraced clockmaker",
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
]

DISCOVERIES = [
    "{actor} pried open a loose panel and spotted {obj}.",
    "Right beside {actor}'s boot lay {obj}, still warm to the touch.",
    "A vending slot clattered open on its own and dropped {obj}.",
    "Tucked behind a peeling poster, {actor} found {obj}.",
    "When the reflection blinked late, {actor} noticed {obj} resting on the ledge.",
    "A stray crow hopped in, dropped {obj}, and stared expectantly.",
]

COMPLICATIONS = [
    "Before {actor} could pocket {obj}, heavy footsteps stopped outside.",
    "The moment {actor} touched {obj}, every exit sign pointed inward.",
    "A whisper came through the vents, asking for {obj} by name.",
    "Someone had already chalked a circle around {obj}—and the chalk was still damp.",
    "The lights dipped to amber, and {obj} began humming in answer to something far below.",
    "A second copy of {obj} slid neatly under the door.",
]

ACTIONS = [
    "{actor} wrapped {obj} in a sleeve and slipped toward the service stairs.",
    "Ignoring the warning sign, {actor} held {obj} up to the nearest scanner.",
    "{actor} traded a quick look with a silent bystander and bolted for the side exit.",
    "Moving carefully, {actor} set {obj} on the counter and listened for the click.",
    "{actor} sketched the markings from {obj} onto a receipt before moving on.",
    "With a quiet sigh, {actor} followed the faint pull of {obj} down the corridor.",
]

TRANSITIONS = [
    "Three minutes later, the shortcut emptied straight into {setting}.",
    "Behind the unlocked hatch waited a narrow ramp leading into {setting}.",
    "When the elevator doors finally parted, {actor} was standing in {setting}.",
    "A gust of cold air slammed the door shut, and the corridor opened into {setting}.",
    "Following the chalk arrows carried {actor} directly into {setting}.",
    "One turn past the stairwell, the walls gave way to {setting}.",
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


def run_endless_phrase_story() -> None:
    recent: deque[str] = deque(maxlen=16)
    state = {
        "actor": pick_fresh(CHARACTERS, recent),
        "setting": pick_fresh(SETTINGS, recent),
        "obj": pick_fresh(OBJECTS, recent),
    }

    # Rotating cycle of story beats so the plot keeps moving without concluding
    beats = ["discovery", "atmosphere", "complication", "action", "transition"]
    step = 0

    #print("Press Enter for the next line, or type q and press Enter to quit.\n")
    #print(f"After midnight, {state['actor']} stood waiting in {state['setting']}.")

    voice = PiperVoice.load("en_US-lessac-medium.onnx")

    syn_config = SynthesisConfig(
            volume=0.8,
            normalize_audio=False,
            )

    while True:
        #if input().strip().lower() == "q":
        #    break

        beat = beats[step % len(beats)]
        step += 1

        if beat == "discovery":
            state["obj"] = pick_fresh(OBJECTS, recent)
            template = pick_fresh(DISCOVERIES, recent)
        elif beat == "atmosphere":
            template = pick_fresh(SENSORY_DETAILS, recent)
        elif beat == "complication":
            template = pick_fresh(COMPLICATIONS, recent)
        elif beat == "action":
            template = pick_fresh(ACTIONS, recent)
        else:
            state["setting"] = pick_fresh(SETTINGS, recent)
            if random.random() < 0.35:
                state["actor"] = pick_fresh(CHARACTERS, recent)
            template = pick_fresh(TRANSITIONS, recent)

        readme = template.format(**state)
        type_line(readme)
        with sd.RawOutputStream(
                samplerate=voice.config.sample_rate,
                channels=1,
                dtype="int16"
        ) as stream:
            if hasattr(voice, "synthesize_stream_raw"):
                chunks = voice.synthesize_stream_raw(readme)
            else:
                chunks = voice.synthesize(readme, syn_config=syn_config)
            for chunk in chunks:
                raw = chunk if isinstance(chunk, (bytes, bytearray)) else chunk.audio_int16_bytes
                stream.write(raw)


if __name__ == "__main__":
    run_endless_phrase_story()