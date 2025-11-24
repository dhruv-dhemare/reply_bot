import mongoose from "mongoose";

const TurnSchema = new mongoose.Schema({
  role: { type: String, enum: ["user", "assistant"], required: true },
  text: { type: String, required: true },
  time: { type: Date, default: Date.now }
}, { _id: false });

const CallLogSchema = new mongoose.Schema({
  callerName: { type: String },
  transcript: { type: [TurnSchema], default: [] },
  emergency: { type: Boolean, default: false },
  startedAt: { type: Date, default: Date.now },
  endedAt: { type: Date },
  durationSeconds: { type: Number },
  metadata: { type: Object, default: {} }
});

export default mongoose.model("CallLog", CallLogSchema);
