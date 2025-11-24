import os
import tempfile
import subprocess
from dotenv import load_dotenv
from elevenlabs import ElevenLabs

load_dotenv()

API_KEY = os.getenv("ELEVENLABS_API_KEY")
VOICE_ID = os.getenv("VOICE_ID")

client = ElevenLabs(api_key=API_KEY)

def speak(text):
    audio = client.text_to_speech.convert(
        text=text,
        voice_id=VOICE_ID,
        model_id="eleven_multilingual_v2",
    )

    # Save audio temporarily
    with tempfile.NamedTemporaryFile(delete=False, suffix=".mp3") as f:
        for chunk in audio:
            f.write(chunk)
        filepath = f.name

    # Play instantly using ffplay
    subprocess.run(
        ["ffplay", "-nodisp", "-autoexit", filepath],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL
    )

# TEST
speak("""
      Hey, it's me. Just checking if this voice sounds natural or not.
Honestly, I'm curious how close this sounds to my real tone.

Alright, let's try something a bit more expressive.

So… imagine I walk into a room and say,
“Bro, you won't believe what just happened!”
*Pause*
That's the excited version.

Now here's the calm version:
“Hey, I just wanted to give you a quick update. Nothing urgent.”

And a questioning tone:
“Are you sure that's the right file?
Because it doesn't look right to me.”

Let's try something more emotional.
“Look, I know things have been stressful,
but honestly… everything's going to be okay.”

Now speed variation:
“Okay-okay-okay, listen, I think I figured it out!”
*Short pause*
“Wait… never mind.”

Here's a bit of a story:
“So today started like any other day, right?
But suddenly, out of nowhere, this random guy comes up to me
and starts asking the weirdest questions.
And I'm just standing there like… bro, what?”

And finally, casual outro:
“Alright, that's enough testing for now.
If this sounds good, then… damn, the clone is actually working.”
""")
