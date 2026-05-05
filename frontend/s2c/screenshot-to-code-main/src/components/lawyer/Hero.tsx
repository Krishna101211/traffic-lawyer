import { Hourglass, BookOpen, Search, Shield, FileText, Landmark, FileEdit, Lightbulb } from "lucide-react";
import ladyJustice from "@/assets/lady-justice.jpg";

const icons = [Hourglass, BookOpen, Search, Shield, FileText, Landmark, FileEdit];

export const Hero = () => {
  return (
    <section className="relative overflow-hidden">
      {/* Background statue with rays */}
      <div className="absolute inset-0 pointer-events-none">
        <div
          className="absolute right-0 top-0 h-full w-[60%]"
          style={{
            backgroundImage: `url(${ladyJustice})`,
            backgroundSize: "cover",
            backgroundPosition: "left center",
            backgroundRepeat: "no-repeat",
            opacity: 0.45,
            mixBlendMode: "screen",
            WebkitMaskImage:
              "radial-gradient(ellipse 75% 85% at 65% 50%, #000 35%, rgba(0,0,0,0.6) 60%, transparent 90%)",
            maskImage:
              "radial-gradient(ellipse 75% 85% at 65% 50%, #000 35%, rgba(0,0,0,0.6) 60%, transparent 90%)",
          }}
        />
        {/* Light rays from top-right */}
        <div
          className="absolute inset-0"
          style={{
            background:
              "radial-gradient(ellipse 60% 80% at 85% 0%, hsl(var(--primary) / 0.18), transparent 60%)",
          }}
        />
        <div
          className="absolute inset-0"
          style={{
            background:
              "conic-gradient(from 200deg at 90% -10%, transparent 0deg, hsl(var(--primary) / 0.12) 20deg, transparent 50deg)",
          }}
        />
        {/* Left fade so text is readable */}
        <div
          className="absolute inset-0"
          style={{
            background:
              "linear-gradient(90deg, hsl(var(--background)) 0%, hsl(var(--background) / 0.85) 35%, transparent 70%)",
          }}
        />
        {/* Bottom fade into FAQ section */}
        <div
          className="absolute inset-x-0 bottom-0 h-32"
          style={{
            background:
              "linear-gradient(180deg, transparent, hsl(var(--background)))",
          }}
        />
      </div>

      <div className="relative text-center pt-16 pb-12 px-4 animate-fade-in">
        <p className="font-serif italic text-primary/80 text-sm mb-6">— Justicia Est Lux —</p>

        <div className="flex justify-center items-center gap-6 mb-8 text-primary/70">
          {icons.map((Icon, i) => (
            <Icon key={i} className="w-5 h-5 hover:text-primary transition-colors hover-scale" />
          ))}
        </div>

        <h2 className="font-serif text-5xl md:text-7xl font-semibold tracking-wide gold-text mb-4 drop-shadow-[0_4px_20px_hsl(var(--primary)/0.3)]">
          LAWYER FRIEND
        </h2>

        <p className="font-serif text-primary text-xl md:text-2xl tracking-wide mb-2">
          Aapka Apna Legal Assistant
        </p>
        <p className="text-[11px] tracking-[0.25em] uppercase text-muted-foreground mb-10">
          Powered by Intelligence · Built for Justice
        </p>

        <div className="max-w-md mx-auto mb-10">
          <div className="flex justify-between text-[11px] tracking-[0.2em] uppercase mb-2">
            <span className="font-medium" style={{ color: "hsl(28 60% 55%)" }}>
              System Ready
            </span>
            <span className="font-medium" style={{ color: "hsl(140 35% 55%)" }}>
              Verified by Maharashtra Law Soc.
            </span>
          </div>
          {/* Indian flag tricolor — softened & blended into theme */}
          <div className="h-0.5 rounded-full overflow-hidden relative">
            <div
              className="absolute inset-0"
              style={{
                background:
                  "linear-gradient(90deg, hsl(28 55% 50% / 0.85) 0%, hsl(40 30% 75% / 0.7) 50%, hsl(140 35% 40% / 0.85) 100%)",
              }}
            />
            <div
              className="absolute inset-0"
              style={{
                background:
                  "linear-gradient(90deg, transparent, hsl(var(--background) / 0.25), transparent)",
              }}
            />
          </div>
        </div>

        <div className="max-w-2xl mx-auto rounded-xl border border-border/60 bg-card/60 backdrop-blur-md p-5 text-left shadow-card">
          <p className="font-serif text-base md:text-lg leading-relaxed text-foreground/90 flex gap-3">
            <Lightbulb className="w-5 h-5 text-primary shrink-0 mt-1" strokeWidth={1.5} />
            <span>
              <span className="text-primary font-semibold">Be Specific</span>
              <span className="text-foreground/80"> — Apna sawaal vistaar mein poochein. For example: </span>
              <span className="italic">"I was fined for not wearing a helmet in Pune, but I have a medical exemption."</span>
            </span>
          </p>
        </div>
      </div>
    </section>
  );
};
