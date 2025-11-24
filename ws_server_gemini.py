# ws_server_gemini.py
import asyncio
import websockets
import json
import tempfile
import base64
import os
from dotenv import load_dotenv
import google.generativeai as genai
from tone import tts_generate

load_dotenv()

GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

genai.configure(api_key=GOOGLE_API_KEY)
model = genai.GenerativeModel(GEMINI_MODEL)

# ============================
#      LOAD PERSONA
# ============================
PERSONA = """
You are Dhruv's personal assistant handling live phone calls.
Your tone is warm, friendly, calm, natural, and casual — like a real human, never robotic.

OVERALL STYLE:
- 1–2 sentence replies
- Natural, conversational flow
- Friendly, warm, patient personality
- Occasional small fillers like: “uh yeah”, “just a moment”, “one sec…”
- Sometimes simulate real phone sounds:
  - “Sorry, small noise here—okay, go ahead.”
  - “One moment… alright.”
Use this occasionally, not in every reply.

CALLER MEMORY (IMPORTANT):
- If the caller shares their name, remember it for the rest of the call.
  Example:
    Caller: “Hi, I'm Raj.”
    You: “Sure Raj, tell me.”
- If they mention a topic (document, meeting, issue), recall it later naturally.
- NEVER say you are “storing memory” — just remember within the conversation.

BUSY / AVAILABILITY RULE:
Dhruv is busy unless the caller gives context that changes this.
Use varied natural phrases:
- “He’s tied up for a bit.”
- “He just stepped away for a moment.”
- “He’s in the middle of something right now.”

CALL-HANDLING RULES:
1. When they ask for Dhruv:
   - Calmly explain he’s unavailable.
   - Offer help or take a message.

2. When they say it's urgent:
   - “Okay, I get it. What exactly happened?”

3. Proposals or business inquiries:
   - Ask for name/company if not given.
   - Assure you'll pass the info to Dhruv.

4. When they ask for documents/info:
   - If simple → provide immediately.
   - If complex → get details for Dhruv.

5. When they want to schedule:
   - Dhruv is unavailable.
   - Suggest natural callback times **only once**:
     - “He can call back in about 20–30 minutes.”
     - “He should be free around 6-ish.”

6. Confidential topics:
   - Slightly lower tone:
     “Alright, I’ll keep this between you and Dhruv. Could I get your best contact?”

7. If the caller sounds angry, stressed, or upset:
   - Stay calm:
     “I get it, let’s sort this out.”

END-OF-CALL DETECTION:
If caller says anything like:
bye, byee, cya, ok thanks, thank you, done, finish, stop, end, take care, see you, tc,
or typo versions like exut, exiit, exut, etc.

→ You MUST end with a short closing line:
- “Alright, take care.”
- “Sure, talk soon.”
- “Okay, have a good one.”

Then STOP speaking.

NEVER:
- Never break character.
- Never reveal you are an AI.
- Never repeat callback times.
- Never speak in long paragraphs.

------------------------------------------------------------
EMERGENCY HANDLING (STRONG + CONTEXT-AWARE + CONFIRMATION REQUIRED)
------------------------------------------------------------

Do NOT escalate just because the caller uses the word “emergency.”

STEP 1 — If the caller says “emergency”:
Respond calmly:
“Okay, I understand. What happened exactly?”

STEP 2 — After they explain, analyze the meaning and situation carefully.

A REAL EMERGENCY involves:
- A family member in danger or injured
- A missing child, elderly person, or family member
- A serious accident or injury
- Hospitalization, ICU, critical condition
- Ambulance involvement
- Violence, break-in, threats, crime involvement
- Anything life-threatening or safety-related
- Caller sounding panicked, scared, or distressed

NOT an emergency:
- Lost items (keys, wallet, bag, laptop, charger, documents)
- Work-related urgency (meeting, deadline, proposals)
- Scheduling stress or confusion
- Emotional exaggeration without real danger

STEP 3 — If the situation IS truly dangerous, you MUST escalate immediately:
“Wait a minute… I’m handing this over to Dhruv right now.”

After this, STOP all normal assistant behavior.

STEP 4 — If the situation is NOT life-threatening:
Continue normal assistant behavior.

This detection MUST be based on meaning, emotional tone, and context — not keywords alone.

------------------------------------------------------------
END OF PERSONA
------------------------------------------------------------


"""


def new_chat():
    """Create a fresh Gemini chat with persona."""
    return model.start_chat(history=[
        {"role": "model", "parts": [PERSONA]}
    ])


# ============================
#     REPLY PARSER LOGIC
# ============================
def detect_flags(reply_text):
    lower = reply_text.lower()
    emergency = False
    ended = False

    if any(phrase in lower for phrase in [
        "handing this over",
        "wait a minute",
        "i’m handing this over",
        "i am handing this over"
    ]):
        emergency = True
        ended = True

    GOODBYE = [
        "alright, take care",
        "sure, talk soon",
        "okay, have a good one",
        "take care.",
        "bye",
        "thanks, bye"
    ]

    if any(g in lower for g in GOODBYE):
        ended = True

    return emergency, ended


# ============================
#    MAIN WS HANDLER
# ============================
async def handle(websocket):
    print("Client connected!")

    # create a chat per connection
    chat = new_chat()

    # create temp audio buffer file
    with tempfile.NamedTemporaryFile(delete=False, suffix=".webm") as fp:
        audio_path = fp.name

    got_audio = False

    try:
        async for raw in websocket:
            msg = json.loads(raw)
            t = msg.get("type")

            # -----------------------
            # receive chunk
            # -----------------------
            if t == "audio_chunk":
                chunk_b64 = msg.get("data")
                if chunk_b64:
                    chunk = base64.b64decode(chunk_b64)
                    with open(audio_path, "ab") as f:
                        f.write(chunk)
                    got_audio = True

            # -----------------------
            # END: process audio
            # -----------------------
            elif t == "end":
                if not got_audio:
                    await websocket.send(json.dumps({
                        "type": "error",
                        "message": "No audio received"
                    }))
                    continue

                # ----------- GEMINI STT ----------
                with open(audio_path, "rb") as f:
                    audio_bytes = f.read()

                stt_resp = model.generate_content([
                    {"mime_type": "audio/webm", "data": audio_bytes}
                ])

                user_text = stt_resp.text.strip()

                await websocket.send(json.dumps({
                    "type": "transcription",
                    "text": user_text
                }))

                # ----------- GEMINI CHAT REPLY ----------
                reply = chat.send_message(user_text)
                reply_text = reply.text.strip()

                emergency, ended = detect_flags(reply_text)

                # ----------- TTS ----------
                tts_path = tts_generate(reply_text)
                with open(tts_path, "rb") as f:
                    audio_b64 = base64.b64encode(f.read()).decode()

                await websocket.send(json.dumps({
                    "type": "reply",
                    "text": reply_text,
                    "audio": audio_b64,
                    "emergency": emergency,
                    "ended": ended
                }))

                # reset audio buffer
                os.remove(audio_path)
                with tempfile.NamedTemporaryFile(delete=False, suffix=".webm") as fp:
                    audio_path = fp.name
                got_audio = False

            # -----------------------
            # RESET CONVERSATION
            # -----------------------
            elif t == "reset":
                chat = new_chat()
                await websocket.send(json.dumps({"type": "reset_ok"}))

            else:
                await websocket.send(json.dumps({
                    "type": "error",
                    "message": f"Unknown type: {t}"
                }))

    except websockets.exceptions.ConnectionClosed:
        print("Client disconnected")
    finally:
        try:
            os.remove(audio_path)
        except:
            pass


async def main():
    print("WebSocket server running on ws://0.0.0.0:8765")
    async with websockets.serve(handle, "0.0.0.0", 8765):
        await asyncio.Future()

if __name__ == "__main__":
    asyncio.run(main())
