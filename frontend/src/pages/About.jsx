import React from "react";
import { motion } from "framer-motion";

const points = [
  "Hybrid NLP intent classifier with urgent keyword override",
  "Structured disaster knowledge base for before, during, and after guidance",
  "Simulated location alerts for India-focused demos",
  "English and Hindi response support",
  "FastAPI REST backend and React Vite frontend",
];

export default function About() {
  return (
    <section className="mx-auto w-full max-w-5xl px-4 py-14">
      <motion.div initial={{ opacity: 0, y: 18 }} animate={{ opacity: 1, y: 0 }} className="space-y-6">
        <p className="inline-flex rounded-md border border-teal-300/40 bg-teal-300/10 px-3 py-2 text-sm font-semibold text-teal-100">
          Built for emergency awareness demos
        </p>
        <h1 className="text-4xl font-black text-white">About the project</h1>
        <p className="max-w-3xl text-lg leading-8 text-slate-200">
          DisasterAware AI combines a trainable intent classifier, a structured safety knowledge system, and a responsive chat interface for fast natural disaster guidance.
        </p>
        <div className="grid gap-4 sm:grid-cols-2">
          {points.map((point) => (
            <div key={point} className="rounded-lg border border-white/[0.12] bg-white/10 p-5 backdrop-blur-xl">
              <p className="font-semibold text-slate-100">{point}</p>
            </div>
          ))}
        </div>
        <p className="rounded-lg border border-amber-300/30 bg-amber-300/10 p-5 leading-7 text-amber-50">
          This app provides awareness guidance and simulated alerts. In a real emergency, call 112 in India and follow verified instructions from local authorities.
        </p>
      </motion.div>
    </section>
  );
}
