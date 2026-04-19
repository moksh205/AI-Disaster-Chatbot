import React from "react";
import { NavLink, Route, Routes } from "react-router-dom";
import About from "./pages/About.jsx";
import Chatbot from "./pages/Chatbot.jsx";
import Home from "./pages/Home.jsx";

const navItems = [
  { to: "/", label: "Home" },
  { to: "/chat", label: "Chatbot" },
  { to: "/about", label: "About" },
];

export default function App() {
  return (
    <div className="min-h-screen bg-[#0b1110] text-slate-50">
      <div className="fixed inset-0 bg-[radial-gradient(circle_at_top_left,rgba(20,184,166,0.18),transparent_34%),linear-gradient(135deg,rgba(11,17,16,1),rgba(30,41,38,1)_52%,rgba(69,26,30,0.78))]" />
      <div className="relative z-10 flex min-h-screen flex-col">
        <header className="sticky top-0 z-30 border-b border-white/10 bg-[#0b1110]/70 backdrop-blur-xl">
          <nav className="mx-auto flex w-full max-w-7xl items-center justify-between px-4 py-4">
            <NavLink to="/" className="text-lg font-bold text-white">
              DisasterAware AI
            </NavLink>
            <div className="flex items-center gap-2 rounded-lg border border-white/10 bg-white/[0.08] p-1">
              {navItems.map((item) => (
                <NavLink
                  key={item.to}
                  to={item.to}
                  className={({ isActive }) =>
                    `rounded-md px-3 py-2 text-sm font-medium transition ${
                      isActive ? "bg-teal-400 text-slate-950" : "text-slate-200 hover:bg-white/10"
                    }`
                  }
                >
                  {item.label}
                </NavLink>
              ))}
            </div>
          </nav>
        </header>

        <main className="flex-1">
          <Routes>
            <Route path="/" element={<Home />} />
            <Route path="/chat" element={<Chatbot />} />
            <Route path="/about" element={<About />} />
          </Routes>
        </main>
      </div>
    </div>
  );
}
