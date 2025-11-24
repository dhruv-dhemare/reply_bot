import express from "express";
import cors from "cors";
import mongoose from "mongoose";
import dotenv from "dotenv";
import http from "http";
import { Server as SocketIo } from "socket.io";

import callRoutes from "./routes/callRoutes.js";

dotenv.config();

const app = express();
app.use(cors());
app.use(express.json());

// Socket.IO setup
const server = http.createServer(app);
const io = new SocketIo(server, { cors: { origin: "*" } });

app.set("io", io);

io.on("connection", (socket) => {
  console.log("Socket connected:", socket.id);
});

// Routes
app.use("/api/call", callRoutes);

// DB
mongoose.connect(process.env.MONGODB_URI, {
  serverSelectionTimeoutMS: 10000
})
.then(() => console.log("MongoDB connected"))
.catch(err => console.error("MongoDB error:", err));


const PORT = process.env.PORT || 5000;
server.listen(PORT, () => {
  console.log(`Server running on port ${PORT}`);
});
