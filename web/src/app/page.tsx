import { ClosingCTA } from "@/components/landing/ClosingCTA";
import { Footer } from "@/components/landing/Footer";
import { Hero } from "@/components/landing/Hero";
import { Proof } from "@/components/landing/Proof";
import { ScrollSteps } from "@/components/landing/ScrollSteps";

export default function LandingPage() {
  return (
    <div>
      <Hero />
      <Proof />
      <ScrollSteps />
      <ClosingCTA />
      <Footer />
    </div>
  );
}
