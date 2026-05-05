import { UserCircle2, Settings } from "lucide-react";
import { useNavigate } from "react-router-dom";

const links = ["Home", "Legal Library", "Violation History", "Consultations"];

export const TopNav = () => {
  const navigate = useNavigate();
  return (
    <header className="sticky top-0 z-30 border-b border-border/60 bg-background/70 backdrop-blur-md">
      <div className="flex items-center justify-between px-6 lg:px-10 h-16">
        <h1 className="font-serif text-xl tracking-[0.15em] text-primary font-semibold cursor-pointer" onClick={() => navigate("/")}>
          LAWYER FRIEND
        </h1>

        <nav className="hidden md:flex items-center gap-8">
          {links.map((link, i) => (
            <a
              key={link}
              href="#"
              onClick={(e) => { if (i > 0) { e.preventDefault(); navigate("/chat"); } }}
              className={`text-xs tracking-[0.2em] uppercase transition-colors relative pb-1 ${
                i === 0
                  ? "text-primary after:absolute after:bottom-0 after:left-0 after:right-0 after:h-px after:bg-primary"
                  : "text-foreground/70 hover:text-primary"
              }`}
            >
              {link}
            </a>
          ))}
        </nav>

        <div className="flex items-center gap-4 text-foreground/70">
          <button aria-label="Profile" className="hover:text-primary transition-colors" onClick={() => navigate("/login")}>
            <UserCircle2 className="w-5 h-5" />
          </button>
          <button aria-label="Settings" className="hover:text-primary transition-colors">
            <Settings className="w-5 h-5" />
          </button>
        </div>
      </div>
    </header>
  );
};
