import axios from "axios";
import CallLog from "../models/CallLog.js";

async function askPythonBot(message) {
  const res = await axios.post("http://127.0.0.1:7000/message", {
    message
  });
  return res.data;
}

// --------------------------
// START CALL
// --------------------------
export async function startCall(req, res) {
  try {
    await axios.post("http://127.0.0.1:7000/reset");

    const call = await CallLog.create({
      callerName: req.body.callerName,
      transcript: [],
      emergency: false,
      startedAt: new Date(),
      metadata: req.body.metadata || {}
    });

    return res.json({ callId: call._id });
  } catch (err) {
    console.error("StartCall Error:", err);
    return res.status(500).json({ error: "Error creating call" });
  }
}

// --------------------------
// HANDLE MESSAGE
// --------------------------
export async function handleMessage(req, res) {
  try {
    const { callId, message } = req.body;

    const call = await CallLog.findById(callId);
    if (!call) return res.status(404).json({ error: "Call not found" });

    // 🟢 BLOCK FUTURE MESSAGES IF CALL IS ALREADY ENDED
    if (call.endedAt) {
      return res.json({
        reply: "This call has already ended.",
        emergency: call.emergency,
        ended: true
      });
    }

    // Save user message
    call.transcript.push({ role: "user", text: message });

    // Ask AI bot
    const { reply, emergency, ended } = await askPythonBot(message);

    call.transcript.push({ role: "assistant", text: reply });

    // 🛑 AUTO END: If emergency or goodbye
    if (emergency || ended) {
      call.endedAt = new Date();
      call.durationSeconds = Math.round((call.endedAt - call.startedAt) / 1000);

      if (emergency) call.emergency = true;

      await call.save();

      // Emit WS event
      req.app.get("io").emit("call-ended", {
        callId: call._id,
        emergency,
        duration: call.durationSeconds
      });

      return res.json({
        reply,
        emergency,
        ended: true,
        callId: call._id,
        transcript: call.transcript
      });
    }

    // Normal save
    await call.save();

    return res.json({
      reply,
      emergency,
      ended,
      callId: call._id,
      transcript: call.transcript
    });

  } catch (err) {
    console.error(err);
    return res.status(500).json({ error: "Error handling message" });
  }
}

