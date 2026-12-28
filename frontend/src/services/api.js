const API_URL = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";

export async function askQuestion(question, history) {
  const response = await fetch(`${API_URL}/api/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question, history }),
  });
  if (!response.ok) {
    const error = await response.json().catch(() => ({}));
    throw new Error(typeof error.detail === "string" ? error.detail : "Something went wrong. Please try again.");
  }
  return response.json();
}
