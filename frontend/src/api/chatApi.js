import axios from "axios";

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";

export const chatApi = axios.create({
  baseURL: API_BASE_URL,
  timeout: 12000,
});

export async function sendChatMessage(payload) {
  const { data } = await chatApi.post("/chat", payload);
  return data;
}

export async function triggerEmergency(payload) {
  const { data } = await chatApi.post("/emergency", payload);
  return data;
}

export async function getDisasterInfo() {
  const { data } = await chatApi.get("/disaster-info");
  return data.disasters;
}
