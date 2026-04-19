import React from "react";
import { AnimatePresence, motion } from "framer-motion";
import { useEffect, useMemo, useRef, useState } from "react";
import { sendChatMessage, triggerEmergency } from "../api/chatApi.js";

const quickActions = ["Flood safety tips", "What to do during earthquake?", "Any alert in Mumbai?", "emergency"];
const categories = ["Flood", "Earthquake", "Cyclone", "Landslide", "Heatwave"];

const initialMessages = [
  {
    id: "welcome",
    role: "assistant",
    text: "Hi, I'm DisasterAware AI. Ask me for safety tips, local alerts, or type emergency for urgent steps.",
    emergency: false,
  },
];

export default function Chatbot() {
  const [messages, setMessages] = useState(initialMessages);
  const [input, setInput] = useState("");
  const [language, setLanguage] = useState("en");
  const [location, setLocation] = useState("Delhi");
  const [isTyping, setIsTyping] = useState(false);
  const [emergencyMode, setEmergencyMode] = useState(false);
  const listRef = useRef(null);

  const statusText = useMemo(() => {
    if (emergencyMode) return "Emergency guidance active";
    return "Awareness assistant online";
  }, [emergencyMode]);

  useEffect(() => {
    listRef.current?.scrollTo({ top: listRef.current.scrollHeight, behavior: "smooth" });
  }, [messages, isTyping]);

  async function submitMessage(messageText = input) {
    const cleanMessage = messageText.trim();
    if (!cleanMessage || isTyping) return;

    setMessages((current) => [
      ...current,
      { id: crypto.randomUUID(), role: "user", text: cleanMessage, emergency: false },
    ]);
    setInput("");
    setIsTyping(true);

    try {
      const data = await sendChatMessage({ message: cleanMessage, language, location });
      setEmergencyMode(data.emergency);
      setMessages((current) => [
        ...current,
        {
          id: crypto.randomUUID(),
          role: "assistant",
          text: data.response,
          emergency: data.emergency,
          intent: data.intent,
          confidence: data.confidence,
          engine: data.engine,
          actions: data.actions,
          alerts: data.alerts,
        },
      ]);
    } catch (error) {
      setMessages((current) => [
        ...current,
        {
          id: crypto.randomUUID(),
          role: "assistant",
          text: "I could not reach the disaster awareness API. Please check that the FastAPI server is running on port 8000.",
          emergency: true,
        },
      ]);
      setEmergencyMode(true);
    } finally {
      setIsTyping(false);
    }
  }

  async function activateEmergency() {
    if (isTyping) return;
    setIsTyping(true);
    setEmergencyMode(true);
    try {
      const data = await triggerEmergency({ language, location });
      setMessages((current) => [
        ...current,
        {
          id: crypto.randomUUID(),
          role: "assistant",
          text: data.response,
          emergency: true,
          intent: data.intent,
          confidence: data.confidence,
          engine: data.engine,
          actions: data.actions,
          alerts: data.alerts,
        },
      ]);
    } finally {
      setIsTyping(false);
    }
  }

  return (
    <section className="mx-auto grid h-[calc(100vh-73px)] w-full max-w-7xl gap-4 px-4 py-4 lg:grid-cols-[300px_1fr]">
      <aside className={`overflow-hidden rounded-lg border bg-white/10 backdrop-blur-2xl ${emergencyMode ? "border-red-400/70 shadow-emergency animate-pulseAlert" : "border-white/15"}`}>
        <div className="border-b border-white/10 p-4">
          <p className="text-xs font-bold uppercase text-teal-100">{statusText}</p>
          <h2 className="mt-2 text-2xl font-black text-white">Response Center</h2>
        </div>
        <div className="space-y-5 p-4">
          <label className="block">
            <span className="text-sm font-semibold text-slate-200">Location</span>
            <input
              value={location}
              onChange={(event) => setLocation(event.target.value)}
              className="mt-2 w-full rounded-lg border border-white/15 bg-[#0b1110]/80 px-3 py-3 text-white outline-none transition focus:border-teal-300"
              placeholder="City or region"
            />
          </label>

          <label className="block">
            <span className="text-sm font-semibold text-slate-200">Language</span>
            <select
              value={language}
              onChange={(event) => setLanguage(event.target.value)}
              className="mt-2 w-full rounded-lg border border-white/15 bg-[#0b1110]/80 px-3 py-3 text-white outline-none transition focus:border-teal-300"
            >
              <option value="en">English</option>
              <option value="hi">Hindi</option>
            </select>
          </label>

          <div>
            <p className="text-sm font-semibold text-slate-200">Disaster categories</p>
            <div className="mt-3 grid grid-cols-2 gap-2">
              {categories.map((item) => (
                <button
                  key={item}
                  onClick={() => submitMessage(`${item} safety tips`)}
                  className="rounded-lg border border-white/[0.12] bg-white/[0.08] px-3 py-3 text-left text-sm font-semibold text-slate-100 transition hover:border-teal-300/70 hover:bg-teal-300/10"
                >
                  {item}
                </button>
              ))}
            </div>
          </div>

          <button
            onClick={activateEmergency}
            className="w-full rounded-lg bg-red-500 px-4 py-3 font-black text-white shadow-emergency transition hover:bg-red-400"
          >
            Emergency Mode
          </button>
        </div>
      </aside>

      <div className={`flex min-h-0 flex-col overflow-hidden rounded-lg border bg-white/10 backdrop-blur-2xl ${emergencyMode ? "border-red-400/70 shadow-emergency" : "border-white/15"}`}>
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-white/10 px-5 py-4">
          <div>
            <p className="text-sm font-semibold text-teal-100">Natural disaster chatbot</p>
            <h1 className="text-2xl font-black text-white">DisasterAware AI</h1>
          </div>
          <div className={`rounded-md px-3 py-2 text-sm font-bold ${emergencyMode ? "bg-red-500 text-white" : "bg-teal-300 text-slate-950"}`}>
            {emergencyMode ? "Urgent" : "Ready"}
          </div>
        </div>

        <div ref={listRef} className="min-h-0 flex-1 space-y-4 overflow-y-auto px-4 py-5">
          <AnimatePresence initial={false}>
            {messages.map((message) => (
              <MessageBubble key={message.id} message={message} />
            ))}
          </AnimatePresence>
          {isTyping && <TypingIndicator />}
        </div>

        <div className="border-t border-white/10 p-4">
          <div className="mb-3 flex flex-wrap gap-2">
            {quickActions.map((action) => (
              <button
                key={action}
                onClick={() => submitMessage(action)}
                className="rounded-md border border-white/[0.12] bg-white/[0.08] px-3 py-2 text-sm font-semibold text-slate-100 transition hover:bg-white/15"
              >
                {action}
              </button>
            ))}
          </div>
          <form
            onSubmit={(event) => {
              event.preventDefault();
              submitMessage();
            }}
            className="flex gap-3"
          >
            <input
              value={input}
              onChange={(event) => setInput(event.target.value)}
              className="min-w-0 flex-1 rounded-lg border border-white/15 bg-[#0b1110]/85 px-4 py-4 text-white outline-none transition placeholder:text-slate-400 focus:border-teal-300"
              placeholder="Ask: What should I do during an earthquake?"
            />
            <button className="rounded-lg bg-teal-300 px-5 py-4 font-black text-slate-950 transition hover:bg-teal-200">
              Send
            </button>
          </form>
        </div>
      </div>
    </section>
  );
}

function MessageBubble({ message }) {
  const isUser = message.role === "user";
  const hasAlerts = !isUser && message.alerts?.length > 0;
  const displayText = hasAlerts ? getAlertSummary(message) : message.text;

  return (
    <motion.div
      initial={{ opacity: 0, y: 14, scale: 0.98 }}
      animate={{ opacity: 1, y: 0, scale: 1 }}
      exit={{ opacity: 0, y: -8 }}
      className={`flex ${isUser ? "justify-end" : "justify-start"}`}
    >
      <div
        className={`max-w-[min(760px,88%)] whitespace-pre-line rounded-lg border px-4 py-3 leading-7 shadow-xl ${
          isUser
            ? "border-teal-200/40 bg-teal-300 text-slate-950"
            : message.emergency
              ? "border-red-300/60 bg-red-500/20 text-red-50"
              : "border-white/[0.12] bg-[#111c1a]/88 text-slate-100"
        }`}
      >
        <p>{displayText}</p>
        {message.intent && (
          <p className="mt-3 text-xs font-bold uppercase opacity-70">
            Intent: {message.intent} | Engine: {message.engine || "unknown"} | Confidence: {message.confidence}
          </p>
        )}
        {hasAlerts && (
          <div className="mt-4 space-y-3">
            {message.alerts.map((alert) => (
              <AlertCard key={alert.id} alert={alert} />
            ))}
          </div>
        )}
      </div>
    </motion.div>
  );
}

function getAlertSummary(message) {
  if (message.alerts?.some((alert) => alert.source === "openweather")) {
    return "I checked live weather conditions for your selected location.";
  }
  if (message.alerts?.some((alert) => alert.source === "gdacs")) {
    return "I checked live GDACS disaster events and local awareness data.";
  }
  return "I checked the available awareness data for your selected location.";
}

function AlertCard({ alert }) {
  const severityStyles = {
    high: "bg-red-500 text-white",
    moderate: "bg-amber-300 text-slate-950",
    low: "bg-lime-300 text-slate-950",
    info: "bg-sky-300 text-slate-950",
  };
  const severityClass = severityStyles[alert.severity] || "bg-slate-200 text-slate-950";

  return (
    <div className="rounded-lg border border-white/15 bg-[#0b1110]/70 p-4 text-sm">
      <div className="flex flex-wrap items-center gap-2">
        <span className={`rounded-md px-2 py-1 text-xs font-black uppercase ${severityClass}`}>
          {alert.severity || "info"}
        </span>
        <span className="rounded-md border border-white/15 px-2 py-1 text-xs font-bold uppercase text-slate-200">
          {alert.source || "unknown"}
        </span>
        {alert.type && (
          <span className="rounded-md border border-teal-200/30 px-2 py-1 text-xs font-bold uppercase text-teal-100">
            {alert.type}
          </span>
        )}
      </div>
      <h3 className="mt-3 text-base font-black text-white">{alert.headline}</h3>
      <p className="mt-2 leading-6 text-slate-200">{alert.details}</p>
      {alert.url && (
        <a
          href={alert.url}
          target="_blank"
          rel="noreferrer"
          className="mt-3 inline-flex rounded-md border border-white/15 px-3 py-2 text-xs font-bold text-teal-100 hover:bg-white/10"
        >
          Open source
        </a>
      )}
    </div>
  );
}

function TypingIndicator() {
  return (
    <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="flex justify-start">
      <div className="flex items-center gap-2 rounded-lg border border-white/[0.12] bg-[#111c1a]/88 px-4 py-3">
        <span className="h-2 w-2 animate-bounce rounded-full bg-teal-200" />
        <span className="h-2 w-2 animate-bounce rounded-full bg-teal-200 [animation-delay:120ms]" />
        <span className="h-2 w-2 animate-bounce rounded-full bg-teal-200 [animation-delay:240ms]" />
      </div>
    </motion.div>
  );
}
