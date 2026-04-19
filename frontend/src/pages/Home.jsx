import React from "react";
import { motion } from "framer-motion";
import { Link } from "react-router-dom";

const readiness = ["Earthquake", "Flood", "Cyclone", "Landslide", "Heatwave"];

export default function Home() {
  return (
    <section className="mx-auto grid min-h-[calc(100vh-73px)] w-full max-w-7xl items-center gap-8 px-4 py-8 lg:grid-cols-[1.05fr_0.95fr]">
      <motion.div initial={{ opacity: 0, y: 18 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.55 }}>
        <p className="mb-4 inline-flex rounded-md border border-teal-300/40 bg-teal-300/10 px-3 py-2 text-sm font-semibold text-teal-100">
          AI safety assistant for rapid disaster awareness
        </p>
        <h1 className="max-w-3xl text-4xl font-black leading-tight text-white sm:text-5xl lg:text-6xl">
          Ask clearly. Act quickly. Stay safer when every minute matters.
        </h1>
        <p className="mt-5 max-w-2xl text-lg leading-8 text-slate-200">
          Get emergency steps, before/during/after safety guidance, and simulated local alerts in English or Hindi.
        </p>
        <div className="mt-8 flex flex-wrap gap-3">
          <Link to="/chat" className="rounded-lg bg-teal-300 px-5 py-3 font-bold text-slate-950 transition hover:bg-teal-200">
            Open Chatbot
          </Link>
          <Link to="/about" className="rounded-lg border border-white/20 px-5 py-3 font-bold text-white transition hover:bg-white/10">
            About Project
          </Link>
        </div>
      </motion.div>

      <motion.div
        initial={{ opacity: 0, scale: 0.96 }}
        animate={{ opacity: 1, scale: 1 }}
        transition={{ duration: 0.65, delay: 0.08 }}
        className="overflow-hidden rounded-lg border border-white/15 bg-white/10 shadow-2xl backdrop-blur-2xl"
      >
        <img
          src="https://images.unsplash.com/photo-1500530855697-b586d89ba3ee?auto=format&fit=crop&w=1200&q=80"
          alt="Mountain valley under dramatic weather"
          className="h-44 w-full object-cover"
        />
        <div className="border-b border-white/10 bg-white/10 px-5 py-4">
          <p className="text-sm font-semibold text-teal-100">Live readiness console</p>
        </div>
        <div className="space-y-4 p-5">
          {readiness.map((item, index) => (
            <motion.div
              key={item}
              initial={{ opacity: 0, x: 16 }}
              animate={{ opacity: 1, x: 0 }}
              transition={{ delay: 0.15 + index * 0.08 }}
              className="rounded-lg border border-white/10 bg-[#111c1a]/75 p-4"
            >
              <div className="flex items-center justify-between gap-4">
                <span className="font-semibold text-white">{item}</span>
                <span className="rounded-md bg-teal-300/15 px-3 py-1 text-sm text-teal-100">Guidance ready</span>
              </div>
              <div className="mt-3 h-2 overflow-hidden rounded-full bg-white/10">
                <div className="h-full rounded-full bg-teal-300" style={{ width: `${78 + index * 4}%` }} />
              </div>
            </motion.div>
          ))}
        </div>
      </motion.div>
    </section>
  );
}
