import express from "express";
import { startCall, handleMessage } from "../controllers/callController.js";

const router = express.Router();

router.post("/start", startCall);
router.post("/message", handleMessage);

export default router;
