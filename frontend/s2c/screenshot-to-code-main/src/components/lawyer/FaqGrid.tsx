import { useNavigate } from "react-router-dom";
import {
  HardHat,
  Ambulance,
  ShieldAlert,
  FileCheck2,
  TrafficCone,
  Wine,
  Car,
  Glasses,
  IdCard,
  Volume2,
  Gavel,
  Receipt,
  type LucideIcon,
} from "lucide-react";

type Faq = { Icon: LucideIcon; title: string; desc: string };

const faqs: Faq[] = [
  { Icon: HardHat, title: "Bina helmet pakde gaye?", desc: "Know your rights & fine amount" },
  { Icon: Ambulance, title: "Accident: Immediate Legal Steps", desc: "Emergency compliance guide" },
  { Icon: ShieldAlert, title: "Handling a Bribe Request", desc: "Legal way to report corruption" },
  { Icon: FileCheck2, title: "DigiLocker Validity", desc: "When soft copies are legally enough" },
  { Icon: TrafficCone, title: "Signal Jumping Dispute", desc: "How to challenge a wrong e-Challan" },
  { Icon: Wine, title: "Drunk Driving Laws", desc: "Limits, penalties and procedures" },
  { Icon: Car, title: "Towing Rules in Mumbai", desc: "Illegal parking and towing fees" },
  { Icon: Glasses, title: "Tinted Glass Rules", desc: "Permissible VLT percentages" },
  { Icon: IdCard, title: "Lost License Guide", desc: "Applying for duplicate DL" },
  { Icon: Volume2, title: "Loud Exhaust Fines", desc: "Modification laws and decibel limits" },
  { Icon: Gavel, title: "Court Summons Prep", desc: "What to do if you're summoned" },
  { Icon: Receipt, title: "Challan Payment", desc: "Online portal verification guide" },
];

export const FaqGrid = () => {
  const navigate = useNavigate();
  return (
    <section className="px-4 pb-32">
      <h3 className="font-serif text-center text-2xl md:text-3xl tracking-[0.2em] text-foreground/90 mb-10 uppercase">
        Frequently Asked Questions
      </h3>

      <div className="max-w-5xl mx-auto grid grid-cols-1 md:grid-cols-2 gap-4">
        {faqs.map(({ Icon, title, desc }) => (
          <button key={title} className="faq-card text-left group" onClick={() => navigate("/chat")}>
            <div className="faq-icon-box border border-primary/20 group-hover:border-primary/50 group-hover:shadow-gold transition-all">
              <Icon className="w-5 h-5 text-primary" strokeWidth={1.5} />
            </div>
            <div className="min-w-0">
              <p className="font-semibold text-foreground truncate group-hover:text-primary transition-colors">
                {title}
              </p>
              <p className="text-xs text-muted-foreground mt-0.5">{desc}</p>
            </div>
          </button>
        ))}
      </div>
    </section>
  );
};
