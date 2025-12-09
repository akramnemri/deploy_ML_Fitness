// backend-node/src/models/User.ts
import mongoose, { Schema, Document } from "mongoose";

export interface IUser extends Document {
  firstName: string;
  lastName: string;
  email: string;
  password?: string;
  emailVerified?: Date;
  image?: string;

  // Goals
  watergoal?: number;
  stepgoal?: number;
  sleepgoal?: number;
  caloriegoal?: number;
  weightgoal?: number;
  workoutgoal?: number;
  Proteingoal?: number;
  Carbsgoal?: number;
  Fatgoal?: number;

  // Profile
  age?: number;
  heightCm?: number;
  weightKg?: number;
  gender?: "male" | "female";
  goals?: string[];
  workoutFrequencyPerWeek?: number;
  preferredWorkout?: string[];

  createdAt: Date;
  updatedAt: Date;
}

const UserSchema = new Schema<IUser>(
  {
    firstName: { type: String, required: true },
    lastName: { type: String, required: true },
    email: { type: String, required: true, unique: true, lowercase: true },
    password: { type: String },
    emailVerified: { type: Date },
    image: { type: String },

    // Goals
    watergoal: { type: Number },
    stepgoal: { type: Number },
    sleepgoal: { type: Number },
    caloriegoal: { type: Number },
    weightgoal: { type: Number },
    workoutgoal: { type: Number },
    Proteingoal: { type: Number },
    Carbsgoal: { type: Number },
    Fatgoal: { type: Number },

    // Profile
    age: { type: Number },
    heightCm: { type: Number },
    weightKg: { type: Number },
    gender: { type: String, enum: ["male", "female"] },
    goals: { type: [String] },
    workoutFrequencyPerWeek: { type: Number },
    preferredWorkout: { type: [String] },
  },
  { timestamps: true }
);

export default mongoose.model<IUser>("User", UserSchema);