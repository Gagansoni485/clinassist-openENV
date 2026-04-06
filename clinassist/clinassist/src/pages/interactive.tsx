import { useEffect } from "react";

export default function Interactive() {
  useEffect(() => {
    // Redirect to the FastAPI backend's interactive UI
    window.location.href = "http://localhost:7860/ui";
  }, []);

  return (
    <div className="min-h-screen flex items-center justify-center" style={{ background: "hsl(160 15% 3.5%)", color: "hsl(160 10% 88%)" }}>
      <div className="text-center">
        <div className="w-12 h-12 rounded-full border-2 border-t-transparent animate-spin mx-auto mb-4" style={{ borderColor: "#2dd4a0", borderTopColor: "transparent" }} />
        <p className="text-sm" style={{ color: "rgba(255,255,255,0.5)" }}>Redirecting to Interactive UI...</p>
      </div>
    </div>
  );
}
