import { Sidebar } from "@/components/lawyer/Sidebar";
import { TopNav } from "@/components/lawyer/TopNav";
import { Hero } from "@/components/lawyer/Hero";
import { FaqGrid } from "@/components/lawyer/FaqGrid";
import { ChatBar } from "@/components/lawyer/ChatBar";

const Index = () => {
  return (
    <div className="flex min-h-screen">
      <Sidebar />
      <div className="flex-1 flex flex-col min-w-0">
        <TopNav />
        <main className="flex-1">
          <Hero />
          <FaqGrid />
        </main>
      </div>
      <ChatBar />
    </div>
  );
};

export default Index;
