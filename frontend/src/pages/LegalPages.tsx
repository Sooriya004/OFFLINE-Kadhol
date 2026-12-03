import { Link } from "react-router-dom";
import { ArrowLeft, ShieldCheck } from "lucide-react";
import { Card } from "../components/ui";

export function PrivacyPage() {
  return (
    <div className="min-h-screen bg-canvas py-10 px-4">
      <Card className="max-w-2xl mx-auto p-7 sm:p-10 space-y-6">
        <Link to="/" className="inline-flex items-center gap-1.5 text-[13px] font-medium text-muted-strong hover:text-ink">
          <ArrowLeft className="w-4 h-4" />
          Back to OFFLINE
        </Link>
        <div className="flex items-center gap-2 text-success text-[13px] font-medium">
          <ShieldCheck className="w-4 h-4" />
          India DPDP Act 2023 Aligned
        </div>
        <h1 className="font-serif text-3xl text-ink">Privacy Policy</h1>
        <p className="text-[15px] text-muted-strong leading-relaxed">
          OFFLINE collects only the personal data strictly necessary to help consenting adults aged 18 and above
          build meaningful connections and plan safe in-person meetings in public venues.
        </p>

        <div className="space-y-5 text-[15px] text-ink/90 leading-relaxed">
          <section>
            <h2 className="font-serif text-xl text-ink mb-1.5">1. Neighborhood Privacy &amp; No Live Tracking</h2>
            <p className="text-muted-strong">
              We store only approximate neighborhood-level coordinates quantized to ~1.1 km precision. Exact street
              addresses or real-time GPS tracking are never stored or exposed through public APIs. Location sharing for
              AI date planning requires explicit opt-in consent.
            </p>
          </section>

          <section>
            <h2 className="font-serif text-xl text-ink mb-1.5">2. Photo Metadata Stripping</h2>
            <p className="text-muted-strong">
              Uploaded profile photographs are validated for image type and size, and EXIF metadata (including embedded
              camera GPS coordinates) is stripped automatically prior to storage.
            </p>
          </section>

          <section>
            <h2 className="font-serif text-xl text-ink mb-1.5">3. Your Rights (Access, Correction, Erasure)</h2>
            <p className="text-muted-strong">
              In accordance with the Digital Personal Data Protection Act, 2023 (India), you can edit your profile,
              withdraw location-sharing consent, or permanently erase your account and associated personal data at any
              time from Settings.
            </p>
          </section>

          <section>
            <h2 className="font-serif text-xl text-ink mb-1.5">4. Strict Separation of Modules</h2>
            <p className="text-muted-strong">
              Joining a Friends activity post never grants romantic messaging access or exposes your dating matches.
            </p>
          </section>
        </div>
      </Card>
    </div>
  );
}

export function TermsPage() {
  return (
    <div className="min-h-screen bg-canvas py-10 px-4">
      <Card className="max-w-2xl mx-auto p-7 sm:p-10 space-y-6">
        <Link to="/" className="inline-flex items-center gap-1.5 text-[13px] font-medium text-muted-strong hover:text-ink">
          <ArrowLeft className="w-4 h-4" />
          Back to OFFLINE
        </Link>
        <h1 className="font-serif text-3xl text-ink">Terms of Service</h1>
        <div className="space-y-5 text-[15px] leading-relaxed">
          <section>
            <h2 className="font-serif text-xl text-ink mb-1.5">1. Adults 18+ Eligibility</h2>
            <p className="text-muted-strong">
              OFFLINE is strictly restricted to individuals aged 18 years or older. Accounts suspected of misrepresenting
              age are subject to immediate removal.
            </p>
          </section>
          <section>
            <h2 className="font-serif text-xl text-ink mb-1.5">2. Respectful &amp; Intentional Conduct</h2>
            <p className="text-muted-strong">
              Harassment, hate speech, impersonation, commercial solicitation, or non-consensual sharing of private
              conversations is prohibited. Use the in-app Report and Block controls anytime.
            </p>
          </section>
          <section>
            <h2 className="font-serif text-xl text-ink mb-1.5">3. Date Recommendations Disclaimer</h2>
            <p className="text-muted-strong">
              AI-generated date plans suggest public venues and approximate costs for convenience. OFFLINE does not make
              automatic bookings or payments in the MVP; members should verify live venue hours and exercise personal
              safety judgment when meeting offline.
            </p>
          </section>
        </div>
      </Card>
    </div>
  );
}
