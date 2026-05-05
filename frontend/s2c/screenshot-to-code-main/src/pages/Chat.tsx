import { useState, useRef, useEffect, FormEvent } from "react";
import { Sidebar } from "@/components/lawyer/Sidebar";
import { TopNav } from "@/components/lawyer/TopNav";
import { Send, MessageSquare, Gavel, Copy, ThumbsUp, Share2 } from "lucide-react";
import { cn } from "@/lib/utils";

const API_BASE = import.meta.env.VITE_API_URL || "http://localhost:8000";

type Message = {
  role: "user" | "assistant";
  content: string;
  time: string;
  tokens?: { in: number; out: number; total: number };
};

const initialMessages: Message[] = [];

function getNow(): string {
  const d = new Date();
  let h = d.getHours();
  const m = d.getMinutes().toString().padStart(2, "0");
  const ampm = h >= 12 ? "PM" : "AM";
  h = h % 12 || 12;
  return `${h.toString().padStart(2, "0")}:${m} ${ampm}`;
}

function randomTokens() {
  const out = Math.floor(Math.random() * 150) + 80;
  return { in: Math.floor(Math.random() * 30) + 10, out, total: out + Math.floor(Math.random() * 30) + 10 };
}

function DiamondBullet() {
  return <span className="w-1.5 h-1.5 bg-primary rotate-45 inline-block mr-3 shrink-0 mt-1.5" />;
}

function TypingIndicator() {
  return (
    <div className="flex items-start gap-3 px-4 lg:px-10 py-3">
      <div className="w-8 h-8 rounded-lg bg-gradient-gold flex items-center justify-center shrink-0">
        <Gavel className="w-4 h-4 text-primary-foreground" />
      </div>
      <div className="bg-card/80 backdrop-blur-md border border-primary/30 rounded-2xl rounded-tl-sm px-5 py-4 max-w-2xl">
        <div className="flex items-center gap-2">
          <span className="w-2 h-2 bg-primary rounded-full animate-bounce" style={{ animationDelay: "0ms" }} />
          <span className="w-2 h-2 bg-primary rounded-full animate-bounce" style={{ animationDelay: "150ms" }} />
          <span className="w-2 h-2 bg-primary rounded-full animate-bounce" style={{ animationDelay: "300ms" }} />
          <span className="ml-2 text-xs text-muted-foreground italic">Soch raha hoon...</span>
        </div>
      </div>
    </div>
  );
}

function UserMessage({ msg }: { msg: Message }) {
  return (
    <div className="flex justify-end px-4 lg:px-10 py-2">
      <div className="max-w-2xl">
        <div className="bg-card/60 backdrop-blur-sm border border-border rounded-2xl rounded-tr-sm px-5 py-3.5">
          <p className="text-sm text-foreground leading-relaxed whitespace-pre-wrap">{msg.content}</p>
        </div>
        <p className="text-[10px] text-muted-foreground uppercase tracking-widest text-right mt-1.5 mr-1">
          {msg.time}
        </p>
      </div>
    </div>
  );
}

function AssistantMessage({ msg }: { msg: Message }) {
  const [copied, setCopied] = useState(false);

  const handleCopy = () => {
    navigator.clipboard.writeText(msg.content);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  const lines = msg.content.split("\n");

  return (
    <div className="flex items-start gap-3 px-4 lg:px-10 py-2">
      <div className="w-8 h-8 rounded-lg bg-gradient-gold flex items-center justify-center shrink-0 mt-0.5">
        <Gavel className="w-4 h-4 text-primary-foreground" />
      </div>
      <div className="max-w-2xl w-full">
        <div className="bg-card/80 backdrop-blur-md border border-primary/30 rounded-2xl rounded-tl-sm overflow-hidden">
          <div className="h-0.5 bg-gradient-to-r from-[#FF9933] via-white to-[#138808]" />
          <div className="px-5 py-4">
            <div className="flex items-center gap-2 mb-3">
              <Gavel className="w-4 h-4 text-primary" />
              <span className="text-xs font-semibold tracking-[0.15em] uppercase text-primary">
                Legal Counsel Analysis
              </span>
            </div>
            <div className="text-sm text-foreground/90 leading-relaxed space-y-1">
              {lines.map((line, i) => {
                const trimmed = line.trim();
                if (!trimmed) return <br key={i} />;
                if (trimmed.startsWith("|") && trimmed.includes("---")) return null;
                if (trimmed.startsWith("|")) {
                  const cells = trimmed.split("|").filter(Boolean).map((c) => c.trim());
                  return (
                    <div key={i} className="flex gap-4 text-xs py-1 border-b border-border/30 last:border-0">
                      {cells.map((cell, j) => (
                        <span key={j} className={j === 0 ? "text-primary font-semibold min-w-[120px]" : "flex-1 text-foreground/80"}>
                          {cell}
                        </span>
                      ))}
                    </div>
                  );
                }
                if (trimmed.startsWith("> ")) {
                  return (
                    <blockquote
                      key={i}
                      className="border-l-2 border-primary/50 pl-4 py-1 text-foreground/70 italic text-xs"
                    >
                      {trimmed.slice(2)}
                    </blockquote>
                  );
                }
                if (/^\d+\.\s/.test(trimmed)) {
                  return (
                    <div key={i} className="flex items-start">
                      <DiamondBullet />
                      <span className="text-sm">{trimmed.replace(/^\d+\.\s/, "")}</span>
                    </div>
                  );
                }
                if (trimmed.startsWith("- ")) {
                  return (
                    <div key={i} className="flex items-start">
                      <DiamondBullet />
                      <span className="text-sm">{trimmed.slice(2)}</span>
                    </div>
                  );
                }
                if (trimmed.startsWith("**") && trimmed.endsWith("**")) {
                  return (
                    <p key={i} className="font-semibold text-primary text-sm mt-2">
                      {trimmed.replace(/\*\*/g, "")}
                    </p>
                  );
                }
                return (
                  <p key={i} className="text-sm">
                    {trimmed.replace(/\*\*(.*?)\*\*/g, (_, t) => (
                      <strong key={t} className="text-primary font-semibold">{t}</strong>
                    ))}
                  </p>
                );
              })}
            </div>
          </div>
          {msg.tokens && (
            <div className="px-5 py-2.5 border-t border-border/40 flex items-center justify-between">
              <span className="text-[10px] text-muted-foreground tracking-widest uppercase">
                Tokens: {msg.tokens.in} in / {msg.tokens.out} out / {msg.tokens.total} total
              </span>
              <div className="flex items-center gap-1">
                <button
                  onClick={handleCopy}
                  className="p-1.5 rounded-md hover:bg-secondary/70 transition-colors text-muted-foreground hover:text-primary"
                  title="Copy"
                >
                  <Copy className="w-3.5 h-3.5" />
                </button>
                <button
                  className="p-1.5 rounded-md hover:bg-secondary/70 transition-colors text-muted-foreground hover:text-primary"
                  title="Thumbs Up"
                >
                  <ThumbsUp className="w-3.5 h-3.5" />
                </button>
                <button
                  className="p-1.5 rounded-md hover:bg-secondary/70 transition-colors text-muted-foreground hover:text-primary"
                  title="Share"
                >
                  <Share2 className="w-3.5 h-3.5" />
                </button>
                {copied && (
                  <span className="text-[10px] text-primary ml-1">Copied!</span>
                )}
              </div>
            </div>
          )}
        </div>
        <p className="text-[10px] text-muted-foreground uppercase tracking-widest mt-1.5 ml-1">
          {msg.time}
        </p>
      </div>
    </div>
  );
}

const Chat = () => {
  const [messages, setMessages] = useState<Message[]>(initialMessages);
  const [input, setInput] = useState("");
  const [isTyping, setIsTyping] = useState(false);
  const scrollRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [messages, isTyping]);

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    const text = input.trim();
    if (!text || isTyping) return;

    const userMsg: Message = { role: "user", content: text, time: getNow() };
    setMessages((prev) => [...prev, userMsg]);
    setInput("");
    setIsTyping(true);

    try {
      const res = await fetch(`${API_BASE}/api/chat`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question: text, session_id: "web-user" }),
      });

      if (!res.ok) throw new Error(`API error: ${res.status}`);

      const data = await res.json();
      const aiMsg: Message = {
        role: "assistant",
        content: data.answer || "Maaf kijiye, abhi answer nahi mil paya. Kripya dobara try karein.",
        time: getNow(),
        tokens: data.token_usage
          ? { in: data.token_usage.prompt_tokens, out: data.token_usage.completion_tokens, total: data.token_usage.total_tokens }
          : undefined,
      };
      setMessages((prev) => [...prev, aiMsg]);
    } catch (err) {
      console.error("Chat API error:", err);
      const errMsg: Message = {
        role: "assistant",
        content: "Maaf kijiye, backend se connect nahi ho paya. Kripya dhyan rakhein ke API server chal raha hai (`python api.py`).",
        time: getNow(),
      };
      setMessages((prev) => [...prev, errMsg]);
    } finally {
      setIsTyping(false);
    }
  };

  return (
    <div className="flex min-h-screen">
      <Sidebar />
      <div className="flex-1 flex flex-col min-w-0">
        <TopNav />
        <div className="flex-1 flex flex-col overflow-hidden">
          <div ref={scrollRef} className="flex-1 overflow-y-auto py-6 space-y-2">
            {messages.map((msg, i) =>
              msg.role === "user" ? (
                <UserMessage key={i} msg={msg} />
              ) : (
                <AssistantMessage key={i} msg={msg} />
              )
            )}
            {isTyping && <TypingIndicator />}
          </div>

          <div className="shrink-0 border-t border-border/40 px-4 pb-4 pt-3 bg-gradient-to-t from-background via-background/95 to-transparent">
            <form
              onSubmit={handleSubmit}
              className="max-w-3xl mx-auto flex items-center gap-2 rounded-2xl border border-border bg-card/80 backdrop-blur-md pl-4 pr-2 py-2 shadow-card"
            >
              <MessageSquare className="w-5 h-5 text-muted-foreground shrink-0" />
              <input
                value={input}
                onChange={(e) => setInput(e.target.value)}
                placeholder="Type your legal question here..."
                className="flex-1 bg-transparent border-0 outline-none text-foreground placeholder:text-muted-foreground py-2 text-sm"
              />
              <button
                type="submit"
                disabled={!input.trim() || isTyping}
                aria-label="Send"
                className={cn(
                  "w-10 h-10 rounded-xl bg-gradient-gold text-primary-foreground flex items-center justify-center shadow-gold transition",
                  (!input.trim() || isTyping) ? "opacity-40 cursor-not-allowed" : "hover:opacity-90"
                )}
              >
                <Send className="w-4 h-4" />
              </button>
            </form>
            <p className="text-center text-[10px] tracking-[0.25em] uppercase text-muted-foreground mt-3">
              Confidential & Encrypted AI Legal Assistant
            </p>
          </div>
        </div>
      </div>
    </div>
  );
};

export default Chat;
