import { MessageSquare, Send } from "lucide-react";
import { useState } from "react";
import { useNavigate } from "react-router-dom";

export const ChatBar = () => {
  const [value, setValue] = useState("");
  const navigate = useNavigate();

  return (
    <div className="fixed bottom-0 left-0 right-0 lg:left-64 z-20 px-4 pb-4 pt-6
                    bg-gradient-to-t from-background via-background/95 to-transparent">
      <form
        onSubmit={(e) => { e.preventDefault(); if (value.trim()) navigate("/chat"); }}
        className="max-w-3xl mx-auto flex items-center gap-2 rounded-2xl border border-border
                   bg-card/80 backdrop-blur-md pl-4 pr-2 py-2 shadow-card"
      >
        <MessageSquare className="w-5 h-5 text-muted-foreground shrink-0" />
        <input
          value={value}
          onChange={(e) => setValue(e.target.value)}
          placeholder="Type your question here..."
          className="flex-1 bg-transparent border-0 outline-none text-foreground
                     placeholder:text-muted-foreground py-2 text-sm"
        />
        <button
          type="submit"
          aria-label="Send"
          className="w-10 h-10 rounded-xl bg-gradient-gold text-primary-foreground
                     flex items-center justify-center shadow-gold hover:opacity-90 transition"
        >
          <Send className="w-4 h-4" />
        </button>
      </form>
      <p className="text-center text-[10px] tracking-[0.25em] uppercase text-muted-foreground mt-3">
        Confidential & Encrypted AI Legal Assistant
      </p>
    </div>
  );
};
