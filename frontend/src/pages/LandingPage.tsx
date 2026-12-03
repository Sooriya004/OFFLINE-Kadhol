import { Link } from "react-router-dom";
import { ArrowRight, CalendarHeart, Compass, MapPin, MessageCircleHeart, ShieldCheck, Users } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { Button, Card, Tag } from "../components/ui";
import { resolveMediaUrl } from "../lib/api";

export function LandingPage() {
  const { user } = useAuth();

  return (
    <div className="min-h-screen bg-canvas text-ink">
      {/* Top Bar */}
      <header className="max-w-6xl mx-auto px-5 sm:px-8 py-6 flex items-center justify-between">
        <div className="flex items-baseline gap-2.5">
          <span className="font-serif text-[26px] text-ink">OFFLINE</span>
          <span className="text-[13px] text-muted-strong hidden sm:inline">Adults 18+</span>
        </div>
        <div className="flex items-center gap-2.5">
          {user ? (
            <Link to="/discover">
              <Button size="sm">Open App</Button>
            </Link>
          ) : (
            <>
              <Link to="/login">
                <Button variant="tertiary" size="sm">
                  Sign in
                </Button>
              </Link>
              <Link to="/register">
                <Button size="sm">Join OFFLINE</Button>
              </Link>
            </>
          )}
        </div>
      </header>

      {/* Editorial Magazine Hero */}
      <main className="max-w-6xl mx-auto px-5 sm:px-8 pt-4 pb-16">
        <div className="grid lg:grid-cols-12 gap-10 items-start">
          <div className="lg:col-span-7 space-y-7 pt-2">
            <Tag tone="default">
              <MapPin className="w-3.5 h-3.5 text-terracotta" />
              Built for genuine offline connection • Adults 18+
            </Tag>

            <h1 className="font-serif text-4xl sm:text-5xl lg:text-[56px] leading-[1.08] text-ink">
              Less scrolling.
              <br />
              <span className="text-terracotta italic">More living.</span>
            </h1>

            <p className="text-base sm:text-lg text-muted-strong max-w-xl leading-[1.65]">
              The biggest problem with online dating isn&apos;t finding people — it&apos;s turning mutual
              interest into real-world connections. OFFLINE replaces mindless swiping with thoughtful
              notes, deeper AI wavelength matching, and a live local date guide.
            </p>

            <div className="flex flex-wrap items-center gap-3">
              <Link to={user ? "/discover" : "/login"}>
                <Button size="lg">
                  {user ? "Go to Discover" : "Explore with Demo Account"}
                  <ArrowRight className="w-4 h-4" />
                </Button>
              </Link>
              {!user && (
                <Link to="/register">
                  <Button variant="secondary" size="lg">
                    Create an account
                  </Button>
                </Link>
              )}
            </div>

            {/* 3 Core Principles */}
            <div className="grid sm:grid-cols-3 gap-6 pt-8 border-t border-border">
              <div>
                <p className="font-serif text-lg text-ink">Comment-first interest</p>
                <p className="text-[13px] text-muted-strong mt-1.5 leading-relaxed">
                  No silent swipe-rights. Every expression of interest starts with a specific note.
                </p>
              </div>
              <div>
                <p className="font-serif text-lg text-ink">Wavelength matching</p>
                <p className="text-[13px] text-muted-strong mt-1.5 leading-relaxed">
                  An unhurried AI conversation surfaces one deeply aligned match each week.
                </p>
              </div>
              <div>
                <p className="font-serif text-lg text-ink">Live local guide</p>
                <p className="text-[13px] text-muted-strong mt-1.5 leading-relaxed">
                  AI picks a fair midpoint between neighborhoods and builds a budget-aware itinerary.
                </p>
              </div>
            </div>
          </div>

          {/* Local Guide Editorial Preview */}
          <div className="lg:col-span-5">
            <Card padded={false} className="overflow-hidden">
              <div className="aspect-[16/9] bg-canvas border-b border-border overflow-hidden">
                <img
                  src={resolveMediaUrl("/api/media/seed/venue_cafe_books.jpg")}
                  alt="Cozy café date setting"
                  className="w-full h-full object-cover"
                />
              </div>

              <div className="p-6 space-y-5">
                <div className="flex items-start justify-between gap-3 border-b border-border pb-4">
                  <div>
                    <p className="text-xs font-medium text-terracotta">Local Guide • Sample Plan</p>
                    <h2 className="font-serif text-2xl text-ink mt-0.5">Velachery ↔ Anna Nagar</h2>
                  </div>
                  <Tag tone="sage">₹960 / ₹1,000</Tag>
                </div>

                <div className="text-[13px] text-muted-strong bg-canvas rounded-control p-3.5 border border-border flex items-center justify-between">
                  <span>
                    Midpoint: <strong className="text-ink">Nungambakkam &amp; Royapettah</strong>
                  </span>
                  <span>Sat • 6–9 PM</span>
                </div>

                <div className="space-y-4">
                  {[
                    {
                      time: "6:00 PM",
                      title: "Neighborhood Bookshop & Roastery",
                      desc: "Coffee & browsing shelves — quiet low-pressure opener",
                      cost: "₹450",
                    },
                    {
                      time: "7:00 PM",
                      title: "Botanical Courtyard Walk",
                      desc: "5 min walk along shaded paths before evening closes",
                      cost: "₹60",
                    },
                    {
                      time: "8:00 PM",
                      title: "Warm Courtyard Dinner",
                      desc: "Unhurried dinner tailored to food preferences & budget",
                      cost: "₹550",
                    },
                  ].map((stop) => (
                    <div key={stop.time} className="flex gap-3.5 items-start">
                      <div className="w-16 shrink-0 text-[13px] font-medium text-terracotta pt-0.5">
                        {stop.time}
                      </div>
                      <div className="flex-1 pb-3 border-b border-border/70 last:border-0 last:pb-0">
                        <div className="flex items-center justify-between gap-2">
                          <p className="text-sm font-medium text-ink">{stop.title}</p>
                          <span className="text-xs text-muted-strong">{stop.cost}</span>
                        </div>
                        <p className="text-[13px] text-muted mt-0.5">{stop.desc}</p>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            </Card>
          </div>
        </div>

        {/* 4 Modules */}
        <section className="mt-16 grid sm:grid-cols-2 lg:grid-cols-4 gap-5">
          {[
            {
              icon: Compass,
              title: "Discover",
              body: "Mindful daily notes, rich lifestyle vitals, and expressive prompts worth replying to.",
              tone: "terracotta" as const,
            },
            {
              icon: MessageCircleHeart,
              title: "AI Wavelength Match",
              body: "A natural AI self-exploration conversation that introduces one deeply compatible person each week.",
              tone: "terracotta" as const,
            },
            {
              icon: CalendarHeart,
              title: "Plan a Date",
              body: "Live local-guide itineraries inside every chat matching budget, dietary notes, and travel time.",
              tone: "terracotta" as const,
            },
            {
              icon: Users,
              title: "Friends",
              body: "Separate community space for sports rallies, photo walks, cycling, and board-game evenings.",
              tone: "sage" as const,
            },
          ].map((item) => {
            const Icon = item.icon;
            return (
              <Card key={item.title} className="space-y-3">
                <div
                  className={`w-10 h-10 rounded-control flex items-center justify-center border ${
                    item.tone === "sage"
                      ? "bg-sage-soft border-sage/30 text-success"
                      : "bg-peach/55 border-terracotta/30 text-terracotta"
                  }`}
                >
                  <Icon className="w-4 h-4" />
                </div>
                <h3 className="font-serif text-xl text-ink">{item.title}</h3>
                <p className="text-[13px] text-muted-strong leading-relaxed">{item.body}</p>
              </Card>
            );
          })}
        </section>
      </main>

      {/* Footer */}
      <footer className="border-t border-border py-8 px-5 sm:px-8 max-w-6xl mx-auto flex flex-wrap items-center justify-between gap-4 text-[13px] text-muted-strong">
        <div className="flex items-center gap-2">
          <ShieldCheck className="w-4 h-4 text-sage" />
          <span>Adults 18+ only • Privacy-conscious neighborhood coordinates • India DPDP aligned</span>
        </div>
        <div className="flex items-center gap-5">
          <Link to="/privacy" className="hover:text-ink underline underline-offset-4">
            Privacy Policy
          </Link>
          <Link to="/terms" className="hover:text-ink underline underline-offset-4">
            Terms of Service
          </Link>
        </div>
      </footer>
    </div>
  );
}
