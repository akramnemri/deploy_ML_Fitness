// backend-node/src/server.ts
import express from "express";
import cors from "cors";
import connectDB from "./config/db";
import authRoutes from "./routes/auth";

const app = express();
connectDB();

app.use(cors());
app.use(express.json());

app.use("/api/auth", authRoutes);

const PORT = process.env.PORT || 5001;
app.listen(PORT, () => console.log(`Auth server running on port ${PORT}`));