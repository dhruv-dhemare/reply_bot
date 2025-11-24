import { GoogleGenerativeAI } from "@google/generative-ai";
import dotenv from "dotenv";
dotenv.config();

const genAI = new GoogleGenerativeAI(process.env.GOOGLE_API_KEY);
const MODEL = process.env.GEMINI_MODEL || "gemini-2.5-flash";

export async function getReplyFromGemini(message, history = []) {
  try {
    const model = genAI.getGenerativeModel({ model: MODEL });
    const chat = model.startChat({ history });
    const result = await chat.sendMessage(message);

    // Extract text safely
    const text = result?.response?.text ? result.response.text() : "";
    return text;
  } catch (err) {
    console.error("Gemini error:", err);
    return "Sorry, I couldn't process that right now.";
  }
}
