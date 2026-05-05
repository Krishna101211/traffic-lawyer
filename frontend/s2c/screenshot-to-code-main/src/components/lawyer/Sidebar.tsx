import { Scale, History, Car, MessagesSquare, Settings, LifeBuoy } from "lucide-react";
import { useNavigate } from "react-router-dom";

const navItems = [
  { icon: Scale, label: "Legal Library" },
  { icon: History, label: "Violation History" },
  { icon: Car, label: "My Vehicles" },
  { icon: MessagesSquare, label: "Consultations" },
];

export const Sidebar = () => {
  const navigate = useNavigate();
  return (
    <aside className="hidden lg:flex flex-col w-64 shrink-0 border-r border-border/60 bg-background/40 backdrop-blur-sm">
      <div className="px-6 py-6 border-b border-border/40">
        <h2 className="font-serif text-2xl text-primary tracking-wide">Guardian Counsel</h2>
        <p className="text-[11px] tracking-[0.2em] text-muted-foreground mt-1 uppercase">
          Maharashtra Traffic Division
        </p>
      </div>

      <nav className="flex-1 px-4 py-6 space-y-1">
        {navItems.map(({ icon: Icon, label }) => (
          <button
            key={label}
            onClick={() => navigate("/chat")}
            className="w-full flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm text-foreground/80
                       hover:bg-secondary hover:text-primary transition-colors"
          >
            <Icon className="w-4 h-4" />
            <span>{label}</span>
          </button>
        ))}
      </nav>

      <div className="px-4 pb-6 space-y-3">
        <button className="w-full py-3 rounded-lg bg-gradient-gold text-primary-foreground
                           font-semibold text-sm shadow-gold hover:opacity-90 transition">
          Upgrade to Premium
        </button>
        <div className="space-y-1 px-2">
          <button className="w-full flex items-center gap-2 text-xs text-muted-foreground hover:text-foreground py-1.5">
            <Settings className="w-3.5 h-3.5" /> Settings
          </button>
          <button className="w-full flex items-center gap-2 text-xs text-muted-foreground hover:text-foreground py-1.5">
            <LifeBuoy className="w-3.5 h-3.5" /> Support
          </button>
        </div>
      </div>
    </aside>
  );
};
